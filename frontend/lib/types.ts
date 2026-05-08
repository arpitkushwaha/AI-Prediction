export interface Stack {
  id: string;
  name: string;
  icon: string;
  description: string;
  color: string;
}

export interface Prediction {
  stack_id: string;
  name: string;
  survival_pct: number;
  confidence: number;
  layoff_risk: "low" | "medium" | "high";
  layoff_risk_score: number;
  trend_direction: "rising" | "stable" | "declining";
  job_growth_30d: number;
  job_growth_90d: number;
  offshoring_score: number;
  insight: string;
  features: {
    sentiment_30d: number;
    layoff_mentions_30d: number;
    offshoring_mentions: number;
    data_points: number;
  };
}

export interface NewsItem {
  title: string;
  url: string;
  source: string;
  sentiment: number;
  published_at: string;
}

export interface StackDetail extends Stack {
  keywords: string[];
  news: NewsItem[];
}

export interface TrendPoint {
  date: string;
  value: number;
  lower?: number;
  upper?: number;
}

export interface HistoryResponse {
  history: TrendPoint[];
  forecast: TrendPoint[];
}

export interface EconomicData {
  india_gdp_growth:   { value: number; date: string };
  india_unemployment: { value: number; date: string };
  nifty_it?: {
    value:     number | null;
    change_30d: number;
    date:      string;
    label:     string;
    up:        boolean;
  };
  rbi_repo_rate?: { value: number; date: string };
  india_startup_funding?: { index: number; label: string };
}

export interface HiringHub {
  city: string;
  pct:  number;
}

export interface Development {
  title:        string;
  url:          string;
  source:       string;
  dev_type:     "release" | "announcement" | "tutorial" | "funding" | "event" | "news";
  summary:      string;
  published_at: string;
}

export interface CompareResponse {
  stack_a: { id: string; name: string; color: string } & Omit<Prediction, "stack_id" | "name" | "insight">;
  stack_b: { id: string; name: string; color: string } & Omit<Prediction, "stack_id" | "name" | "insight">;
}

export interface WsMessage {
  type: "connected" | "ping" | "alert" | "update";
  stack_id?: string;
  title?: string;
  message?: string;
  severity?: "info" | "warning" | "danger";
}
