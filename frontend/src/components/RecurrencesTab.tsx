import React from "react";
import { Flame, ShieldAlert, Sparkles, TrendingDown } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { RecurrenceSummary, RecurringErrorStat } from "../types";
import { gradeMeta } from "../utils/format";

interface RecurrencesTabProps {
  recurrence: RecurrenceSummary | null;
}

function statusPill(status: RecurringErrorStat["status"]): {
  label: string;
  cls: string;
} {
  switch (status) {
    case "BLOCKING":
      return {
        label: "BLOQUANT",
        cls: "border-rose-500/50 bg-rose-500/20 text-rose-200",
      };
    case "RECIDIVIST":
      return {
        label: "RÉCIDIVE",
        cls: "border-amber-500/45 bg-amber-500/15 text-amber-200",
      };
    case "WATCH":
      return {
        label: "SOUS SURVEILLANCE",
        cls: "border-slate-500/35 bg-slate-500/10 text-slate-300",
      };
    case "CLEARED":
      return {
        label: "CORRIGÉ",
        cls: "border-emerald-500/35 bg-emerald-500/10 text-emerald-300",
      };
  }
}

export const RecurrencesTab: React.FC<RecurrencesTabProps> = ({ recurrence }) => {
  if (!recurrence || recurrence.total_games_reviewed === 0) {
    return (
      <div className="rounded-xl border border-dashed border-white/10 p-6 text-center text-xs text-slate-400">
        Analyse au moins une game pour activer le suivi multi-games des erreurs récurrentes.
      </div>
    );
  }

  const grade = gradeMeta(recurrence.discipline_grade);

  return (
    <div className="flex flex-col gap-4">
      {/* Discipline Score & Punitive Summary Card */}
      <div
        className={`rounded-xl border p-4 ${
          recurrence.discipline_grade === "CRITICAL_DEBT"
            ? "border-rose-500/40 bg-gradient-to-br from-rose-950/35 via-obsidian-950 to-obsidian-950 shadow-crimson-glow"
            : "border-white/[0.08] bg-obsidian-950/90"
        }`}
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <ShieldAlert
                className={`h-4 w-4 ${
                  recurrence.discipline_index < 50 ? "text-rose-400" : "text-hextech-gold"
                }`}
              />
              <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
                Indice de Discipline ({recurrence.window_size} dernières games)
              </span>
            </div>
            <div className="mt-2 flex items-baseline gap-2.5">
              <span className="font-mono text-3xl font-bold text-slate-100 tabular-nums">
                {recurrence.discipline_index}
              </span>
              <span className="font-mono text-xs text-slate-500">/ 100</span>
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[10px] font-bold ${grade.classes}`}
              >
                {grade.label}
              </span>
            </div>
          </div>

          <div className="text-right font-mono tabular-nums">
            <div className="text-[10px] uppercase text-slate-400">LP brûlés (fenêtre)</div>
            <div className="text-xl font-bold text-rose-400">
              -{recurrence.total_lp_burned_window} LP
            </div>
            <div className="mt-0.5 text-[11px] text-slate-400">
              Scout Stage 4 moy. :{" "}
              <span
                className={
                  recurrence.avg_scouting_stage4 < 3.5 ? "font-semibold text-rose-300" : "text-emerald-300"
                }
              >
                {recurrence.avg_scouting_stage4}
              </span>
              /5
            </div>
          </div>
        </div>

        {/* Discipline Progress Meter */}
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10">
          <div
            className={`h-full rounded-full transition-all duration-500 ${grade.barColor}`}
            style={{ width: `${Math.max(4, recurrence.discipline_index)}%` }}
          />
        </div>

        <p className="mt-2.5 text-[11px] text-slate-400">
          Toute erreur <span className="text-rose-300">CRITIQUE</span> répétée{" "}
          <span className="font-mono text-slate-200">≥ {recurrence.alert_threshold}×</span> sur{" "}
          <span className="font-mono text-slate-200">{recurrence.window_size}</span> games bloque
          ton Indice de Discipline jusqu&apos;à disparition complète.
        </p>
      </div>

      {/* Ranked Recurring Labeled Mistakes */}
      <div className="flex flex-col gap-2.5">
        <div className="flex items-center justify-between">
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Erreurs labellisées les plus fréquentes ({recurrence.recurring_errors.length})
          </h3>
          <span className="font-mono text-[10px] text-slate-500">
            Trié par gravité & série
          </span>
        </div>

        {recurrence.recurring_errors.map((err) => {
          const pill = statusPill(err.status);
          const isBlocking = err.status === "BLOCKING";
          const ratioPct = Math.min(
            100,
            Math.round((err.count_in_window / Math.max(recurrence.window_size, 1)) * 100),
          );

          return (
            <article
              key={err.tag}
              className={`rounded-xl border p-3.5 transition ${
                isBlocking
                  ? "border-l-4 border-rose-500/35 border-l-rose-500 bg-gradient-to-r from-rose-950/35 to-obsidian-950 shadow-crimson-glow"
                  : err.status === "RECIDIVIST"
                    ? "border-l-4 border-amber-500/25 border-l-amber-400 bg-obsidian-950/90"
                    : "border-white/[0.07] bg-obsidian-950/75"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span
                    className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] font-bold ${pill.cls}`}
                  >
                    {isBlocking && <Flame className="h-3 w-3 text-rose-400" />}
                    {pill.label}
                  </span>
                  <span className="font-mono text-[11px] font-semibold text-slate-200">
                    {err.tag}
                  </span>
                  {err.origin === "ai_discovered" && (
                    <span
                      title={
                        err.parent_tag
                          ? `Label précis découvert par le coach (spécialisation de ${err.parent_tag})`
                          : "Label précis découvert dynamiquement par le coach"
                      }
                      className="inline-flex items-center gap-1 rounded border border-violet-500/35 bg-violet-500/15 px-1.5 py-0.5 font-mono text-[9px] font-semibold uppercase text-violet-200"
                    >
                      <Sparkles className="h-2.5 w-2.5" />
                      Découvert{err.parent_tag ? ` · ↳ ${err.parent_tag}` : ""}
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-2 font-mono text-xs tabular-nums">
                  {err.current_streak >= 2 && (
                    <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] font-bold text-rose-300">
                      {err.current_streak} games d&apos;affilée
                    </span>
                  )}
                  <span className="font-semibold text-rose-400">-{err.lp_burned} LP</span>
                </div>
              </div>

              <div className="mt-1.5 flex items-center justify-between gap-2">
                <h4 className="text-xs font-semibold text-slate-100">{err.label}</h4>
                <span className="font-mono text-[11px] text-slate-400 tabular-nums">
                  {err.count_in_window}/{recurrence.window_size} récentes (total: {err.total_count})
                </span>
              </div>

              {/* Frequency bar */}
              <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/[0.07]">
                <div
                  className={`h-full rounded-full ${
                    isBlocking
                      ? "bg-rose-500"
                      : err.status === "RECIDIVIST"
                        ? "bg-amber-400"
                        : "bg-slate-400"
                  }`}
                  style={{ width: `${Math.max(8, ratioPct)}%` }}
                />
              </div>

              <p className="mt-2 text-[11px] leading-relaxed text-slate-300">
                <span className="font-semibold text-hextech-goldSoft">Action corrective : </span>
                {err.recommendation}
              </p>
            </article>
          );
        })}
      </div>

      {/* Multi-Game LP Burn Trend */}
      {recurrence.trend_series.length > 1 && (
        <div className="rounded-xl border border-white/[0.08] bg-obsidian-950/90 p-3.5">
          <div className="mb-2 flex items-center gap-2">
            <TrendingDown className="h-4 w-4 text-rose-400" />
            <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
              LP évitables perdus par partie
            </h3>
          </div>
          <div className="h-32 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={recurrence.trend_series}
                margin={{ top: 4, right: 8, left: -20, bottom: 0 }}
              >
                <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
                <XAxis
                  dataKey="label"
                  tick={{ fill: "#94a3b8", fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fill: "#fb7185", fontSize: 10 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0D1119",
                    border: "1px solid rgba(255,255,255,0.12)",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Bar
                  dataKey="lp_lost"
                  name="LP brûlés"
                  fill="#F43F5E"
                  radius={[4, 4, 0, 0]}
                  barSize={24}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};
