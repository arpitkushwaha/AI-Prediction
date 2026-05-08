import type {
  CompareResponse,
  Development,
  EconomicData,
  HiringHub,
  HistoryResponse,
  Prediction,
  Stack,
  StackDetail,
} from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { next: { revalidate: 300 } });
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`);
  return res.json() as Promise<T>;
}

export const api = {
  stacks:       () => get<Stack[]>("/api/stacks"),
  stack:        (id: string) => get<StackDetail>(`/api/stack/${id}`),
  prediction:   (id: string) => get<Prediction>(`/api/stack/${id}/prediction`),
  history:      (id: string) => get<HistoryResponse>(`/api/stack/${id}/history`),
  economic:     () => get<EconomicData>("/api/economic"),
  developments:  (id: string) => get<Development[]>(`/api/stack/${id}/developments`),
  hiringHubs:    (id: string) => get<HiringHub[]>(`/api/stack/${id}/hiring-hubs`),
  compare:      (a: string, b: string) => get<CompareResponse>(`/api/compare?a=${a}&b=${b}`),
  triggerIngest: () =>
    fetch(`${BASE}/api/admin/ingest`, { method: "POST" }).then((r) => r.json()),
};
