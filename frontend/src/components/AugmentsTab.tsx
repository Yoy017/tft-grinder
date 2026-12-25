import React from "react";
import { ArrowUpRight, Clock, Sparkles } from "lucide-react";
import type { AugmentAudit, GameRecord } from "../types";
import { formatTimestamp } from "../utils/format";

interface AugmentsTabProps {
  game: GameRecord;
  onSeek: (ts: number) => void;
}

function verdictStyle(verdict: AugmentAudit["verdict"]): string {
  switch (verdict) {
    case "OPTIMAL":
      return "border-emerald-500/35 bg-emerald-500/10 text-emerald-300";
    case "QUESTIONABLE":
      return "border-amber-500/40 bg-amber-500/10 text-amber-300";
    case "GRIEF":
      return "border-rose-500/50 bg-rose-500/15 text-rose-300";
  }
}

export const AugmentsTab: React.FC<AugmentsTabProps> = ({ game, onSeek }) => {
  const audits = game.review?.augment_audits ?? [];
  if (audits.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-white/10 p-6 text-center text-xs text-slate-400">
        Aucun audit d&apos;Augments enregistré pour cette partie.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {audits.map((aug) => (
        <article
          key={`${aug.stage}-${aug.timestamp_sec}`}
          onClick={() => onSeek(aug.timestamp_sec)}
          className={`cursor-pointer rounded-xl border bg-obsidian-950/90 p-3.5 transition hover:bg-obsidian-850 ${
            aug.verdict === "GRIEF"
              ? "border-l-4 border-white/[0.08] border-l-rose-500 shadow-crimson-glow"
              : "border-white/[0.08]"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-md border border-violet-500/35 bg-violet-500/10 px-2 py-0.5 font-mono text-xs font-semibold text-violet-300">
                <Sparkles className="h-3 w-3" />
                Stage {aug.stage}
              </span>
              <span
                className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-bold ${verdictStyle(
                  aug.verdict,
                )}`}
              >
                {aug.verdict}
              </span>
              {aug.error_tag && (
                <span className="rounded bg-rose-500/15 px-1.5 py-0.5 font-mono text-[10px] text-rose-300">
                  {aug.error_tag}
                </span>
              )}
            </div>

            <span className="inline-flex items-center gap-1 font-mono text-[11px] text-hextech-goldSoft tabular-nums">
              <Clock className="h-3 w-3" />
              {formatTimestamp(aug.timestamp_sec)}
              <ArrowUpRight className="h-3 w-3" />
            </span>
          </div>

          {/* 3 Offered Options */}
          <div className="mt-3 grid grid-cols-3 gap-2">
            {aug.offered.map((opt) => {
              const isChosen = opt === aug.chosen;
              const isOptimal = opt === aug.optimal_pick;
              return (
                <div
                  key={opt}
                  className={`rounded-lg border px-2.5 py-2 text-xs ${
                    isChosen && aug.verdict === "GRIEF"
                      ? "border-rose-500/50 bg-rose-500/10 text-rose-200"
                      : isOptimal
                        ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
                        : isChosen
                          ? "border-hextech-gold/40 bg-hextech-gold/10 text-hextech-goldSoft"
                          : "border-white/[0.07] bg-obsidian-900 text-slate-400"
                  }`}
                >
                  <div className="font-medium leading-snug">{opt}</div>
                  <div className="mt-1 flex flex-wrap gap-1 font-mono text-[9px] uppercase">
                    {isChosen && (
                      <span className="rounded bg-black/35 px-1 py-0.5 text-slate-200">
                        Ton choix
                      </span>
                    )}
                    {isOptimal && (
                      <span className="rounded bg-emerald-500/20 px-1 py-0.5 text-emerald-300">
                        Optimal
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {aug.rerolled_from.length > 0 && (
            <p className="mt-2 text-[11px] text-slate-400">
              <span className="font-medium text-slate-300">Rerollés : </span>
              {aug.rerolled_from.join(", ")}
            </p>
          )}

          <p className="mt-2.5 text-xs leading-relaxed text-slate-300">{aug.critique}</p>
        </article>
      ))}
    </div>
  );
};
