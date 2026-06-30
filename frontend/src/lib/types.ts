export interface Article {
  id: number;
  link: string;
  title?: string | null;
  full_text?: string | null;
  agency?: string | null;
  author?: string | null;
  date?: string | null;
  sentences?: string[];
  scraped_at?: string | null;
  source_type?: string;
  retrieval_method?: string;
  api_description?: string | null;
  api_content?: string | null;
  full_text_source?: string | null;
  image_url?: string | null;
  category?: string | null;
  language?: string | null;
  country?: string | null;
  wayback_url?: string | null;
  wayback_timestamp?: string | null;
  topics?: string[];
  has_author?: boolean;
  has_date?: boolean;
  is_partial?: boolean;
  parser_used?: string | null;
  fallback_depth?: number;
  missing_fields?: string[];
  analysis_count?: number;
}

export interface AnalysisResult {
  id: number;
  article_id: number;
  article_title?: string | null;
  article_agency?: string | null;
  provider?: string | null;
  model?: string | null;
  analysis?: Record<string, any> | null;
  scores?: Record<string, any> | null;
  metrics?: Record<string, any> | null;
  flags?: Record<string, any> | null;
  fallacy_types?: string[] | null;
  bias_types?: string[] | null;
  analyzed_at?: string | null;
}

export interface CustomAnalysisResult {
  id: number;
  article_id: number;
  article_title?: string | null;
  article_agency?: string | null;
  provider?: string | null;
  model?: string | null;
  system_prompt?: string | null;
  analysis_prompt?: string | null;
  response?: string | null;
  analyzed_at?: string | null;
}

export interface ProviderStatus {
  provider: string;
  name: string;
  available: boolean;
}

export interface ModelInfo {
  id: string;
  name: string;
}
