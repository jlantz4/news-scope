"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import ProviderGrid from "@/components/ui/ProviderGrid";
import type { Article } from "@/lib/types";

export default function AnalyzePage() {
  const [provider, setProvider] = useState("");
  const [model, setModel] = useState("");
  const [models, setModels] = useState<{ id: string; name: string }[]>([]);
  const [selection, setSelection] = useState("all");
  const [articles, setArticles] = useState<Article[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.getArticles({ per_page: "200" }).then(setArticles).catch(() => {});
  }, []);

  const handleAnalyze = async () => {
    if (!provider || !model) return;
    setLoading(true);
    setStatus("Starting analysis...");
    try {
      await api.analyzeStandard({
        provider, model, selection,
        article_ids: selection === "single" ? selectedIds : [],
      });
      setStatus("Analysis started. Check results page for output.");
    } catch (e: any) {
      setStatus(`Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const toggleArticle = (id: number) => {
    setSelectedIds((prev) => prev.includes(id) ? prev.filter((i) => i !== id) : [...prev, id]);
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Analyze Articles</h1>

      {/* Provider Selection */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-4">
        <h2 className="font-semibold">1. Select LLM Provider</h2>
        <ProviderGrid
          selectedProvider={provider}
          onSelect={setProvider}
          onModelsLoaded={(m) => { setModels(m); setModel(m[0]?.id || ""); }}
        />
      </div>

      {/* Model Selection */}
      {models.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-4">
          <h2 className="font-semibold">2. Select Model</h2>
          <select value={model} onChange={(e) => setModel(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)]">
            {models.map((m) => (
              <option key={m.id} value={m.id}>{m.name}</option>
            ))}
          </select>
        </div>
      )}

      {/* Article Selection */}
      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-4">
        <h2 className="font-semibold">3. Select Articles</h2>
        <div className="flex gap-3">
          {["all", "today", "single"].map((s) => (
            <button key={s} onClick={() => setSelection(s)}
              className={`px-4 py-2 rounded-lg text-sm capitalize ${
                selection === s ? "bg-[var(--accent)] text-white" : "bg-[var(--bg-secondary)] text-[var(--text-secondary)] border border-[var(--border)]"
              }`}
            >{s === "single" ? "Select Specific" : s}</button>
          ))}
        </div>

        {selection === "single" && (
          <div className="max-h-64 overflow-y-auto space-y-1 mt-3">
            {articles.map((a) => (
              <label key={a.id} className="flex items-center gap-2 p-2 rounded hover:bg-[var(--bg-secondary)] cursor-pointer">
                <input type="checkbox" checked={selectedIds.includes(a.id)}
                  onChange={() => toggleArticle(a.id)} className="w-4 h-4 accent-[var(--accent)]" />
                <span className="text-xs text-[var(--accent)]">{a.agency}</span>
                <span className="text-sm truncate">{a.title}</span>
              </label>
            ))}
          </div>
        )}
      </div>

      {/* Submit */}
      <button onClick={handleAnalyze}
        disabled={loading || !provider || !model}
        className="w-full py-3 rounded-lg bg-[var(--accent)] text-white font-semibold hover:opacity-90 disabled:opacity-50">
        {loading ? "Analyzing..." : "Start Analysis"}
      </button>

      {status && <div className="p-3 rounded-lg bg-[var(--bg-secondary)] text-sm">{status}</div>}
    </div>
  );
}
