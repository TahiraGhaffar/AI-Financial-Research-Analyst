'use client';

import React, { useState } from 'react';

interface Source {
  id: string;
  title: string;
  source: string;
  url: string;
  published_at: string;
}

interface ChatResponse {
  answer: string;
  sources: Source[];
  market_data: any[];
  calculations: Record<string, any>;
  confidence: number;
  route?: string;
}

export default function Home() {
  const [question, setQuestion] = useState('Why did AAPL earnings change?');
  const [ticker, setTicker] = useState('AAPL');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ChatResponse | null>(null);
  const [error, setError] = useState('');

  const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000';

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, ticker })
      });
      if (!res.ok) throw new Error(`Server returned status ${res.status}`);
      const data = await res.json();
      setResult(data);
    } catch (err: any) {
      setError(err.message || 'Failed to connect to backend API.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="max-w-6xl mx-auto px-4 py-8">
      <header className="mb-8 border-b border-slate-800 pb-4 flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
            AI Financial Research Analyst
          </h1>
          <p className="text-slate-400 text-sm mt-1">Local-First Agentic RAG Platform</p>
        </div>
        <div className="flex gap-2">
          <select 
            value={ticker} 
            onChange={(e) => setTicker(e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded px-3 py-1.5 text-sm text-slate-200"
          >
            <option value="AAPL">AAPL</option>
            <option value="NVDA">NVDA</option>
            <option value="MSFT">MSFT</option>
          </select>
        </div>
      </header>

      <form onSubmit={handleSearch} className="mb-8 flex gap-3">
        <input 
          type="text" 
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a financial research question..."
          className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-emerald-500"
        />
        <button 
          type="submit" 
          disabled={loading}
          className="bg-emerald-600 hover:bg-emerald-500 text-white font-medium px-6 py-3 rounded-lg transition disabled:opacity-50"
        >
          {loading ? 'Analyzing...' : 'Research'}
        </button>
      </form>

      {error && (
        <div className="bg-red-950/50 border border-red-800 text-red-300 p-4 rounded-lg mb-6">
          {error}
        </div>
      )}

      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-lg">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-lg font-semibold text-slate-200">Analysis Result</h2>
                <span className="text-xs bg-slate-800 text-emerald-400 px-2.5 py-1 rounded-full font-mono">
                  Route: {result.route || 'rag'}
                </span>
              </div>
              <div className="text-slate-300 leading-relaxed whitespace-pre-wrap">
                {result.answer}
              </div>
            </div>

            {result.sources && result.sources.length > 0 && (
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-lg">
                <h3 className="text-md font-semibold text-slate-200 mb-4">Citations & Sources</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {result.sources.map((src) => (
                    <div key={src.id} className="bg-slate-950 border border-slate-800 p-3 rounded-lg flex flex-col justify-between">
                      <div>
                        <div className="flex justify-between items-center mb-1">
                          <span className="font-mono text-xs text-emerald-400 font-bold">{src.id}</span>
                          <span className="text-xs text-slate-500">{src.published_at}</span>
                        </div>
                        <h4 className="text-sm font-medium text-slate-200 line-clamp-2">{src.title}</h4>
                      </div>
                      <div className="mt-3 flex justify-between items-center pt-2 border-t border-slate-900 text-xs text-slate-400">
                        <span>{src.source}</span>
                        {src.url && (
                          <a href={src.url} target="_blank" rel="noreferrer" className="text-emerald-400 hover:underline">
                            Open Link →
                          </a>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="space-y-6">
            <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-lg">
              <h3 className="text-md font-semibold text-slate-200 mb-4">Deterministic Calculations</h3>
              {result.calculations && Object.keys(result.calculations).length > 0 ? (
                <div className="space-y-3 font-mono text-sm">
                  {Object.entries(result.calculations).map(([k, v]) => (
                    <div key={k} className="flex justify-between border-b border-slate-800 pb-2">
                      <span className="text-slate-400 capitalize">{k.replace('_', ' ')}</span>
                      <span className="text-emerald-400">{String(v)}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-slate-500 text-sm">No market calculations for this query.</p>
              )}
            </div>
          </div>
        </div>
      )}
    </main>
  );
}
