"use client";

interface BiasSpectrumProps {
  score: number; // -1 (far left) to +1 (far right)
  label?: string;
}

export default function BiasSpectrum({ score, label }: BiasSpectrumProps) {
  const position = ((score + 1) / 2) * 100; // Convert -1..1 to 0..100%

  return (
    <div className="flex flex-col gap-1">
      {label && <span className="text-[var(--text-secondary)] text-xs uppercase tracking-wide">{label}</span>}
      <div className="relative h-6 rounded-full overflow-hidden bg-gradient-to-r from-blue-600 via-gray-400 to-red-600">
        <div
          className="absolute top-0 w-3 h-6 bg-white border-2 border-gray-800 rounded-full transform -translate-x-1/2"
          style={{ left: `${position}%` }}
        />
      </div>
      <div className="flex justify-between text-xs text-[var(--text-secondary)]">
        <span>Far Left</span>
        <span>Center</span>
        <span>Far Right</span>
      </div>
    </div>
  );
}
