"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import type { CustomAnalysisResult } from "@/lib/types";

export default function CustomResultsPage() {
  const [results, setResults] = useState<CustomAnalysisResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getCustomResults({}).then(setResults).catch(() => {}).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-12">Loading...</div>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Custom Analysis Results</h1>
      {results.length === 0 ? (
        <div className="text-center py-12 text-[var(--text-secondary)]">
          No custom results yet. <Link href="/custom-analyze" className="text-[var(--accent)]">Run a custom analysis</Link>
        </div>
      ) : (
        <div className="space-y-3">
          {results.map((r) => (
            <Link key={r.id} href={`/custom-results/${r.id}`}>
              <div className="p-4 rounded-xl bg-[var(--bg-card)] border border-[var(--border)] hover:border-[var(--accent)]/50 transition-all">
                <h3 className="font-semibold text-sm">{r.article_title || "Untitled"}</h3>
                <div className="flex items-center gap-3 mt-1 text-xs text-[var(--text-secondary)]">
                  {r.article_agency && <span>{r.article_agency}</span>}
                  <span>{r.provider} / {r.model}</span>
                  {r.analyzed_at && <span>{new Date(r.analyzed_at).toLocaleString()}</span>}
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
