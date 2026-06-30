const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getToken(): string | null {
  if (typeof window !== "undefined") {
    const stored = localStorage.getItem("api_token");
    if (stored) return stored;
  }
  return process.env.NEXT_PUBLIC_API_TOKEN || null;
}

async function fetchAPI<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${BASE_URL}${path}`;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };

  const method = (options.method || "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD" && method !== "OPTIONS") {
    const token = getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
  }

  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || err.error || `Request failed: ${res.status}`);
  }
  return res.json();
}

function qs(params: Record<string, string>): string {
  const s = new URLSearchParams(params).toString();
  return s ? `?${s}` : "";
}

export const api = {
  // Articles
  getArticles: (params: Record<string, string> = {}) =>
    fetchAPI(`/api/articles/${qs(params)}`),
  getArticle: (id: number) => fetchAPI(`/api/articles/${id}`),
  getArticleCount: () => fetchAPI("/api/articles/count"),
  deleteArticle: (id: number) =>
    fetchAPI(`/api/articles/${id}`, { method: "DELETE" }),

  // Scraping
  scrapeBS4: (data: any) =>
    fetchAPI("/api/scrape/bs4", { method: "POST", body: JSON.stringify(data) }),
  scrapeNewsAPI: (data: any) =>
    fetchAPI("/api/scrape/newsapi", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  scrapeMediastack: (data: any) =>
    fetchAPI("/api/scrape/mediastack", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  scrapeWayback: (data: any) =>
    fetchAPI("/api/scrape/wayback", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  // Analysis
  analyzeStandard: (data: any) =>
    fetchAPI("/api/analyze/standard", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  analyzeCustom: (data: any) =>
    fetchAPI("/api/analyze/custom", {
      method: "POST",
      body: JSON.stringify(data),
    }),
  getDefaultPrompts: () => fetchAPI("/api/analyze/custom-prompts/defaults"),

  // Results
  getResults: (params: Record<string, string> = {}) =>
    fetchAPI(`/api/results/${qs(params)}`),
  getResult: (id: number) => fetchAPI(`/api/results/${id}`),
  getResultsCount: () => fetchAPI("/api/results/count"),
  deleteResult: (id: number) =>
    fetchAPI(`/api/results/${id}`, { method: "DELETE" }),

  // Custom Results
  getCustomResults: (params: Record<string, string> = {}) =>
    fetchAPI(`/api/custom-results/${qs(params)}`),
  getCustomResult: (id: number) => fetchAPI(`/api/custom-results/${id}`),
  deleteCustomResult: (id: number) =>
    fetchAPI(`/api/custom-results/${id}`, { method: "DELETE" }),

  // Models & Providers
  getModels: (provider: string) => fetchAPI(`/api/models/${provider}`),
  getProviderStatus: () => fetchAPI("/api/provider-status"),

  // Settings
  getSettings: () => fetchAPI("/api/settings/"),

  // Analytics
  getAnalyticsReport: () => fetchAPI("/api/analytics/report"),
};
