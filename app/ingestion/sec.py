"""
SEC EDGAR filings ingestion module.
"""

import logging
import time
import requests
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class SECEDGARIngestion:
    """Fetches public SEC EDGAR submissions and metadata."""
    def __init__(self, user_agent: str = "FinancialResearchBot contact@example.com"):
        self.headers = {"User-Agent": user_agent}
        self.base_url = "https://data.sec.gov/submissions/"

    def fetch_company_filings(self, cik: str, filing_types: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        if filing_types is None:
            filing_types = ["10-K", "10-Q", "8-K"]
        
        padded_cik = cik.zfill(10)
        url = f"{self.base_url}CIK{padded_cik}.json"
        logger.info(f"Fetching SEC submissions for CIK {cik} from {url}")

        try:
            time.sleep(0.2)  # Polite rate limiting per SEC guidelines
            response = requests.get(url, headers=self.headers, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            company_name = data.get("name", "Unknown Company")
            tickers = data.get("tickers", [cik])
            ticker = tickers[0] if tickers else cik
            
            recent = data.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            dates = recent.get("filingDate", [])
            accession_numbers = recent.get("accessionNumber", [])
            primary_documents = recent.get("primaryDocument", [])
            
            filings = []
            for i, form in enumerate(forms):
                if form in filing_types:
                    acc_num_no_dash = accession_numbers[i].replace("-", "")
                    doc_name = primary_documents[i]
                    filing_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_num_no_dash}/{doc_name}"
                    
                    filings.append({
                        "company": company_name,
                        "ticker": ticker,
                        "filing_type": form,
                        "filing_date": dates[i],
                        "url": filing_url,
                        "text": f"Filing {form} submitted on {dates[i]} for {company_name}."
                    })
            return filings
        except Exception as e:
            logger.error(f"Failed to fetch SEC filings for CIK {cik}: {e}")
            return []
