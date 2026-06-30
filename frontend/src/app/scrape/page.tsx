"use client";

import { useState } from "react";
import { api } from "@/lib/api";

const SOURCES = ["CNN", "FOX News", "MSNBC", "New York Times", "NBC News", "New York Post", "Breitbart", "Newsmax"];
const CATEGORIES = ["general", "business", "entertainment", "health", "science", "sports", "technology"];
const TABS = [
  { id: "bs4", label: "Web Scraper (BS4)" },
  { id: "newsapi", label: "NewsAPI" },
  { id: "mediastack", label: "Mediastack" },
  { id: "wayback", label: "Wayback Machine" },
];

export default function ScrapePage() {
  const [activeTab, setActiveTab] = useState("bs4");
  const [selectedSources, setSelectedSources] = useState<string[]>([]);
  const [maxArticles, setMaxArticles] = useState(10);
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [keywords, setKeywords] = useState("");
  const [categories, setCategories] = useState("");
  const [enrich, setEnrich] = useState(true);
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const toggleSource = (source: string) => {
    setSelectedSources((prev) =>
      prev.includes(source) ? prev.filter((s) => s !== source) : [...prev, source]
    );
  };

  const handleScrape = async () => {
    setLoading(true);
    setStatus("Starting scrape...");
    const data = {
      sources: selectedSources,
      max_articles: maxArticles,
      from_date: fromDate || null,
      to_date: toDate || null,
      keywords: keywords || null,
      categories: categories || null,
      enrich,
    };

    try {
      let result;
      switch (activeTab) {
        case "bs4": result = await api.scrapeBS4(data); break;
        case "newsapi": result = await api.scrapeNewsAPI(data); break;
        case "mediastack": result = await api.scrapeMediastack(data); break;
        case "wayback": result = await api.scrapeWayback(data); break;
      }
      setStatus(`Scrape started: ${result?.method || activeTab}. Check articles page for results.`);
    } catch (e: any) {
      setStatus(`Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Scrape Articles</h1>

      {/* Tabs */}
      <div className="flex gap-1 bg-[var(--bg-secondary)] rounded-lg p-1">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors ${
              activeTab === tab.id
                ? "bg-[var(--accent)] text-white"
                : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Form */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-6">
        {/* Sources */}
        <div>
          <label className="block text-sm font-medium mb-2">Sources</label>
          <div className="flex flex-wrap gap-2">
            {SOURCES.map((source) => (
              <button
                key={source}
                onClick={() => toggleSource(source)}
                className={`px-3 py-1.5 rounded-lg text-sm border transition-colors ${
                  selectedSources.includes(source)
                    ? "bg-[var(--accent)] text-white border-[var(--accent)]"
                    : "border-[var(--border)] text-[var(--text-secondary)] hover:border-[var(--accent)]"
                }`}
              >
                {source}
              </button>
            ))}
          </div>
          <p className="text-xs text-[var(--text-secondary)] mt-1">Leave empty to scrape all sources</p>
        </div>

        {/* Date Range */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium mb-1">From Date</label>
            <input type="date" value={fromDate} onChange={(e) => setFromDate(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)]" />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">To Date</label>
            <input type="date" value={toDate} onChange={(e) => setToDate(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)]" />
          </div>
        </div>

        {/* Max Articles */}
        <div>
          <label className="block text-sm font-medium mb-1">Max Articles: {maxArticles}</label>
          <input type="range" min="1" max="50" value={maxArticles} onChange={(e) => setMaxArticles(Number(e.target.value))}
            className="w-full accent-[var(--accent)]" />
        </div>

        {/* Keywords (NewsAPI/Mediastack) */}
        {(activeTab === "newsapi" || activeTab === "mediastack") && (
          <div>
            <label className="block text-sm font-medium mb-1">Keywords</label>
            <input type="text" value={keywords} onChange={(e) => setKeywords(e.target.value)}
              placeholder="Search keywords..."
              className="w-full px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)]" />
          </div>
        )}

        {/* Categories (Mediastack) */}
        {activeTab === "mediastack" && (
          <div>
            <label className="block text-sm font-medium mb-2">Category</label>
            <div className="flex flex-wrap gap-2">
              {CATEGORIES.map((cat) => (
                <button key={cat} onClick={() => setCategories(cat === categories ? "" : cat)}
                  className={`px-3 py-1.5 rounded-lg text-sm border capitalize transition-colors ${
                    categories === cat ? "bg-[var(--accent)] text-white border-[var(--accent)]" : "border-[var(--border)] text-[var(--text-secondary)]"
                  }`}
                >{cat}</button>
              ))}
            </div>
          </div>
        )}

        {/* Enrich toggle */}
        {(activeTab === "newsapi" || activeTab === "mediastack") && (
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={enrich} onChange={(e) => setEnrich(e.target.checked)}
              className="w-4 h-4 accent-[var(--accent)]" />
            <span className="text-sm">Enrich with full article text (newspaper3k)</span>
          </label>
        )}

        {/* Submit */}
        <button onClick={handleScrape} disabled={loading}
          className="w-full py-3 rounded-lg bg-[var(--accent)] text-white font-semibold hover:opacity-90 transition-opacity disabled:opacity-50">
          {loading ? "Scraping..." : "Start Scraping"}
        </button>

        {status && (
          <div className="p-3 rounded-lg bg-[var(--bg-secondary)] text-sm">{status}</div>
        )}
      </div>
    </div>
  );
}
