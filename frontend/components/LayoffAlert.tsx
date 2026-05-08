"use client";

import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, X } from "lucide-react";
import { useState } from "react";
import { useLiveFeed } from "@/lib/websocket";

const COLORS = {
  info:    { bg: "#2563EB", text: "#fff" },
  warning: { bg: "#D97706", text: "#fff" },
  danger:  { bg: "#DC2626", text: "#fff" },
};

export default function LayoffAlert() {
  const { messages } = useLiveFeed();
  const [dismissed, setDismissed] = useState<Set<number>>(new Set());
  const alerts = messages.filter((m) => m.type === "alert").slice(0, 3);
  if (!alerts.length) return null;

  return (
    <div className="fixed top-4 right-4 z-50 space-y-2 max-w-sm w-full">
      <AnimatePresence>
        {alerts.map((alert, i) => {
          if (dismissed.has(i)) return null;
          const c = COLORS[alert.severity || "info"];
          return (
            <motion.div
              key={i}
              initial={{ opacity: 0, x: 40 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 40 }}
              style={{
                background: c.bg,
                color: c.text,
                border: "2px solid #111827",
                boxShadow: "4px 4px 0px #111827",
              }}
              className="flex items-start gap-3 p-4"
            >
              <AlertTriangle size={16} className="flex-shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                {alert.title && (
                  <p className="font-display font-800 text-sm mb-0.5">{alert.title}</p>
                )}
                {alert.message && (
                  <p className="font-mono text-xs opacity-80">{alert.message}</p>
                )}
              </div>
              <button
                onClick={() => setDismissed((d) => new Set([...d, i]))}
                className="flex-shrink-0 opacity-70 hover:opacity-100 transition-opacity"
              >
                <X size={14} />
              </button>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}
