import React, { useRef } from "react";
import {
  Crosshair,
  Flame,
  FolderOpen,
  Settings2,
  Sparkles,
  Trash2,
  Upload,
  Cpu,
} from "lucide-react";
import type { AnalysisSettings, GameRecord } from "../types";
import { placementColor, placementLabel } from "../utils/format";

interface TopBarProps {
  games: GameRecord[];
  selectedGame: GameRecord | null;
  settings: AnalysisSettings;
  uploading: boolean;
  onSelectGame: (gameId: string) => void;
  onUploadFile: (file: File) => void;
  onDeleteGame: (gameId: string) => void;
  onOpenReplayFolder: () => void;
  onOpenSettings: () => void;
  onOpenCalibration: () => void;
  onOpenPromptPack: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  games,
  selectedGame,
  settings,
  uploading,
  onSelectGame,
  onUploadFile,
  onDeleteGame,
  onOpenReplayFolder,
  onOpenSettings,
  onOpenCalibration,
  onOpenPromptPack,
}) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  return (
    <header className="sticky top-0 z-30 border-b border-white/[0.07] bg-obsidian-950/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1680px] flex-wrap items-center justify-between gap-3 px-4 py-2.5">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-hextech-gold/30 bg-gradient-to-br from-hextech-gold/20 to-obsidian-850 shadow-inner">
            <Flame className="h-4 w-4 text-hextech-gold" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-semibold tracking-wide text-slate-100">
                TFT WAR ROOM
              </h1>
              <span className="rounded-full border border-hextech-gold/25 bg-hextech-gold/10 px-2 py-0.5 font-mono text-[10px] font-medium uppercase tracking-wider text-hextech-goldSoft">
                {settings.current_elo} → {settings.target_elo}
              </span>
            </div>
            <p className="text-[11px] text-slate-400">
              {settings.deep_analysis ? (
                <span className="text-rose-300">Analyse avancée (Deep Audit)</span>
              ) : (
                <span>Analyse standard</span>
              )}{" "}
              ·{" "}
              {settings.strictness === "ruthless"
                ? "Coach Impitoyable"
                : "Coach Strict"}
            </p>
          </div>
        </div>

        {/* Game Selector */}
        <div className="flex flex-1 items-center justify-center gap-2 sm:max-w-xl">
          <select
            aria-label="Sélectionner une partie"
            value={selectedGame?.id ?? ""}
            onChange={(e) => onSelectGame(e.target.value)}
            className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-3 py-1.5 text-xs font-medium text-slate-100 outline-none transition hover:border-white/20 focus:border-hextech-gold/50"
          >
            {games.map((g) => (
              <option key={g.id} value={g.id} className="bg-obsidian-900 text-slate-100">
                {g.is_demo ? "[DÉMO] " : ""}
                {g.title}
                {g.review ? ` — ${g.review.overall_score.toFixed(1)}/10` : ` (${g.status})`}
              </option>
            ))}
          </select>

          {selectedGame && (
            <span
              className={`shrink-0 rounded-md border px-2 py-1 font-mono text-[11px] font-semibold tabular-nums ${placementColor(
                selectedGame.placement,
              )}`}
            >
              {placementLabel(selectedGame.placement)}
            </span>
          )}

          {selectedGame && !selectedGame.is_demo && (
            <button
              type="button"
              onClick={() => onDeleteGame(selectedGame.id)}
              title="Supprimer cette game"
              className="rounded-lg border border-white/10 bg-obsidian-900 p-1.5 text-slate-400 transition hover:border-rose-500/40 hover:text-rose-300"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          )}
        </div>

        {/* Primary Single-Page Actions */}
        <div className="flex items-center gap-2">
          <input
            ref={fileInputRef}
            type="file"
            accept=".mp4,.mkv,.mov"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) onUploadFile(f);
              e.target.value = "";
            }}
          />

          <button
            type="button"
            onClick={onOpenReplayFolder}
            title="Parcourir ton dossier TFTAcademy (sous-dossiers inclus)"
            className="inline-flex items-center gap-1.5 rounded-lg border border-hextech-gold/40 bg-hextech-gold/15 px-3 py-1.5 text-xs font-semibold text-hextech-goldSoft transition hover:bg-hextech-gold/25"
          >
            <FolderOpen className="h-3.5 w-3.5" />
            Replays
          </button>

          <button
            type="button"
            disabled={uploading}
            onClick={() => fileInputRef.current?.click()}
            title="Uploader un fichier .mp4 manuellement"
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-obsidian-850 px-2.5 py-1.5 text-xs font-medium text-slate-200 transition hover:border-hextech-gold/40 hover:text-hextech-goldSoft disabled:opacity-50"
          >
            <Upload className="h-3.5 w-3.5" />
            <span className="hidden md:inline">{uploading ? "Import..." : ".mp4"}</span>
          </button>

          <button
            type="button"
            disabled={!selectedGame}
            onClick={onOpenPromptPack}
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-obsidian-850 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-sky-400/40 hover:text-sky-200 disabled:opacity-40"
          >
            {settings.ai_engine === "ollama" ? (
              <Cpu className="h-3.5 w-3.5 text-sky-400" />
            ) : (
              <Sparkles className="h-3.5 w-3.5 text-hextech-gold" />
            )}
            Analyser / Pack IA
          </button>

          <button
            type="button"
            onClick={onOpenCalibration}
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-obsidian-850 px-2.5 py-1.5 text-xs font-medium text-slate-300 transition hover:border-white/25 hover:text-white"
            title="Calibrer les zones du HUD"
          >
            <Crosshair className="h-3.5 w-3.5" />
            <span className="hidden xl:inline">HUD</span>
          </button>

          <button
            type="button"
            onClick={onOpenSettings}
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 bg-obsidian-850 px-2.5 py-1.5 text-xs font-medium text-slate-300 transition hover:border-white/25 hover:text-white"
            title="Paramètres d'analyse"
          >
            <Settings2 className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Settings</span>
          </button>
        </div>
      </div>
    </header>
  );
};
