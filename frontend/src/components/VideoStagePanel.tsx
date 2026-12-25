import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  Eye,
  Film,
  Pause,
  Play,
  RefreshCw,
  Upload,
} from "lucide-react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { GameRecord } from "../types";
import { formatTimestamp, severityBadge } from "../utils/format";

interface TimelineMarker {
  id: string;
  timestamp_sec: number;
  stage: string;
  label: string;
  kind: "CRITICAL" | "MAJOR" | "MINOR" | "AUGMENT" | "POSITIONING";
}

interface VideoStagePanelProps {
  game: GameRecord | null;
  seekTarget: { ts: number; nonce: number } | null;
  onSelectTimestamp: (ts: number) => void;
  onUploadFile: (file: File) => void;
  onReExtract: (gameId: string) => void;
  extracting: boolean;
}

export const VideoStagePanel: React.FC<VideoStagePanelProps> = ({
  game,
  seekTarget,
  onSelectTimestamp,
  onUploadFile,
  onReExtract,
  extracting,
}) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [currentTime, setCurrentTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [playbackRate, setPlaybackRate] = useState(1);

  const hasVideo = Boolean(game && game.video_path && !game.is_demo);
  const duration = Math.max(game?.duration_sec || 2000, 1);

  useEffect(() => {
    if (!seekTarget) return;
    setCurrentTime(seekTarget.ts);
    if (videoRef.current && hasVideo) {
      videoRef.current.currentTime = seekTarget.ts;
    }
  }, [seekTarget, hasVideo]);

  useEffect(() => {
    setCurrentTime(0);
    setPlaying(false);
  }, [game?.id]);

  const markers = useMemo<TimelineMarker[]>(() => {
    if (!game?.review) return [];
    const items: TimelineMarker[] = [];
    for (const tp of game.review.turning_points) {
      items.push({
        id: tp.id,
        timestamp_sec: tp.timestamp_sec,
        stage: tp.stage,
        label: tp.title,
        kind: tp.severity,
      });
    }
    for (const aug of game.review.augment_audits) {
      items.push({
        id: `aug-${aug.stage}`,
        timestamp_sec: aug.timestamp_sec,
        stage: aug.stage,
        label: `Augment ${aug.stage}: ${aug.chosen} (${aug.verdict})`,
        kind: "AUGMENT",
      });
    }
    for (const pos of game.review.positioning_audits) {
      items.push({
        id: `pos-${pos.stage}-${pos.timestamp_sec}`,
        timestamp_sec: pos.timestamp_sec,
        stage: pos.stage,
        label: `Positionnement ${pos.stage}: ${pos.issue}`,
        kind: "POSITIONING",
      });
    }
    return items.sort((a, b) => a.timestamp_sec - b.timestamp_sec);
  }, [game]);

  const activeMarker = useMemo(() => {
    if (markers.length === 0) return null;
    return markers.reduce((best, curr) =>
      Math.abs(curr.timestamp_sec - currentTime) < Math.abs(best.timestamp_sec - currentTime)
        ? curr
        : best,
    );
  }, [markers, currentTime]);

  const activeTurningPoint = useMemo(() => {
    if (!game?.review) return null;
    return (
      game.review.turning_points.find(
        (tp) => Math.abs(tp.timestamp_sec - currentTime) <= 45,
      ) ?? game.review.turning_points[0] ?? null
    );
  }, [game, currentTime]);

  const togglePlay = () => {
    if (!videoRef.current) return;
    if (videoRef.current.paused) {
      void videoRef.current.play();
      setPlaying(true);
    } else {
      videoRef.current.pause();
      setPlaying(false);
    }
  };

  const cycleSpeed = () => {
    const speeds = [1, 1.5, 2];
    const next = speeds[(speeds.indexOf(playbackRate) + 1) % speeds.length];
    setPlaybackRate(next);
    if (videoRef.current) videoRef.current.playbackRate = next;
  };

  const markerDotColor = (kind: TimelineMarker["kind"]) => {
    switch (kind) {
      case "CRITICAL":
        return "bg-rose-500 ring-rose-400/50";
      case "MAJOR":
        return "bg-amber-400 ring-amber-300/40";
      case "MINOR":
        return "bg-slate-400 ring-slate-300/30";
      case "AUGMENT":
        return "bg-violet-400 ring-violet-300/40";
      case "POSITIONING":
        return "bg-sky-400 ring-sky-300/40";
    }
  };

  const chartData = useMemo(() => {
    if (game?.review?.scouting_by_stage?.length) {
      return game.review.scouting_by_stage.map((s) => ({
        stage: s.stage,
        scouts: s.scout_count,
        minReq: s.recommended_min,
        hp: s.hp_end,
      }));
    }
    if (game?.extraction?.scouting_by_stage_estimate) {
      return Object.entries(game.extraction.scouting_by_stage_estimate).map(
        ([stage, count]) => ({
          stage,
          scouts: count,
          minReq: stage.includes("4") || stage.includes("5") ? 5 : 3,
          hp: 100,
        }),
      );
    }
    return [];
  }, [game]);

  return (
    <section className="flex flex-col gap-3">
      {/* Main Video / Tactical Replay Stage */}
      <div className="overflow-hidden rounded-xl border border-white/[0.08] bg-obsidian-900 shadow-panel">
        <div className="flex items-center justify-between border-b border-white/[0.06] px-3.5 py-2">
          <div className="flex items-center gap-2 text-xs">
            <Film className="h-3.5 w-3.5 text-hextech-gold" />
            <span className="font-medium text-slate-200">
              {game ? game.title : "Aucune partie sélectionnée"}
            </span>
            {game && (
              <span className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
                {game.set_name} · {game.comp_name}
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {hasVideo && game && (
              <button
                type="button"
                disabled={extracting}
                onClick={() => onReExtract(game.id)}
                className="inline-flex items-center gap-1 rounded-md border border-white/10 bg-obsidian-850 px-2 py-1 text-[11px] text-slate-300 transition hover:border-white/25 hover:text-white disabled:opacity-50"
              >
                <RefreshCw className={`h-3 w-3 ${extracting ? "animate-spin" : ""}`} />
                Ré-extraire
              </button>
            )}
            <span className="font-mono text-xs text-hextech-goldSoft tabular-nums">
              {formatTimestamp(currentTime)} / {formatTimestamp(duration)}
            </span>
          </div>
        </div>

        {/* Video Element OR Interactive Demo Tactical Canvas */}
        <div className="relative aspect-video w-full bg-obsidian-950">
          {hasVideo && game ? (
            <video
              ref={videoRef}
              src={`/api/games/${game.id}/video`}
              className="h-full w-full object-contain"
              controls
              onTimeUpdate={(e) => setCurrentTime(e.currentTarget.currentTime)}
              onPlay={() => setPlaying(true)}
              onPause={() => setPlaying(false)}
            />
          ) : (
            <div className="flex h-full flex-col justify-between bg-gradient-to-br from-obsidian-900 via-obsidian-950 to-obsidian-900 p-5">
              <div className="flex items-center justify-between">
                <span className="rounded-full border border-hextech-gold/30 bg-hextech-gold/10 px-2.5 py-0.5 font-mono text-[10px] uppercase tracking-wider text-hextech-goldSoft">
                  Aperçu Tactique · Partie Démo
                </span>
                {activeMarker && (
                  <span className="font-mono text-xs text-slate-300 tabular-nums">
                    Stage {activeMarker.stage} · {formatTimestamp(activeMarker.timestamp_sec)}
                  </span>
                )}
              </div>

              {/* Dynamic Turning Point Focus Card */}
              <div className="my-auto flex flex-col items-center text-center">
                {activeTurningPoint ? (
                  <div className="max-w-lg rounded-xl border border-white/10 bg-obsidian-850/90 p-4 text-left shadow-panel">
                    <div className="mb-1.5 flex items-center justify-between gap-2">
                      <span
                        className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-semibold ${severityBadge(
                          activeTurningPoint.severity,
                        )}`}
                      >
                        {activeTurningPoint.severity} · {activeTurningPoint.error_tag}
                      </span>
                      <span className="font-mono text-xs font-semibold text-rose-400 tabular-nums">
                        -{activeTurningPoint.lp_cost} LP
                      </span>
                    </div>
                    <h3 className="text-sm font-semibold text-slate-100">
                      [{activeTurningPoint.stage}] {activeTurningPoint.title}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-slate-300">
                      {activeTurningPoint.what_happened}
                    </p>
                    <p className="mt-2 border-t border-white/[0.07] pt-2 text-xs text-emerald-300/90">
                      <span className="font-semibold text-emerald-300">Play Challenger : </span>
                      {activeTurningPoint.challenger_play}
                    </p>
                  </div>
                ) : (
                  <p className="text-sm text-slate-400">
                    Importe un enregistrement TFTAcademy `.mp4` pour activer le lecteur synchronisé.
                  </p>
                )}
              </div>

              <div className="flex items-center justify-between gap-3 border-t border-white/[0.06] pt-3 text-xs text-slate-400">
                <span>
                  Clique un marqueur de la timeline ou un moment tournant à droite pour sauter au timestamp.
                </span>
                <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-white/15 bg-white/5 px-2.5 py-1 text-[11px] font-medium text-slate-200 transition hover:border-hextech-gold/40 hover:text-hextech-goldSoft">
                  <Upload className="h-3 w-3" />
                  Charger un .mp4
                  <input
                    type="file"
                    accept=".mp4,.mkv,.mov"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) onUploadFile(f);
                    }}
                  />
                </label>
              </div>
            </div>
          )}
        </div>

        {/* Custom Interactive Severity Timeline */}
        <div className="border-t border-white/[0.06] bg-obsidian-950/80 px-4 py-3">
          <div className="mb-2 flex items-center justify-between">
            <div className="flex items-center gap-2">
              {hasVideo && (
                <>
                  <button
                    type="button"
                    onClick={togglePlay}
                    className="inline-flex h-6 w-6 items-center justify-center rounded border border-white/10 bg-obsidian-850 text-slate-200 hover:border-white/25"
                  >
                    {playing ? <Pause className="h-3 w-3" /> : <Play className="h-3 w-3" />}
                  </button>
                  <button
                    type="button"
                    onClick={cycleSpeed}
                    className="rounded border border-white/10 bg-obsidian-850 px-1.5 py-0.5 font-mono text-[10px] text-slate-300 hover:border-white/25"
                  >
                    {playbackRate}x
                  </button>
                </>
              )}
              <span className="text-[11px] font-medium text-slate-400">
                Timeline des événements clés
              </span>
            </div>

            <div className="flex items-center gap-3 text-[10px] text-slate-400">
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-rose-500" /> Critique
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-amber-400" /> Majeure
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-violet-400" /> Augment
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2 w-2 rounded-full bg-sky-400" /> Position
              </span>
            </div>
          </div>

          {/* Scrub track */}
          <div
            className="relative h-7 cursor-pointer select-none rounded-lg border border-white/[0.06] bg-obsidian-900"
            onClick={(e) => {
              const rect = e.currentTarget.getBoundingClientRect();
              const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
              onSelectTimestamp(Math.round(ratio * duration));
            }}
          >
            {/* Progress fill */}
            <div
              className="absolute inset-y-0 left-0 rounded-l-lg bg-hextech-gold/15 transition-all"
              style={{ width: `${Math.min(100, (currentTime / duration) * 100)}%` }}
            />

            {/* Playhead */}
            <div
              className="pointer-events-none absolute inset-y-0 w-0.5 bg-hextech-gold"
              style={{ left: `${Math.min(100, (currentTime / duration) * 100)}%` }}
            />

            {/* Markers */}
            {markers.map((m) => {
              const leftPct = Math.min(98, Math.max(2, (m.timestamp_sec / duration) * 100));
              return (
                <button
                  key={m.id}
                  type="button"
                  title={`[${m.stage} · ${formatTimestamp(m.timestamp_sec)}] ${m.label}`}
                  onClick={(ev) => {
                    ev.stopPropagation();
                    onSelectTimestamp(m.timestamp_sec);
                  }}
                  style={{ left: `${leftPct}%` }}
                  className={`absolute top-1/2 h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-4 transition hover:scale-125 ${markerDotColor(
                    m.kind,
                  )}`}
                />
              );
            })}
          </div>
        </div>
      </div>

      {/* Stage Telemetry: HP Economy & Scouting Frequency */}
      <div className="rounded-xl border border-white/[0.08] bg-obsidian-900 p-4 shadow-panel">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-hextech-cyan" />
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
              Télémétrie par Stage · HP & Fréquence de Scouting
            </h2>
          </div>
          <div className="flex items-center gap-2 text-[11px] text-slate-400">
            <Eye className="h-3.5 w-3.5 text-sky-400" />
            <span>Barres = Tes scouts · Pointillés = Standard Challenger</span>
          </div>
        </div>

        {chartData.length > 0 ? (
          <div className="h-44 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData} margin={{ top: 6, right: 12, left: -16, bottom: 0 }}>
                <CartesianGrid stroke="rgba(255,255,255,0.05)" vertical={false} />
                <XAxis
                  dataKey="stage"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  axisLine={{ stroke: "rgba(255,255,255,0.08)" }}
                  tickLine={false}
                />
                <YAxis
                  yAxisId="left"
                  domain={[0, 8]}
                  tick={{ fill: "#38bdf8", fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  domain={[0, 100]}
                  tick={{ fill: "#d6b26e", fontSize: 11 }}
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
                  yAxisId="left"
                  dataKey="scouts"
                  name="Scouts effectués"
                  fill="#38BDF8"
                  radius={[4, 4, 0, 0]}
                  barSize={26}
                />
                <Line
                  yAxisId="left"
                  type="monotone"
                  dataKey="minReq"
                  name="Min. Challenger"
                  stroke="#F43F5E"
                  strokeDasharray="4 4"
                  strokeWidth={2}
                  dot={{ r: 3, fill: "#F43F5E" }}
                />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="hp"
                  name="HP fin de stage"
                  stroke="#D6B26E"
                  strokeWidth={2}
                  dot={{ r: 3, fill: "#D6B26E" }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="flex h-36 items-center justify-center rounded-lg border border-dashed border-white/10 text-xs text-slate-500">
            Lance une extraction ou importe une analyse pour afficher la télémétrie par stage.
          </div>
        )}
      </div>
    </section>
  );
};
