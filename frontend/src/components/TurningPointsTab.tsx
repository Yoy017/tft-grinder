import React from "react";
import { AlertOctagon, ArrowUpRight, CheckCircle2, Clock, Flame } from "lucide-react";
import type { GameRecord, RecurrenceSummary } from "../types";
import { formatTimestamp, scoreTextColor, severityBadge } from "../utils/format";

interface TurningPointsTabProps {
  game: GameRecord;
  recurrence: RecurrenceSummary | null;
  onSeek: (ts: number) => void;
}

export const TurningPointsTab: React.FC<TurningPointsTabProps> = ({
  game,
  recurrence,
  onSeek,
}) => {
  const review = game.review;
  if (!review) {
    return (
      <div className="rounded-xl border border-dashed border-white/10 bg-obsidian-950/60 p-6 text-center">
        <p className="text-sm font-medium text-slate-200">
          Cette game n&apos;a pas encore de coaching IA.
        </p>
        <p className="mt-1 text-xs text-slate-400">
          Clique sur <strong className="text-hextech-goldSoft">Analyser / Pack IA</strong> dans la barre
          du haut pour lancer la review via Antigravity, Copilot, Gemini gratuit ou Ollama.
        </p>
      </div>
    );
  }

  const blockingTags = new Set(
    (recurrence?.active_alerts ?? [])
      .filter((a) => a.status === "BLOCKING")
      .map((a) => a.tag),
  );

  const pillars = [
    { label: "Moments clés", value: review.pillar_scores.turning_points },
    { label: "Augments", value: review.pillar_scores.augments },
    { label: "Positionnement", value: review.pillar_scores.positioning },
    { label: "Scouting", value: review.pillar_scores.scouting },
    { label: "Tempo / Éco", value: review.pillar_scores.tempo_eco },
  ];

  return (
    <div className="flex flex-col gap-4">
      {/* Harsh KPI Strip */}
      <div className="grid grid-cols-3 gap-2.5">
        <div className="rounded-lg border border-white/[0.07] bg-obsidian-950/80 p-3">
          <div className="text-[10px] font-medium uppercase tracking-wider text-slate-400">
            Note Challenger
          </div>
          <div
            className={`mt-1 font-mono text-2xl font-bold tabular-nums ${scoreTextColor(
              review.overall_score,
            )}`}
          >
            {review.overall_score.toFixed(1)}
            <span className="text-xs font-normal text-slate-500">/10</span>
          </div>
        </div>

        <div className="rounded-lg border border-rose-500/25 bg-rose-950/20 p-3">
          <div className="text-[10px] font-medium uppercase tracking-wider text-rose-300/80">
            LP brûlés
          </div>
          <div className="mt-1 font-mono text-2xl font-bold text-rose-400 tabular-nums">
            -{review.estimated_lp_lost}
            <span className="ml-1 text-xs font-normal text-rose-300/70">LP</span>
          </div>
        </div>

        <div className="rounded-lg border border-white/[0.07] bg-obsidian-950/80 p-3">
          <div className="text-[10px] font-medium uppercase tracking-wider text-slate-400">
            Places perdues
          </div>
          <div className="mt-1 font-mono text-2xl font-bold text-amber-300 tabular-nums">
            -{review.estimated_placements_lost.toFixed(1)}
          </div>
        </div>
      </div>

      {/* Ruthless Verdict */}
      <div className="rounded-xl border border-rose-500/25 bg-gradient-to-br from-rose-950/25 to-obsidian-950 p-3.5">
        <div className="mb-1.5 flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-rose-300">
            <AlertOctagon className="h-3.5 w-3.5" />
            Verdict du Coach
          </span>
          <span className="font-mono text-[10px] text-slate-400">
            {review.analysis_mode === "deep" ? "DEEP AUDIT" : "STANDARD"} · {review.analyzer}
          </span>
        </div>
        <p className="text-xs leading-relaxed text-slate-200">{review.summary_verdict}</p>

        {/* Pillar mini bars */}
        <div className="mt-3 grid grid-cols-5 gap-2 border-t border-white/[0.06] pt-3">
          {pillars.map((p) => (
            <div key={p.label}>
              <div className="flex items-center justify-between text-[10px]">
                <span className="truncate text-slate-400">{p.label}</span>
                <span className={`font-mono font-semibold tabular-nums ${scoreTextColor(p.value)}`}>
                  {p.value.toFixed(1)}
                </span>
              </div>
              <div className="mt-1 h-1 overflow-hidden rounded-full bg-white/10">
                <div
                  className={`h-full rounded-full ${
                    p.value < 5 ? "bg-rose-500" : p.value < 7 ? "bg-amber-400" : "bg-emerald-400"
                  }`}
                  style={{ width: `${Math.min(100, p.value * 10)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Turning Points List */}
      <div className="flex flex-col gap-2.5">
        <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Moments tournants & erreurs majeures ({review.turning_points.length})
        </h3>

        {review.turning_points.map((tp) => {
          const isRecidivist = blockingTags.has(tp.error_tag);
          return (
            <article
              key={tp.id}
              onClick={() => onSeek(tp.timestamp_sec)}
              className={`group cursor-pointer rounded-xl border bg-obsidian-950/90 p-3.5 transition hover:bg-obsidian-850 ${
                tp.severity === "CRITICAL"
                  ? "border-l-4 border-white/[0.08] border-l-rose-500 shadow-crimson-glow"
                  : "border-l-4 border-white/[0.08] border-l-amber-400"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span
                    className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold ${severityBadge(
                      tp.severity,
                    )}`}
                  >
                    {tp.severity}
                  </span>
                  <span className="rounded border border-white/10 bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                    {tp.error_tag}
                  </span>
                  {isRecidivist && (
                    <span className="inline-flex items-center gap-1 rounded bg-rose-500/20 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-rose-300">
                      <Flame className="h-2.5 w-2.5" /> RÉCIDIVE
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2 font-mono text-[11px] tabular-nums">
                  <span className="font-semibold text-rose-400">-{tp.lp_cost} LP</span>
                  <span className="inline-flex items-center gap-1 rounded bg-obsidian-800 px-1.5 py-0.5 text-hextech-goldSoft group-hover:bg-hextech-gold/20">
                    <Clock className="h-3 w-3" />
                    {tp.stage} · {formatTimestamp(tp.timestamp_sec)}
                    <ArrowUpRight className="h-3 w-3" />
                  </span>
                </div>
              </div>

              <h4 className="mt-2 text-sm font-semibold text-slate-100">{tp.title}</h4>

              <div className="mt-2 space-y-1.5 text-xs leading-relaxed">
                <p className="text-slate-300">
                  <span className="font-medium text-slate-400">Fait : </span>
                  {tp.what_happened}
                </p>
                <p className="text-rose-200/90">
                  <span className="font-medium text-rose-300">Coût : </span>
                  {tp.consequence}
                </p>
                <p className="rounded-lg border border-emerald-500/20 bg-emerald-500/[0.06] px-2.5 py-1.5 text-emerald-200">
                  <span className="font-semibold text-emerald-300">Play Challenger : </span>
                  {tp.challenger_play}
                </p>
              </div>
            </article>
          );
        })}
      </div>

      {/* Non-Negotiable Next Session Mandates */}
      {review.next_session_mandates.length > 0 && (
        <div className="rounded-xl border border-hextech-gold/25 bg-hextech-gold/[0.05] p-3.5">
          <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-hextech-goldSoft">
            Ordres non négociables — Prochaine session
          </h3>
          <ul className="space-y-1.5">
            {review.next_session_mandates.map((m, idx) => (
              <li key={idx} className="flex items-start gap-2 text-xs text-slate-200">
                <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-hextech-gold" />
                <span>{m}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
