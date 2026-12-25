import React from "react";
import { AlertTriangle, ArrowRight, Flame, ShieldAlert } from "lucide-react";
import type { RecurrenceSummary } from "../types";
import { gradeMeta } from "../utils/format";

interface RecurrenceBannerProps {
  recurrence: RecurrenceSummary | null;
  onJumpToRecurrences: () => void;
}

export const RecurrenceBanner: React.FC<RecurrenceBannerProps> = ({
  recurrence,
  onJumpToRecurrences,
}) => {
  if (!recurrence || recurrence.total_games_reviewed === 0) return null;

  const hasBlocking = recurrence.active_alerts.some((a) => a.status === "BLOCKING");
  const grade = gradeMeta(recurrence.discipline_grade);

  return (
    <div
      className={`border-b transition-colors ${
        hasBlocking
          ? "border-rose-500/30 bg-gradient-to-r from-rose-950/55 via-obsidian-900/95 to-obsidian-950"
          : "border-white/[0.06] bg-obsidian-900/70"
      }`}
    >
      <div className="mx-auto flex max-w-[1680px] flex-wrap items-center justify-between gap-3 px-4 py-2">
        {/* Left: Discipline Index + Active Debt Label */}
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            {hasBlocking ? (
              <ShieldAlert className="h-4 w-4 text-rose-400" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-amber-400" />
            )}
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
              Discipline
            </span>
            <span
              className={`rounded border px-1.5 py-0.5 font-mono text-[11px] font-bold tabular-nums ${grade.classes}`}
            >
              {recurrence.discipline_index}/100 · {grade.label}
            </span>
          </div>

          <div className="hidden h-4 w-px bg-white/10 md:block" />

          <div className="flex items-center gap-1.5 font-mono text-xs text-slate-300 tabular-nums">
            <span className="text-slate-400">LP brûlés ({recurrence.window_size}G) :</span>
            <span className="font-semibold text-rose-400">
              -{recurrence.total_lp_burned_window} LP
            </span>
          </div>
        </div>

        {/* Center/Right: Clickable Recurring Mistake Debt Pills */}
        <div className="flex flex-wrap items-center gap-2">
          {recurrence.active_alerts.slice(0, 3).map((alert) => {
            const isBlocking = alert.status === "BLOCKING";
            return (
              <button
                key={alert.tag}
                type="button"
                onClick={onJumpToRecurrences}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium transition ${
                  isBlocking
                    ? "border-rose-500/45 bg-rose-500/15 text-rose-200 hover:bg-rose-500/25"
                    : "border-amber-500/35 bg-amber-500/10 text-amber-200 hover:bg-amber-500/20"
                }`}
              >
                {isBlocking && <Flame className="h-3 w-3 text-rose-400" />}
                <span className="font-mono text-[10px] tracking-tight">{alert.tag}</span>
                <span className="rounded bg-black/30 px-1 font-mono text-[10px] font-semibold tabular-nums">
                  ×{alert.count_in_window}
                  {alert.current_streak >= 2 ? ` · ${alert.current_streak} d'affilée` : ""}
                </span>
              </button>
            );
          })}

          <button
            type="button"
            onClick={onJumpToRecurrences}
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-slate-300 transition hover:bg-white/5 hover:text-white"
          >
            Bilan complet
            <ArrowRight className="h-3 w-3" />
          </button>
        </div>
      </div>
    </div>
  );
};
