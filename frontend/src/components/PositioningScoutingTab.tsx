import React from "react";
import { ArrowUpRight, Clock, Eye, Shield } from "lucide-react";
import type { GameRecord, StageScoutingStat } from "../types";
import { formatTimestamp, severityBadge } from "../utils/format";

interface PositioningScoutingTabProps {
  game: GameRecord;
  onSeek: (ts: number) => void;
}

function scoutBadge(v: StageScoutingStat["verdict"]): string {
  switch (v) {
    case "GOOD":
      return "border-emerald-500/35 bg-emerald-500/10 text-emerald-300";
    case "LOW":
      return "border-amber-500/35 bg-amber-500/10 text-amber-300";
    case "CRITICAL":
      return "border-rose-500/50 bg-rose-500/15 text-rose-300";
  }
}

export const PositioningScoutingTab: React.FC<PositioningScoutingTabProps> = ({
  game,
  onSeek,
}) => {
  const review = game.review;
  if (!review) {
    return (
      <div className="rounded-xl border border-dashed border-white/10 p-6 text-center text-xs text-slate-400">
        Lance l&apos;analyse IA pour obtenir le détail de positionnement et de scouting.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      {/* Scouting Compliance Table */}
      <div className="rounded-xl border border-white/[0.08] bg-obsidian-950/90 p-3.5">
        <div className="mb-2.5 flex items-center gap-2">
          <Eye className="h-4 w-4 text-sky-400" />
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-200">
            Discipline de Scouting par Stage
          </h3>
        </div>

        <div className="overflow-hidden rounded-lg border border-white/[0.06]">
          <table className="w-full text-left text-xs">
            <thead className="bg-obsidian-900 text-[10px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-3 py-2">Stage</th>
                <th className="px-3 py-2">Tes scouts</th>
                <th className="px-3 py-2">Min. Challenger</th>
                <th className="px-3 py-2">HP fin</th>
                <th className="px-3 py-2 text-right">Statut</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.05] font-mono tabular-nums">
              {review.scouting_by_stage.map((row) => (
                <tr key={row.stage} className="hover:bg-white/[0.02]">
                  <td className="px-3 py-2 font-sans font-medium text-slate-200">
                    {row.stage}
                  </td>
                  <td
                    className={`px-3 py-2 font-semibold ${
                      row.scout_count < row.recommended_min ? "text-rose-400" : "text-emerald-300"
                    }`}
                  >
                    {row.scout_count}
                  </td>
                  <td className="px-3 py-2 text-slate-400">{row.recommended_min}</td>
                  <td className="px-3 py-2 text-hextech-goldSoft">{row.hp_end} HP</td>
                  <td className="px-3 py-2 text-right">
                    <span
                      className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${scoutBadge(
                        row.verdict,
                      )}`}
                    >
                      {row.verdict}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Decisive Combat Positioning Audits */}
      <div className="flex flex-col gap-2.5">
        <div className="flex items-center gap-2">
          <Shield className="h-4 w-4 text-hextech-gold" />
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Combats décisifs & Positionnement ({review.positioning_audits.length})
          </h3>
        </div>

        {review.positioning_audits.map((pos, idx) => (
          <article
            key={`${pos.stage}-${idx}`}
            onClick={() => onSeek(pos.timestamp_sec)}
            className={`cursor-pointer rounded-xl border bg-obsidian-950/90 p-3.5 transition hover:bg-obsidian-850 ${
              pos.severity === "CRITICAL"
                ? "border-l-4 border-white/[0.08] border-l-rose-500 shadow-crimson-glow"
                : "border-white/[0.08]"
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span
                  className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold ${severityBadge(
                    pos.severity,
                  )}`}
                >
                  {pos.severity}
                </span>
                <span
                  className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold ${
                    pos.result === "LOSS"
                      ? "bg-rose-500/15 text-rose-300"
                      : "bg-emerald-500/15 text-emerald-300"
                  }`}
                >
                  {pos.result} ({pos.hp_delta} HP)
                </span>
                {pos.error_tag && (
                  <span className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                    {pos.error_tag}
                  </span>
                )}
              </div>

              <span className="inline-flex items-center gap-1 font-mono text-[11px] text-hextech-goldSoft tabular-nums">
                <Clock className="h-3 w-3" />
                {pos.stage} · {formatTimestamp(pos.timestamp_sec)}
                <ArrowUpRight className="h-3 w-3" />
              </span>
            </div>

            <p className="mt-1.5 text-[11px] text-slate-400">{pos.matchup_note}</p>
            <p className="mt-2 text-xs text-slate-200">
              <span className="font-semibold text-rose-300">Erreur : </span>
              {pos.issue}
            </p>
            <p className="mt-1.5 rounded-lg border border-sky-500/20 bg-sky-500/[0.06] px-2.5 py-1.5 text-xs text-sky-200">
              <span className="font-semibold text-sky-300">Correction : </span>
              {pos.fix}
            </p>
          </article>
        ))}
      </div>
    </div>
  );
};
