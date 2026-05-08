"use client";

import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, ExternalLink, X } from "lucide-react";
import type { NewsItem } from "@/lib/types";

const SOURCE_URLS: Record<string, string> = {
  "layoffs.fyi":        "https://layoffs.fyi",
  "tc_layoffs":         "https://techcrunch.com/tag/layoffs",
  "techcrunch":         "https://techcrunch.com",
  "inc42":              "https://inc42.com",
  "yourstory":          "https://yourstory.com",
  "et_tech":            "https://economictimes.indiatimes.com/tech",
  "economic times":     "https://economictimes.indiatimes.com",
  "livemint":           "https://livemint.com",
  "business standard":  "https://business-standard.com",
  "ndtv gadgets":       "https://gadgets.ndtv.com",
  "google news":        "https://news.google.com",
  "hacker news":        "https://news.ycombinator.com",
  "hn":                 "https://news.ycombinator.com",
  "reddit":             "https://reddit.com",
  "github blog":        "https://github.blog",
  "so blog":            "https://stackoverflow.blog",
};

function sourceUrl(source: string): string | null {
  const key = source.toLowerCase();
  for (const [k, v] of Object.entries(SOURCE_URLS)) {
    if (key.includes(k)) return v;
  }
  return null;
}

const LAYOFF_KW = [
  "layoff","laid off","job cut","downsizing","redundan","retrench",
  "firing","fired","let go","workforce reduction","headcount","job loss",
  "pink slip","outsourc","automat","replace","eliminate","cut",
];

function isLayoff(title: string, source: string) {
  const t = title.toLowerCase();
  return source === "tc_layoffs" || source === "layoffs.fyi" || LAYOFF_KW.some((k) => t.includes(k));
}

function isSpecific(title: string, kws: string[]) {
  const t = title.toLowerCase();
  return kws.some((k) => t.includes(k.toLowerCase()));
}

function timeAgo(iso: string) {
  const h = Math.floor((Date.now() - new Date(iso).getTime()) / 3600000);
  if (h < 1) return "< 1h"; if (h < 24) return `${h}h`; return `${Math.floor(h/24)}d`;
}

function sLabel(score: number) {
  if (score < -0.3) return { t: "SEVERE",   c: "#DC2626" };
  if (score < -0.1) return { t: "NEGATIVE", c: "#D97706" };
  if (score < 0.05) return { t: "NEUTRAL",  c: "#6B7280" };
  return { t: "POSITIVE", c: "#16A34A" };
}

function ArticleRow({ item, specific, stackName, stackColor }: {
  item: NewsItem; specific: boolean; stackName: string; stackColor: string;
}) {
  const sl = sLabel(item.sentiment);
  return (
    <a
      href={item.url}
      target="_blank"
      rel="noopener noreferrer"
      className="block p-3 group transition-all duration-100 hover:opacity-80"
      style={{
        borderLeft: `3px solid ${specific ? stackColor : "#6B7280"}`,
        background: "var(--surface)",
        marginBottom: 6,
      }}
    >
      <div className="flex gap-2 mb-2 items-center">
        <span
          className="font-mono text-[9px] font-700 px-1.5 py-0.5 uppercase tracking-wider"
          style={{ background: specific ? stackColor : "#6B7280", color: "#fff" }}
        >
          {specific ? stackName : "GENERAL"}
        </span>
      </div>
      <div className="flex items-start gap-2">
        <p className="text-sm font-500 leading-snug flex-1">{item.title}</p>
        <ExternalLink size={11} className="flex-shrink-0 mt-0.5 opacity-30 group-hover:opacity-70" />
      </div>
      <div className="flex items-center gap-3 mt-2">
        <span className="font-mono text-[10px] font-700" style={{ color: sl.c }}>{sl.t}</span>
        {sourceUrl(item.source) ? (
          <a
            href={sourceUrl(item.source)!}
            target="_blank"
            rel="noopener noreferrer"
            onClick={(e) => e.stopPropagation()}
            className="font-mono text-[10px] opacity-30 hover:opacity-70 underline underline-offset-2 transition-opacity"
          >
            {item.source}
          </a>
        ) : (
          <span className="font-mono text-[10px] opacity-30">{item.source}</span>
        )}
        <span className="font-mono text-[10px] opacity-30 ml-auto">{timeAgo(item.published_at)}</span>
      </div>
    </a>
  );
}

interface Props {
  open: boolean; onClose: () => void; news: NewsItem[];
  stackName: string; stackKeywords: string[]; layoffCount: number; stackColor: string;
}

