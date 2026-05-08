"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { createPortal } from "react-dom";
import { AnimatePresence, motion } from "framer-motion";

interface Props {
  text: string;
  side?: "top" | "bottom";
}

export default function InfoTooltip({ text, side = "top" }: Props) {
  const [open, setOpen] = useState(false);
  const [pos, setPos]   = useState({ top: 0, left: 0 });
  const btnRef          = useRef<HTMLButtonElement>(null);

  const calcPos = useCallback(() => {
    if (!btnRef.current) return;
    const r = btnRef.current.getBoundingClientRect();
    setPos({
      top:  side === "top" ? r.top + window.scrollY  : r.bottom + window.scrollY,
      left: r.left + r.width / 2 + window.scrollX,
    });
  }, [side]);

  const show = () => { calcPos(); setOpen(true);  };
  const hide = () => setOpen(false);

  // Close on scroll / resize
  useEffect(() => {
    if (!open) return;
    const close = () => setOpen(false);
    window.addEventListener("scroll", close, { passive: true });
    window.addEventListener("resize", close);
    return () => {
      window.removeEventListener("scroll", close);
      window.removeEventListener("resize", close);
    };
  }, [open]);

  const tooltip = (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0, y: side === "top" ? 4 : -4, scale: 0.96 }}
          animate={{ opacity: 1, y: 0, scale: 1 }}
          exit={{ opacity: 0, y: side === "top" ? 4 : -4, scale: 0.96 }}
          transition={{ duration: 0.15, ease: "easeOut" }}
          onMouseEnter={() => setOpen(true)}
          onMouseLeave={hide}
          style={{
            position:  "absolute",
            zIndex:    9999,
            width:     260,
            top:       side === "top" ? pos.top - 8 : pos.top + 8,
            left:      pos.left,
            transform: side === "top"
              ? "translate(-50%, -100%)"
              : "translate(-50%, 0%)",
            background:  "var(--bg)",
            border:      "2px solid var(--border)",
            boxShadow:   "3px 3px 0 var(--border)",
            padding:     12,
            pointerEvents: "auto",
          }}
        >
          <p className="font-mono text-[11px] leading-relaxed opacity-70">{text}</p>
        </motion.div>
      )}
    </AnimatePresence>
  );

  return (
    <span className="relative inline-flex items-center">
      <button
        ref={btnRef}
        type="button"
        onMouseEnter={show}
        onMouseLeave={hide}
        onClick={() => { if (open) hide(); else show(); }}
        aria-label="More info"
        className="flex items-center justify-center rounded-full transition-opacity hover:opacity-100"
        style={{
          width:      16,
          height:     16,
          border:     "1.5px solid currentColor",
          opacity:    0.35,
          fontSize:   9,
          fontFamily: "var(--font-mono, monospace)",
          fontWeight: 700,
          lineHeight: 1,
          flexShrink: 0,
          cursor:     "help",
        }}
      >
        i
      </button>

      {typeof document !== "undefined" && createPortal(tooltip, document.body)}
    </span>
  );
}
