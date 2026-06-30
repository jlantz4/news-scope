"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import ProviderGrid from "@/components/ui/ProviderGrid";
import type { Article } from "@/lib/types";

export default function CustomAnalyzePage() {
  const [provider, setProvider] = useState("");
  const [model, setModel] = useState("");
  const [models, setModels] = useState<{ id: string; name: string }[]>([]);
  const [selection, setSelection] = useState("all");
  const [articles, setArticles] = useState<Article[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [systemPrompt, setSystemPrompt] = useState("");
  const [analysisPrompt, setAnalysisPrompt] = useState("");
  const [status, setStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.getArticles({ per_page: "200" }).then(setArticles).catch(() => {});
    api.getDefaultPrompts().then((d) => {
      setSystemPrompt(d.system_prompt || "");
      setAnalysisPrompt(d.analysis_prompt || "");
    }).catch(() => {});
  }, []);

  const handleAnalyze = async () => {
    if (!provider || !model) return;
    setLoading(true);
    setStatus("Starting custom analysis...");
    try {
      await api.analyzeCustom({
        provider, model, selection,
        article_ids: selection === "single" ? selectedIds : [],
        system_prompt: systemPrompt,
        analysis_prompt: analysisPrompt,
      });
      setStatus("Custom analysis started. Check custom results for output.");
    } catch (e: any) {
      setStatus(`Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Custom Analysis</h1>

      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-4">
        <h2 className="font-semibold">1. Select LLM Provider</h2>
        <ProviderGrid selectedProvider={provider} onSelect={setProvider}
          onModelsLoaded={(m) => { setModels(m); setModel(m[0]?.id || ""); }} />
      </div>

      {models.length > 0 && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-4">
          <h2 className="font-semibold">2. Select Model</h2>
          <select value={model} onChange={(e) => setModel(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)]">
            {models.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        </div>
      )}

      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-4">
        <h2 className="font-semibold">3. Custom Prompts</h2>
        <div>
          <label className="block text-sm font-medium mb-1">System Prompt</label>
          <textarea value={systemPrompt} onChange={(e) => setSystemPrompt(e.target.value)} rows={4}
            className="w-full px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)] text-sm font-mono" />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">Analysis Prompt</label>
          <p className="text-xs text-[var(--text-secondary)] mb-1">Use variables: {"{title}"}, {"{author}"}, {"{agency}"}, {"{date}"}, {"{text}"}</p>
          <textarea value={analysisPrompt} onChange={(e) => setAnalysisPrompt(e.target.value)} rows={8}
            className="w-full px-3 py-2 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border)] text-[var(--text-primary)] text-sm font-mono" />
        </div>
      </div>

      <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-4">
        <h2 className="font-semibold">4. Select Articles</h2>
        <div className="flex gap-3">
          {["all", "today", "single"].map((s) => (
            <button key={s} onClick={() => setSelection(s)}
              className={`px-4 py-2 rounded-lg text-sm capitalize ${selection === s ? "bg-[var(--accent)] text-white" : "bg-[var(--bg-secondary)] text-[var(--text-secondary)]"}`}>
              {s === "single" ? "Select Specific" : s}
            </button>
          ))}
        </div>
        {selection === "single" && (
          <div className="max-h-48 overflow-y-auto space-y-1 mt-2">
            {articles.map((a) => (
              <label key={a.id} className="flex items-center gap-2 p-2 rounded hover:bg-[var(--bg-secondary)] cursor-pointer">
                <input type="checkbox" checked={selectedIds.includes(a.id)} onChange={() => setSelectedIds(prev => prev.includes(a.id) ? prev.filter(i => i !== a.id) : [...prev, a.id])} className="w-4 h-4 accent-[var(--accent)]" />
                <span className="text-xs text-[var(--accent)]">{a.agency}</span>
                <span className="text-sm truncate">{a.title}</span>
              </label>
            ))}
          </div>
        )}
      </div>

      <button onClick={handleAnalyze} disabled={loading || !provider || !model}
        className="w-full py-3 rounded-lg bg-[var(--accent)] text-white font-semibold hover:opacity-90 disabled:opacity-50">
        {loading ? "Analyzing..." : "Start Custom Analysis"}
      </button>
      {status && <div className="p-3 rounded-lg bg-[var(--bg-secondary)] text-sm">{status}</div>}
    </div>
  );
}
