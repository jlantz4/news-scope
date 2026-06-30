"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import type { AnalysisResult } from "@/lib/types";

export default function ResultsPage() {
  const [results, setResults] = useState<AnalysisResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getResults({}).then(setResults).catch(() => {}).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-12">Loading...</div>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Analysis Results</h1>

      {results.length === 0 ? (
        <div className="text-center py-12 text-[var(--text-secondary)]">
          No results yet. <Link href="/analyze" className="text-[var(--accent)]">Run an analysis</Link>
        </div>
      ) : (
        <div className="space-y-3">
          {results.map((r) => (
            <Link key={r.id} href={`/results/${r.id}`}>
              <div className="p-4 rounded-xl bg-[var(--bg-card)] border border-[var(--border)] hover:border-[var(--accent)]/50 transition-all">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold text-sm">{r.article_title || "Untitled"}</h3>
                    <div className="flex items-center gap-3 mt-1 text-xs text-[var(--text-secondary)]">
                      {r.article_agency && <span>{r.article_agency}</span>}
                      <span>{r.provider} / {r.model}</span>
                    </div>
                  </div>
                  <div className="text-right">
                    {r.scores?.credibility !== undefined && (
                      <span className={`text-sm font-bold ${r.scores.credibility >= 0.7 ? "text-green-500" : r.scores.credibility >= 0.4 ? "text-yellow-500" : "text-red-500"}`}>
                        {Math.round(r.scores.credibility * 100)}%
                      </span>
                    )}
                    <div className="text-xs text-[var(--text-secondary)]">
                      {r.analyzed_at && new Date(r.analyzed_at).toLocaleString()}
                    </div>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
