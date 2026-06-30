"use client";

import { useState, useEffect, use } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import type { CustomAnalysisResult } from "@/lib/types";

export default function CustomResultDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [result, setResult] = useState<CustomAnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getCustomResult(Number(id)).then(setResult).catch(() => {}).finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="text-center py-12">Loading...</div>;
  if (!result) return <div className="text-center py-12">Result not found</div>;

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <div className="flex items-center gap-3 mb-2 flex-wrap">
          {result.article_agency && <span className="bg-[var(--accent)] text-white text-sm px-3 py-1 rounded-full">{result.article_agency}</span>}
          <span className="text-xs text-[var(--text-secondary)]">{result.provider} / {result.model}</span>
          {result.analyzed_at && <span className="text-xs text-[var(--text-secondary)]">Analyzed: {new Date(result.analyzed_at).toLocaleString()}</span>}
        </div>
        <h1 className="text-2xl font-bold">{result.article_title || "Untitled"}</h1>
        <Link href={`/articles/${result.article_id}`} className="text-sm text-[var(--accent)]">View article</Link>
      </div>

      {result.system_prompt && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-2">System Prompt</h2>
          <pre className="text-sm text-[var(--text-secondary)] whitespace-pre-wrap font-mono bg-[var(--bg-secondary)] p-3 rounded">{result.system_prompt}</pre>
        </div>
      )}

      {result.analysis_prompt && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-2">Analysis Prompt</h2>
          <pre className="text-sm text-[var(--text-secondary)] whitespace-pre-wrap font-mono bg-[var(--bg-secondary)] p-3 rounded">{result.analysis_prompt}</pre>
        </div>
      )}

      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
        <h2 className="font-semibold mb-2">LLM Response</h2>
        <div className="text-sm leading-relaxed whitespace-pre-wrap text-[var(--text-secondary)]">{result.response || "No response"}</div>
      </div>
    </div>
  );
}
