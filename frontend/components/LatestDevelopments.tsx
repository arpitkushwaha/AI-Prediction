"use client";

import { ExternalLink } from "lucide-react";
import type { Development } from "@/lib/types";
import InfoTooltip from "./InfoTooltip";

const TYPE_CONFIG: Record<string, { label: string; color: string }> = {
  release:      { label: "RELEASE",      color: "#16A34A" },
  announcement: { label: "ANNOUNCEMENT", color: "#DD614C" },
  tutorial:     { label: "TUTORIAL",     color: "#2563EB" },
  funding:      { label: "FUNDING",      color: "#DAA144" },
  event:        { label: "EVENT",        color: "#7C3AED" },
  news:         { label: "NEWS",         color: "#6B7280" },
};

function timeAgo(iso: string) {
  const h = Math.floor((Date.now() - new Date(iso).getTime()) / 3600000);
  if (h < 1)  return "< 1h";
  if (h < 24) return `${h}h`;
  const d = Math.floor(h / 24);
  if (d < 7)  return `${d}d`;
  return `${Math.floor(d / 7)}w`;
}

function DevItem({ item }: { item: Development }) {
  const cfg = TYPE_CONFIG[item.dev_type] ?? TYPE_CONFIG.news;
  return (
    <a
      href={item.url}
      target="_blank"
      rel="noopener noreferrer"
      className="flex items-start gap-3 p-3 group transition-opacity hover:opacity-70"
      style={{ borderLeft: `3px solid ${cfg.color}`, background: "var(--surface)", marginBottom: 6 }}
    >
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span
            className="font-mono text-[9px] font-700 px-1.5 py-0.5 uppercase tracking-wider flex-shrink-0"
            style={{ background: cfg.color, color: "#fff" }}
          >
            {cfg.label}
          </span>
          <span className="font-mono text-[10px] opacity-30 flex-shrink-0">{item.source.replace(/_/g, " ")}</span>
        </div>
        <p className="text-sm font-500 leading-snug line-clamp-2">{item.title}</p>
      </div>
      <div className="flex flex-col items-end gap-1 flex-shrink-0">
        <ExternalLink size={11} className="opacity-30 group-hover:opacity-70 mt-0.5" />
        <span className="font-mono text-[10px] opacity-30">{timeAgo(item.published_at)}</span>
      </div>
    </a>
  );
}

// Group by type priority: releases first, then announcements, then rest
function sortDevelopments(items: Development[]): Development[] {
  const priority: Record<string, number> = {
    release: 0, announcement: 1, funding: 2, event: 3, tutorial: 4, news: 5,
  };
  return [...items].sort((a, b) => {
    const pa = priority[a.dev_type] ?? 5;
    const pb = priority[b.dev_type] ?? 5;
    if (pa !== pb) return pa - pb;
    return new Date(b.published_at).getTime() - new Date(a.published_at).getTime();
  });
}

interface Props {
  developments: Development[];
  stackName: string;
}

export default function LatestDevelopments({ developments, stackName }: Props) {
  const sorted = sortDevelopments(developments);

  if (!sorted.length) {
    return (
      <div className="brut">
        <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 px-5 pt-5 mb-4">Latest Developments</div>
        <div className="flex flex-col items-center justify-center h-24 text-center p-6">
          <p className="font-display font-700 opacity-50">No developments yet</p>
          <p className="font-mono text-xs opacity-30 mt-1">Data populates after first ingest cycle</p>
        </div>
      </div>
    );
  }

  const releases      = sorted.filter(d => d.dev_type === "release");
  const announcements = sorted.filter(d => d.dev_type === "announcement");
  const rest          = sorted.filter(d => !["release", "announcement"].includes(d.dev_type));

  return (
    <div className="brut">
      <div
        className="flex items-center justify-between px-5 py-4"
        style={{ borderBottom: "2px solid var(--border)" }}
      >
        <div className="flex items-center gap-2">
          <h3 className="font-display font-800 text-lg uppercase tracking-wide">Latest Developments</h3>
          <InfoTooltip text="Releases, announcements, tutorials, and funding news sourced from official blogs, GitHub releases, HuggingFace, and community channels. Sorted by release > announcement > funding > news." side="bottom" />
        </div>
        <span className="font-mono text-xs opacity-40">{stackName}</span>
      </div>

      <div className="overflow-y-auto p-5 space-y-5" style={{ maxHeight: "360px" }}>
        {releases.length > 0 && (
          <section>
            <div className="font-mono text-[10px] uppercase tracking-widest mb-2 flex items-center gap-2"
                 style={{ color: "#16A34A", opacity: 0.8 }}>
              <span className="w-2 h-2 rounded-full" style={{ background: "#16A34A" }} />
              Releases ({releases.length})
            </div>
            {releases.slice(0, 3).map((d, i) => <DevItem key={i} item={d} />)}
          </section>
        )}

        {announcements.length > 0 && (
          <section>
            <div className="font-mono text-[10px] uppercase tracking-widest mb-2 flex items-center gap-2"
                 style={{ color: "#DD614C", opacity: 0.8 }}>
              <span className="w-2 h-2 rounded-full" style={{ background: "#DD614C" }} />
              Announcements ({announcements.length})
            </div>
            {announcements.slice(0, 3).map((d, i) => <DevItem key={i} item={d} />)}
          </section>
        )}

        {rest.length > 0 && (
          <section>
            <div className="font-mono text-[10px] uppercase tracking-widest opacity-40 mb-2">
              More ({rest.length})
            </div>
            {rest.slice(0, 4).map((d, i) => <DevItem key={i} item={d} />)}
          </section>
        )}
      </div>

      <div className="px-5 py-3 font-mono text-[10px] opacity-30 text-center"
           style={{ borderTop: "1px solid var(--border)" }}>
        Official blogs · GitHub Releases · HuggingFace · Swift.org · .NET Blog
      </div>
    </div>
  );
}
