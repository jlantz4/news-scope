"use client";

import { useState, useEffect, use } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import type { Article, AnalysisResult } from "@/lib/types";
import { ExternalLink } from "lucide-react";

export default function ArticleDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [article, setArticle] = useState<Article | null>(null);
  const [analyses, setAnalyses] = useState<AnalysisResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const a = await api.getArticle(Number(id));
        setArticle(a);
        const r = await api.getResults({ article_id: id });
        setAnalyses(r);
      } catch {}
      setLoading(false);
    };
    load();
  }, [id]);

  if (loading) return <div className="text-center py-12">Loading...</div>;
  if (!article) return <div className="text-center py-12">Article not found</div>;

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex items-center gap-3 flex-wrap">
        {article.agency && <span className="bg-[var(--accent)] text-white text-sm px-3 py-1 rounded-full">{article.agency}</span>}
        {article.source_type && <span className="text-xs text-[var(--text-secondary)] bg-[var(--bg-secondary)] px-2 py-1 rounded">{article.source_type}</span>}
        {article.is_partial && <span className="bg-yellow-500 text-black text-xs px-2 py-1 rounded">Partial</span>}
      </div>

      <h1 className="text-3xl font-bold">{article.title || "Untitled"}</h1>

      <div className="flex items-center gap-4 text-sm text-[var(--text-secondary)]">
        {article.author && <span>By {article.author}</span>}
        {article.date && <span>{new Date(article.date).toLocaleDateString()}</span>}
        <a href={article.link} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 text-[var(--accent)]">
          Original <ExternalLink size={14} />
        </a>
      </div>

      {article.full_text && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-3">Full Text</h2>
          <p className="text-sm leading-relaxed whitespace-pre-wrap text-[var(--text-secondary)]">{article.full_text}</p>
        </div>
      )}

      {analyses.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <h2 className="font-semibold mb-3">Analyses ({analyses.length})</h2>
          <div className="space-y-2">
            {analyses.map((a) => (
              <Link key={a.id} href={`/results/${a.id}`} className="block p-3 rounded-lg hover:bg-[var(--bg-secondary)] transition-colors">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">{a.provider} / {a.model}</span>
                  <span className="text-xs text-[var(--text-secondary)]">{a.analyzed_at && new Date(a.analyzed_at).toLocaleString()}</span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