export default function LayoffDrawer({ open, onClose, news, stackName, stackKeywords, layoffCount, stackColor }: Props) {
  const sortByRelevance = (items: NewsItem[]) => [
    ...items.filter((n) => isSpecific(n.title, stackKeywords)),
    ...items.filter((n) => !isSpecific(n.title, stackKeywords)),
  ];

  const layoffNews = sortByRelevance(news.filter((n) => isLayoff(n.title, n.source)));
  const riskNews   = sortByRelevance(news.filter((n) => !isLayoff(n.title, n.source) && n.sentiment < -0.05)).slice(0, 8);

  const riskColor = layoffCount >= 5 ? "#DC2626" : layoffCount >= 2 ? "#D97706" : "#16A34A";

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40"
            style={{ background: "rgba(17,24,39,0.5)" }}
          />
          <motion.div
            initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 32, stiffness: 320 }}
            className="fixed right-0 top-0 h-full z-50 w-full max-w-md flex flex-col"
            style={{ background: "var(--bg)", borderLeft: "2px solid var(--border)" }}
          >
            {/* header */}
            <div className="flex items-start justify-between p-5" style={{ borderBottom: "2px solid var(--border)" }}>
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <AlertTriangle size={16} style={{ color: riskColor }} />
                  <h2 className="font-display font-900 text-xl uppercase">Layoff Signals</h2>
                </div>
                <p className="font-mono text-xs opacity-40">{stackName} · last 30 days</p>
              </div>
              <button onClick={onClose} className="brut-btn" style={{ padding: "4px 8px" }}>
                <X size={14} />
              </button>
            </div>

            {/* risk bar */}
            <div className="px-5 py-4" style={{ borderBottom: "1px solid rgba(17,24,39,0.12)" }}>
              <div className="flex items-center justify-between mb-2">
                <span className="font-mono text-[10px] uppercase tracking-widest opacity-40">Detected Signals</span>
                <span className="font-mono text-2xl font-700" style={{ color: riskColor }}>{layoffCount}</span>
              </div>
              <div style={{ height: 6, background: "var(--border)", opacity: 0.12, borderRadius: 0 }}>
                <motion.div
                  initial={{ width: 0 }}
                  animate={{ width: `${Math.min(layoffCount * 10, 100)}%` }}
                  transition={{ duration: 0.7, ease: "easeOut" }}
                  style={{ height: "100%", background: riskColor }}
                />
              </div>
              <div className="flex justify-between font-mono text-[10px] opacity-30 mt-1">
                <span>LOW</span><span>HIGH</span>
              </div>
            </div>

            {/* content */}
            <div className="flex-1 overflow-y-auto px-5 py-4 space-y-5">
              {layoffNews.length > 0 && (
                <section>
                  <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3 flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full animate-pulse-slow" style={{ background: "#DC2626" }} />
                    Direct Layoff News ({layoffNews.length})
                  </div>
                  {layoffNews.map((item, i) => (
                    <ArticleRow key={i} item={item} specific={isSpecific(item.title, stackKeywords)} stackName={stackName} stackColor={stackColor} />
                  ))}
                </section>
              )}
              {riskNews.length > 0 && (
                <section>
                  <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-3">
                    Negative Sentiment ({riskNews.length})
                  </div>
                  {riskNews.map((item, i) => (
                    <ArticleRow key={i} item={item} specific={isSpecific(item.title, stackKeywords)} stackName={stackName} stackColor={stackColor} />
                  ))}
                </section>
              )}
              {layoffNews.length === 0 && riskNews.length === 0 && (
                <div className="flex flex-col items-center justify-center h-40 text-center">
                  <div className="text-3xl mb-3">✓</div>
                  <p className="font-display font-700">No layoff signals</p>
                  <p className="font-mono text-xs opacity-40 mt-1">Clean 30-day window for {stackName}</p>
                </div>
              )}
            </div>

            <div className="px-5 py-3" style={{ borderTop: "1px solid var(--border)" }}>
              <div className="font-mono text-[10px] uppercase tracking-widest opacity-30 mb-2">Data Sources</div>
              <div className="flex flex-wrap gap-2">
                {([
                  { label: "layoffs.fyi",  url: "https://layoffs.fyi" },
                  { label: "TechCrunch",   url: "https://techcrunch.com/tag/layoffs" },
                  { label: "Google News",  url: "https://news.google.com" },
                  { label: "Inc42",        url: "https://inc42.com" },
                  { label: "YourStory",    url: "https://yourstory.com" },
                  { label: "ET Tech",      url: "https://economictimes.indiatimes.com/tech" },
                ] as const).map(({ label, url }) => (
                  <a
                    key={label}
                    href={url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-1 font-mono text-[10px] px-2 py-1 transition-opacity hover:opacity-100"
                    style={{ border: "1px solid var(--border)", opacity: 0.5 }}
                  >
                    {label}
                    <ExternalLink size={8} />
                  </a>
                ))}
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
