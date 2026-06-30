"use client";

import { useState, useEffect, use } from "react";
import { api } from "@/lib/api";
import ScoreDisplay from "@/components/ui/ScoreDisplay";
import BiasSpectrum from "@/components/ui/BiasSpectrum";
import Link from "next/link";
import type { AnalysisResult } from "@/lib/types";

export default function ResultDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getResult(Number(id)).then(setResult).catch(() => {}).finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="text-center py-12">Loading...</div>;
  if (!result) return <div className="text-center py-12">Result not found</div>;

  const analysis = result.analysis || {};
  const scores = result.scores || {};

  return (
    <div className="space-y-6 max-w-4xl">
      {/* Header */}
      <div>
        <div className="flex items-center gap-3 mb-2 flex-wrap">
          {result.article_agency && <span className="bg-[var(--accent)] text-white text-sm px-3 py-1 rounded-full">{result.article_agency}</span>}
          <span className="text-xs text-[var(--text-secondary)]">{result.provider} / {result.model}</span>
          {result.analyzed_at && <span className="text-xs text-[var(--text-secondary)]">Analyzed: {new Date(result.analyzed_at).toLocaleString()}</span>}
        </div>
        <h1 className="text-2xl font-bold">{result.article_title || "Untitled"}</h1>
        <Link href={`/articles/${result.article_id}`} className="text-sm text-[var(--accent)]">View article</Link>
      </div>

      {/* Score Pills */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {scores.credibility !== undefined && <ScoreDisplay label="Credibility" value={scores.credibility} />}
        {scores.objectivity !== undefined && <ScoreDisplay label="Objectivity" value={scores.objectivity} />}
        {scores.fallacy_count !== undefined && (
          <div className="flex flex-col gap-1">
            <span className="text-[var(--text-secondary)] text-xs uppercase tracking-wide">Fallacies</span>
            <span className={`font-bold text-lg ${scores.fallacy_count === 0 ? "text-green-500" : "text-red-500"}`}>{scores.fallacy_count}</span>
          </div>
        )}
        {scores.bias !== undefined && (
          <div className="flex flex-col gap-1">
            <span className="text-[var(--text-secondary)] text-xs uppercase tracking-wide">Bias Score</span>
            <span className="font-bold text-lg">{scores.bias?.toFixed(2)}</span>
          </div>
        )}
      </div>

      {/* Bias Spectrum */}
      {scores.bias !== undefined && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6">
          <BiasSpectrum score={scores.bias} label="Political Bias Spectrum" />
        </div>
      )}

      {/* Credibility Summary */}
      {analysis.credibility_summary && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-3">
          <h2 className="font-semibold">Credibility Summary</h2>
          <div className="flex items-center gap-4">
            <span className={`text-3xl font-bold ${(analysis.credibility_summary.overall_score || 0) >= 0.7 ? "text-green-500" : "text-yellow-500"}`}>
              {Math.round((analysis.credibility_summary.overall_score || 0) * 100)}%
            </span>
            <span className="text-sm capitalize text-[var(--text-secondary)]">{analysis.credibility_summary.rating}</span>
          </div>
          {analysis.credibility_summary.key_strengths?.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-green-500 mb-1">Strengths</h3>
              <ul className="text-sm text-[var(--text-secondary)] list-disc list-inside">
                {analysis.credibility_summary.key_strengths.map((s: string, i: number) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          )}
          {analysis.credibility_summary.key_concerns?.length > 0 && (
            <div>
              <h3 className="text-sm font-medium text-red-500 mb-1">Concerns</h3>
              <ul className="text-sm text-[var(--text-secondary)] list-disc list-inside">
                {analysis.credibility_summary.key_concerns.map((s: string, i: number) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          )}
          {analysis.credibility_summary.reader_advisory && (
            <p className="text-sm italic text-[var(--text-secondary)] border-l-2 border-[var(--accent)] pl-3">
              {analysis.credibility_summary.reader_advisory}
            </p>
          )}
        </div>
      )}

      {/* Sentiment Analysis */}
      {analysis.sentiment_analysis && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-3">
          <h2 className="font-semibold">Sentiment Analysis</h2>
          <div className="flex items-center gap-4 flex-wrap">
            <span className={`px-3 py-1 rounded-full text-sm font-medium ${
              analysis.sentiment_analysis.overall_sentiment === "positive" ? "bg-green-500/20 text-green-500" :
              analysis.sentiment_analysis.overall_sentiment === "negative" ? "bg-red-500/20 text-red-500" :
              "bg-gray-500/20 text-gray-400"
            }`}>
              {analysis.sentiment_analysis.overall_sentiment}
            </span>
            <span className="text-sm text-[var(--text-secondary)]">Score: {analysis.sentiment_analysis.sentiment_score?.toFixed(2)}</span>
            <span className="text-sm text-[var(--text-secondary)]">Intensity: {analysis.sentiment_analysis.tone_intensity}</span>
          </div>
          {analysis.sentiment_analysis.emotional_tones?.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {analysis.sentiment_analysis.emotional_tones.map((t: string, i: number) => (
                <span key={i} className="px-2 py-0.5 rounded bg-[var(--bg-secondary)] text-xs">{t}</span>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Bias Detection */}
      {analysis.bias_detection && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-3">
          <h2 className="font-semibold">Bias Detection</h2>
          <div className="flex items-center gap-4 flex-wrap">
            <span className="text-sm">Leaning: <strong>{analysis.bias_detection.political_leaning}</strong></span>
            <span className="text-sm">Severity: <strong>{analysis.bias_detection.bias_severity}</strong></span>
            <span className="text-sm">Objectivity: <strong>{Math.round((analysis.bias_detection.objectivity_score || 0) * 100)}%</strong></span>
          </div>
          {analysis.bias_detection.framing_analysis && (
            <p className="text-sm text-[var(--text-secondary)]">{analysis.bias_detection.framing_analysis}</p>
          )}
        </div>
      )}

      {/* Logical Fallacies */}
      {analysis.logical_fallacies && (
        <div className="bg-[var(--bg-card)] rounded-xl border border-[var(--border)] p-6 space-y-3">
          <h2 className="font-semibold">Logical Fallacies ({analysis.logical_fallacies.fallacy_count || 0})</h2>
          {analysis.logical_fallacies.fallacies_detected?.length > 0 ? (
            <div className="space-y-3">
              {analysis.logical_fallacies.fallacies_detected.map((f: any, i: number) => (
                <div key={i} className="p-3 rounded-lg bg-[var(--bg-secondary)]">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-medium text-sm">{f.fallacy_type}</span>
                    <span className={`text-xs px-2 py-0.5 rounded ${
                      f.severity === "major" ? "bg-red-500/20 text-red-500" :
                      f.severity === "moderate" ? "bg-yellow-500/20 text-yellow-500" :
                      "bg-gray-500/20 text-gray-400"
                    }`}>{f.severity}</span>
                  </div>
                  {f.quote && <p className="text-xs italic text-[var(--text-secondary)] mb-1">&ldquo;{f.quote}&rdquo;</p>}
                  {f.explanation && <p className="text-xs text-[var(--text-secondary)]">{f.explanation}</p>}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-green-500">No logical fallacies detected.</p>
          )}
        </div>
      )}
    </div>
  );
}
