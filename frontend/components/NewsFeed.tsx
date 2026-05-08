"use client";

import { motion } from "framer-motion";
import { ExternalLink } from "lucide-react";
import type { NewsItem } from "@/lib/types";

function timeAgo(iso: string): string {
  const h = Math.floor((Date.now() - new Date(iso).getTime()) / 3600000);
  if (h < 1)  return "< 1h";
  if (h < 24) return `${h}h`;
  return `${Math.floor(h / 24)}d`;
}

function sentiment(score: number): { label: string; color: string } {
  if (score > 0.05)  return { label: "POS", color: "#16A34A" };
  if (score < -0.05) return { label: "NEG", color: "#DC2626" };
  return { label: "NEU", color: "#6B7280" };
}

export default function NewsFeed({ news }: { news: NewsItem[] }) {
  if (!news?.length) {
    return (
      <div className="flex items-center justify-center h-40" style={{ opacity: 0.4 }}>
        <span className="font-mono text-xs uppercase tracking-widest">No news yet</span>
      </div>
    );
  }

  return (
    <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
      {news.slice(0, 12).map((item, i) => {
        const s = sentiment(item.sentiment);
        return (
          <motion.a
            key={`${item.url}-${i}`}
            href={item.url}
            target="_blank"
            rel="noopener noreferrer"
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: i * 0.03 }}
            className="flex items-start gap-3 p-3 group transition-all duration-150"
            style={{
              borderLeft: `3px solid ${s.color}`,
              background: "var(--surface)",
            }}
          >
            <div className="flex-1 min-w-0">
              <p className="text-sm font-500 leading-snug mb-2 group-hover:opacity-70 transition-opacity line-clamp-2">
                {item.title}
              </p>
              <div className="flex items-center gap-3">
                <span
                  className="font-mono text-[10px] font-700 px-1.5 py-0.5"
                  style={{ background: s.color, color: "#fff" }}
                >
                  {s.label}
                </span>
                <span className="font-mono text-[10px] opacity-40 uppercase">{item.source}</span>
                <span className="font-mono text-[10px] opacity-30 ml-auto">{timeAgo(item.published_at)}</span>
              </div>
            </div>
            <ExternalLink size={12} className="flex-shrink-0 mt-0.5 opacity-30 group-hover:opacity-70 transition-opacity" />
          </motion.a>
        );
      })}
    </div>
  );
}
