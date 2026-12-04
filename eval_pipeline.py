import argparse
import asyncio
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
import http.client

from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import AnswerRelevancy, Faithfulness


def build_hf_embeddings():
    try:
        from ragas.embeddings import HuggingFaceEmbeddings as RagasHFEmbeddings

        return RagasHFEmbeddings(model="sentence-transformers/all-MiniLM-L6-v2")
    except Exception:
        from langchain_huggingface import HuggingFaceEmbeddings as LCHuggingFaceEmbeddings

        return LCHuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


def call_chat_api(
    api_url: str,
    item: dict,
    timeout: int = 360,
    retries: int = 2,
) -> tuple[int, dict, float]:
    payload = {
        "question": item["question"],
        "ticker": item["ticker"],
        "stream": False,
    }
    raw_data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}

    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        start = time.perf_counter()
        req = urllib.request.Request(api_url, data=raw_data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return resp.status, body, time.perf_counter() - start
        except (TimeoutError, urllib.error.URLError, http.client.HTTPException) as exc:
            last_exc = exc
            if attempt < retries:
                wait_s = 3 * (attempt + 1)
                print(f"  [Retry {attempt + 1}/{retries}] {type(exc).__name__}: {exc}. Waiting {wait_s}s...", flush=True)
                time.sleep(wait_s)
            else:
                raise
        except Exception as exc:
            last_exc = exc
            raise

    assert last_exc is not None
    raise last_exc


def source_matches_expected(source: dict, expected_source: str, ticker: str) -> bool:
    exp = (expected_source or "").strip().lower()
    blob = " ".join(
        str(source.get(k) or "")
        for k in ("title", "source", "url", "form", "filing_type", "document_type")
    ).lower()
    if not exp:
        return len(source) > 0
    if exp in blob:
        return True
    if exp in ("10-k", "10-q", "8-k"):
        return bool(source.get("url")) and (
            ticker.lower() in str(source.get("url", "")).lower() or "sec.gov" in blob
        )
    return False


def compute_retrieval_metrics(sources: list[dict], expected_source: str, ticker: str, k: int) -> dict:
    top_k = sources[:k]
    if not top_k:
        return {"recall_at_k": 0.0, "precision_at_k": 0.0, "mrr": 0.0}

    matches = [1 if source_matches_expected(s, expected_source, ticker) else 0 for s in top_k]
    total_relevant = sum(matches)
    recall_at_k = 1.0 if total_relevant > 0 else 0.0
    precision_at_k = total_relevant / float(k)

    mrr = 0.0
    for idx, flag in enumerate(matches, start=1):
        if flag == 1:
            mrr = 1.0 / float(idx)
            break

    return {
        "recall_at_k": round(recall_at_k, 4),
        "precision_at_k": round(precision_at_k, 4),
        "mrr": round(mrr, 4),
    }


def compute_citation_correctness(answer: str, sources: list[dict], expected_source: str, ticker: str) -> float:
    cited_ids = re.findall(r"\bDOC_\d+\b", answer or "", flags=re.IGNORECASE)
    if not cited_ids:
        return 0.0
    source_map = {str(s.get("id", "")).upper(): s for s in sources if s.get("id")}
    valid = sum(
        1
        for cid in cited_ids
        if source_map.get(cid.upper()) and source_matches_expected(source_map[cid.upper()], expected_source, ticker)
    )
    return round(valid / float(len(cited_ids)), 4)


def extract_contexts(data: dict, sources: list[dict]) -> list[str]:
    for key in ("contexts", "retrieved_contexts", "chunks", "passages"):
        val = data.get(key)
        if isinstance(val, list) and val:
            out = [x.strip() for x in val if isinstance(x, str) and x.strip()]
            if out:
                return out

    extracted = []
    for s in sources or []:
        if isinstance(s, dict):
            for field in ("text", "chunk", "content", "snippet", "page_content"):
                txt = s.get(field)
                if isinstance(txt, str) and txt.strip():
                    extracted.append(txt.strip())
                    break
    return extracted


def init_ragas_metrics() -> tuple[Faithfulness | None, AnswerRelevancy | None]:
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not groq_key:
        print("[Info] GROQ_API_KEY not set; running deterministic metrics only.", flush=True)
        return None, None

    groq_client = AsyncOpenAI(
        api_key=groq_key,
        base_url="https://api.groq.com/openai/v1",
    )
    judge_llm = llm_factory("openai/gpt-oss-120b", client=groq_client)

    faith_metric: Faithfulness | None = None
    relev_metric: AnswerRelevancy | None = None

    try:
        faith_metric = Faithfulness(llm=judge_llm)
    except Exception as exc:
        print(f"[Warn] Could not initialize Faithfulness: {exc}", flush=True)

    try:
        hf_emb = build_hf_embeddings()
        relev_metric = AnswerRelevancy(llm=judge_llm, embeddings=hf_emb)
    except Exception as exc:
        print(f"[Warn] Could not initialize AnswerRelevancy: {exc}", flush=True)

    return faith_metric, relev_metric


async def score_ragas_row(
    faith_metric: Faithfulness | None,
    relev_metric: AnswerRelevancy | None,
    question: str,
    answer: str,
    contexts: list[str],
) -> tuple[float | None, float | None]:
    f_score: float | None = None
    r_score: float | None = None

    if faith_metric and contexts and answer:
        try:
            f_res = await faith_metric.ascore(
                user_input=question,
                response=answer,
                retrieved_contexts=contexts,
            )
            val = getattr(f_res, "value", f_res)
            if val is not None:
                f_score = round(float(val), 4)
        except Exception as exc:
            print(f"[Warn] Faithfulness error: {exc}", flush=True)

    if relev_metric and answer:
        try:
            r_res = await relev_metric.ascore(
                user_input=question,
                response=answer,
            )
            val = getattr(r_res, "value", r_res)
            if val is not None:
                r_score = round(float(val), 4)
        except Exception as exc:
            print(f"[Warn] AnswerRelevancy error: {exc}", flush=True)

    return f_score, r_score


async def run_eval(args: argparse.Namespace) -> dict:
    faith_metric, relev_metric = init_ragas_metrics()
    per_item = []

    if args.from_report:
        report_path = Path(args.from_report)
        if not report_path.exists():
            raise FileNotFoundError(f"Report not found at: {report_path.resolve()}")
        report_data = json.loads(report_path.read_text(encoding="utf-8"))
        per_item = report_data.get("results", [])
        for idx, row in enumerate(per_item):
            answer = (row.get("answer") or "").strip()
            contexts = extract_contexts(row, row.get("sources") or [])
            row["contexts"] = contexts
            row["context_count"] = len(contexts)
            if not row.get("failed") and answer:
                print(f"[{idx + 1}/{len(per_item)}] Re-scoring Ragas for {row.get('ticker')}...", flush=True)
                f_score, r_score = await score_ragas_row(
                    faith_metric, relev_metric, row.get("question", ""), answer, contexts
                )
                row["faithfulness"] = f_score
                row["answer_relevancy"] = r_score
    else:
        dataset_path = Path(args.dataset)
        if not dataset_path.exists():
            raise FileNotFoundError(f"Dataset not found at: {dataset_path.resolve()}")
        items = json.loads(dataset_path.read_text(encoding="utf-8"))

        for idx, item in enumerate(items):
            ticker = item.get("ticker", "")
            print(f"[{idx + 1}/{len(items)}] Querying /api/chat for {ticker}...", flush=True)
            try:
                status, body, latency_s = call_chat_api(
                    args.api_url, item, timeout=args.timeout, retries=args.retries
                )
                answer = (body.get("answer") or "").strip()
                sources = body.get("sources") or []
                contexts = extract_contexts(body, sources)
                failed = (
                    status != 200
                    or not answer
                    or "fallback" in answer.lower()
                    or "timed out" in answer.lower()
                )

                r_metrics = compute_retrieval_metrics(
                    sources, item.get("expected_source", ""), ticker, args.top_k
                )
                cite_score = compute_citation_correctness(
                    answer, sources, item.get("expected_source", ""), ticker
                )

                f_score, r_score = None, None
                if not failed and answer and (faith_metric or relev_metric):
                    print(f"[{idx + 1}/{len(items)}] Scoring Ragas ({len(contexts)} contexts)...", flush=True)
                    f_score, r_score = await score_ragas_row(
                        faith_metric, relev_metric, item["question"], answer, contexts
                    )

                print(
                    f"[{idx + 1}/{len(items)}] Done ({latency_s:.1f}s) | sources={len(sources)} | contexts={len(contexts)} | faith={f_score} | relev={r_score}",
                    flush=True,
                )

                per_item.append(
                    {
                        "index": idx,
                        "ticker": ticker,
                        "question": item.get("question"),
                        "answer": answer,
                        "sources": sources,
                        "contexts": contexts,
                        "status": status,
                        "latency_s": round(latency_s, 3),
                        "failed": failed,
                        "source_count": len(sources),
                        "context_count": len(contexts),
                        **r_metrics,
                        "citation_correctness": cite_score,
                        "faithfulness": f_score,
                        "answer_relevancy": r_score,
                    }
                )
            except Exception as exc:
                print(f"[{idx + 1}/{len(items)}] Failed for {ticker}: {type(exc).__name__}: {exc}", flush=True)
                per_item.append(
                    {
                        "index": idx,
                        "ticker": ticker,
                        "question": item.get("question"),
                        "answer": "",
                        "sources": [],
                        "contexts": [],
                        "status": "ERROR",
                        "latency_s": 0.0,
                        "failed": True,
                        "error": f"{type(exc).__name__}: {exc}",
                        "source_count": 0,
                        "context_count": 0,
                        "recall_at_k": 0.0,
                        "precision_at_k": 0.0,
                        "mrr": 0.0,
                        "citation_correctness": 0.0,
                        "faithfulness": None,
                        "answer_relevancy": None,
                    }
                )

    def avg(key: str) -> float | None:
        vals = [r[key] for r in per_item if isinstance(r.get(key), (int, float))]
        return round(sum(vals) / len(vals), 4) if vals else None

    summary = {
        "experiment": args.experiment,
        "timestamp": datetime.now().isoformat(),
        "total_queries": len(per_item),
        "failure_rate": round(sum(1 for r in per_item if r.get("failed")) / max(len(per_item), 1), 4),
        "avg_latency_s": avg("latency_s"),
        "recall_at_k": avg("recall_at_k"),
        "precision_at_k": avg("precision_at_k"),
        "mrr": avg("mrr"),
        "citation_correctness": avg("citation_correctness"),
        "faithfulness": avg("faithfulness"),
        "answer_relevancy": avg("answer_relevancy"),
    }

    out_dir = Path("eval_results")
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"{args.experiment}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    out_path.write_text(json.dumps({"summary": summary, "results": per_item}, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    print(f"Saved report: {out_path.resolve()}", flush=True)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG Evaluation Pipeline")
    parser.add_argument("--dataset", default="data/eval_dataset.json")
    parser.add_argument("--api-url", default="http://localhost:8000/api/chat")
    parser.add_argument("--experiment", default="baseline")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=360)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--from-report", default="", help="Re-score an existing report JSON without calling /api/chat")
    args = parser.parse_args()
    asyncio.run(run_eval(args))


if __name__ == "__main__":
    main()
