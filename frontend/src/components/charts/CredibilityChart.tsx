"use client";

import Link from "next/link";

interface CredibilityItem {
  article_title: string;
  article_id: number;
  agency: string;
  score: number;
}

export default function CredibilityChart({ highest, lowest }: { highest: CredibilityItem[]; lowest: CredibilityItem[] }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div>
        <h4 className="font-semibold mb-3 text-green-500">Top 5 Most Credible</h4>
        <div className="space-y-2">
          {highest.map((item, i) => (
            <Link key={i} href={`/results/${item.article_id}`}>
              <div className="flex items-center gap-3 p-2 rounded hover:bg-[var(--bg-secondary)] transition-colors">
                <span className="text-green-500 font-bold text-sm w-12">{Math.round(item.score * 100)}%</span>
                <div className="flex-1 min-w-0">
                  <div className="text-sm truncate text-[var(--text-primary)]">{item.article_title}</div>
                  <div className="text-xs text-[var(--text-secondary)]">{item.agency}</div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>
      <div>
        <h4 className="font-semibold mb-3 text-red-500">Bottom 5 Least Credible</h4>
        <div className="space-y-2">
          {lowest.map((item, i) => (
            <Link key={i} href={`/results/${item.article_id}`}>
              <div className="flex items-center gap-3 p-2 rounded hover:bg-[var(--bg-secondary)] transition-colors">
                <span className="text-red-500 font-bold text-sm w-12">{Math.round(item.score * 100)}%</span>
                <div className="flex-1 min-w-0">
                  <div className="text-sm truncate text-[var(--text-primary)]">{item.article_title}</div>
                  <div className="text-xs text-[var(--text-secondary)]">{item.agency}</div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
