"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import ArticleCard from "@/components/ui/ArticleCard";
import type { Article } from "@/lib/types";
import { Search, Download } from "lucide-react";

const SOURCE_TYPES = ["all", "scraped", "newsapi", "mediastack", "wayback"];

export default function ArticlesPage() {
  const [articles, setArticles] = useState<Article[]>([]);
  const [search, setSearch] = useState("");
  const [sourceType, setSourceType] = useState("all");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetchArticles = async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = { page: String(page), per_page: "20" };
      if (search) params.search = search;
      if (sourceType !== "all") params.source_type = sourceType;
      const data = await api.getArticles(params);
      setArticles(data);
    } catch {
      setArticles([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchArticles(); }, [page, sourceType]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchArticles();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Articles</h1>
        <a href="/api/articles/export?format=csv" className="flex items-center gap-2 px-4 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-sm hover:border-[var(--accent)] transition-colors">
          <Download size={16} /> Export CSV
        </a>
      </div>

      {/* Search */}
      <form onSubmit={handleSearch} className="flex gap-2">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-secondary)]" size={18} />
          <input type="text" value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Search articles..."
            className="w-full pl-10 pr-4 py-2.5 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)]" />
        </div>
        <button type="submit" className="px-6 py-2.5 rounded-lg bg-[var(--accent)] text-white font-medium">Search</button>
      </form>

      {/* Filters */}
      <div className="flex gap-2 flex-wrap">
        {SOURCE_TYPES.map((st) => (
          <button key={st} onClick={() => { setSourceType(st); setPage(1); }}
            className={`px-3 py-1.5 rounded-lg text-sm capitalize transition-colors ${
              sourceType === st ? "bg-[var(--accent)] text-white" : "bg-[var(--bg-secondary)] text-[var(--text-secondary)] border border-[var(--border)]"
            }`}
          >{st}</button>
        ))}
      </div>

      {/* Articles List */}
      {loading ? (
        <div className="text-center py-12 text-[var(--text-secondary)]">Loading...</div>
      ) : articles.length === 0 ? (
        <div className="text-center py-12 text-[var(--text-secondary)]">No articles found</div>
      ) : (
        <div className="space-y-3">
          {articles.map((article) => (
            <ArticleCard key={article.id} article={article} />
          ))}
        </div>
      )}

      {/* Pagination */}
      <div className="flex justify-center gap-2">
        <button onClick={() => setPage(Math.max(1, page - 1))} disabled={page === 1}
          className="px-4 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] disabled:opacity-50">Previous</button>
        <span className="px-4 py-2 text-sm">Page {page}</span>
        <button onClick={() => setPage(page + 1)} disabled={articles.length < 20}
          className="px-4 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] disabled:opacity-50">Next</button>
      </div>
    </div>
  );
}
