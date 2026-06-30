"use client";

import Link from "next/link";
import type { Article } from "@/lib/types";

interface ArticleCardProps {
  article: Article;
}

const AGENCY_COLORS: Record<string, string> = {
  "CNN": "bg-red-600",
  "FOX News": "bg-blue-800",
  "MSNBC": "bg-blue-600",
  "New York Times": "bg-gray-800",
  "NBC News": "bg-blue-500",
  "New York Post": "bg-red-700",
  "Breitbart": "bg-orange-600",
  "Newsmax": "bg-blue-700",
};

export default function ArticleCard({ article }: ArticleCardProps) {
  const agencyColor = AGENCY_COLORS[article.agency || ""] || "bg-gray-600";

  return (
    <Link href={`/articles/${article.id}`}>
      <div className="p-4 rounded-lg border border-[var(--border)] bg-[var(--bg-card)] hover:border-[var(--accent)]/50 transition-all cursor-pointer">
        <div className="flex items-start gap-3">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-2 flex-wrap">
              {article.agency && (
                <span className={`${agencyColor} text-white text-xs px-2 py-0.5 rounded-full`}>
                  {article.agency}
                </span>
              )}
              {article.is_partial && (
                <span className="bg-yellow-500 text-black text-xs px-2 py-0.5 rounded-full">
                  Partial
                </span>
              )}
              {article.source_type && (
                <span className="text-xs text-[var(--text-secondary)] bg-[var(--bg-secondary)] px-2 py-0.5 rounded">
                  {article.source_type}
                </span>
              )}
            </div>
            <h3 className="font-semibold text-[var(--text-primary)] line-clamp-2 text-sm">
              {article.title || "Untitled"}
            </h3>
            <div className="flex items-center gap-3 mt-2 text-xs text-[var(--text-secondary)]">
              {article.author && <span>{article.author}</span>}
              {article.date && <span>{new Date(article.date).toLocaleDateString()}</span>}
              {article.analysis_count !== undefined && article.analysis_count > 0 && (
                <span className="text-[var(--accent)]">{article.analysis_count} analysis</span>
              )}
            </div>
          </div>
        </div>
      </div>
    </Link>
  );
}
