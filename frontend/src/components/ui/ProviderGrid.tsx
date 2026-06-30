"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";

interface Provider {
  id: string;
  name: string;
  available: boolean;
}

interface ProviderGridProps {
  selectedProvider: string;
  onSelect: (provider: string) => void;
  onModelsLoaded?: (models: { id: string; name: string }[]) => void;
}

const PROVIDERS = [
  { id: "openai", name: "OpenAI" },
  { id: "anthropic", name: "Anthropic" },
  { id: "xai", name: "xAI (Grok)" },
  { id: "ollama", name: "Ollama (Local)" },
  { id: "lmstudio", name: "LM Studio" },
];

export default function ProviderGrid({ selectedProvider, onSelect, onModelsLoaded }: ProviderGridProps) {
  const [availability, setAvailability] = useState<Record<string, boolean>>({});

  useEffect(() => {
    api.getProviderStatus().then(setAvailability).catch(() => {});
  }, []);

  const handleSelect = async (id: string) => {
    onSelect(id);
    if (onModelsLoaded) {
      try {
        const data = await api.getModels(id);
        onModelsLoaded(data.models || []);
      } catch {
        onModelsLoaded([]);
      }
    }
  };

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
      {PROVIDERS.map((p) => {
        const isAvailable = availability[p.id] ?? false;
        const isSelected = selectedProvider === p.id;

        return (
          <button
            key={p.id}
            onClick={() => handleSelect(p.id)}
            disabled={!isAvailable}
            className={`
              p-4 rounded-lg border-2 transition-all text-left
              ${isSelected
                ? "border-[var(--accent)] bg-[var(--accent)]/10"
                : "border-[var(--border)] hover:border-[var(--accent)]/50"
              }
              ${!isAvailable ? "opacity-40 cursor-not-allowed" : "cursor-pointer"}
            `}
          >
            <div className="font-semibold text-sm text-[var(--text-primary)]">{p.name}</div>
            <div className={`text-xs mt-1 ${isAvailable ? "text-green-500" : "text-[var(--text-secondary)]"}`}>
              {isAvailable ? "Available" : "Not Configured"}
            </div>
          </button>
        );
      })}
    </div>
  );
}
