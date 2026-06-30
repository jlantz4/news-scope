"use client";

interface ScoreDisplayProps {
  label: string;
  value: number;
  max?: number;
  showPercent?: boolean;
  size?: "sm" | "md" | "lg";
}

export default function ScoreDisplay({ label, value, max = 1, showPercent = true, size = "md" }: ScoreDisplayProps) {
  const pct = Math.round((value / max) * 100);
  const color = pct >= 70 ? "text-green-500" : pct >= 40 ? "text-yellow-500" : "text-red-500";
  const bgColor = pct >= 70 ? "bg-green-500" : pct >= 40 ? "bg-yellow-500" : "bg-red-500";
  const sizeClasses = {
    sm: "text-xs px-2 py-0.5",
    md: "text-sm px-3 py-1",
    lg: "text-base px-4 py-1.5",
  };

  return (
    <div className="flex flex-col gap-1">
      <span className="text-[var(--text-secondary)] text-xs uppercase tracking-wide">{label}</span>
      <div className="flex items-center gap-2">
        <span className={`font-bold ${color} ${sizeClasses[size]}`}>
          {showPercent ? `${pct}%` : value}
        </span>
        <div className="flex-1 h-2 bg-[var(--border)] rounded-full overflow-hidden">
          <div className={`h-full ${bgColor} rounded-full transition-all`} style={{ width: `${pct}%` }} />
        </div>
      </div>
    </div>
  );
}
