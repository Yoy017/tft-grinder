import React, { useEffect, useState } from "react";
import { Check, Crosshair, RotateCcw, X } from "lucide-react";
import type { GameRecord, HudProfile, RoiRect } from "../types";

interface HudCalibrationModalProps {
  open: boolean;
  profile: HudProfile;
  game: GameRecord | null;
  onClose: () => void;
  onSave: (profile: HudProfile) => Promise<void>;
}

type RoiKey =
  | "stage_bar"
  | "hp_panel"
  | "gold_box"
  | "augment_cards"
  | "board_arena"
  | "bench_zone";

const ROI_META: { key: RoiKey; label: string; color: string }[] = [
  { key: "stage_bar", label: "Stage HUD (2-1 / 4-2)", color: "#38BDF8" },
  { key: "hp_panel", label: "Liste HP Lobby", color: "#F43F5E" },
  { key: "gold_box", label: "Or / Intérêts", color: "#D6B26E" },
  { key: "augment_cards", label: "Écran Augments", color: "#A78BFA" },
  { key: "board_arena", label: "Arène (Scouting)", color: "#34D399" },
  { key: "bench_zone", label: "Bench / Items", color: "#FB923C" },
];

const DEFAULT_PROFILE: HudProfile = {
  id: "default_1080p",
  name: "TFTAcademy Standard (16:9)",
  stage_bar: { x: 0.39, y: 0.005, w: 0.22, h: 0.055 },
  hp_panel: { x: 0.87, y: 0.14, w: 0.125, h: 0.62 },
  gold_box: { x: 0.45, y: 0.8, w: 0.1, h: 0.055 },
  augment_cards: { x: 0.18, y: 0.22, w: 0.64, h: 0.52 },
  board_arena: { x: 0.2, y: 0.2, w: 0.6, h: 0.55 },
  bench_zone: { x: 0.2, y: 0.72, w: 0.58, h: 0.12 },
};

export const HudCalibrationModal: React.FC<HudCalibrationModalProps> = ({
  open,
  profile,
  game,
  onClose,
  onSave,
}) => {
  const [draft, setDraft] = useState<HudProfile>(profile);
  const [selectedRoi, setSelectedRoi] = useState<RoiKey>("stage_bar");
  const [frameTs, setFrameTs] = useState(210);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setDraft(profile);
  }, [profile, open]);

  if (!open) return null;

  const hasVideo = Boolean(game && game.video_path && !game.is_demo);
  const activeRect = draft[selectedRoi];

  const updateRect = (field: keyof RoiRect, value: number) => {
    const clamped = Math.min(1, Math.max(field === "w" || field === "h" ? 0.02 : 0, value));
    setDraft({
      ...draft,
      [selectedRoi]: { ...activeRect, [field]: Number(clamped.toFixed(3)) },
    });
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await onSave(draft);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[92vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-white/10 bg-obsidian-900 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-white/[0.08] px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Crosshair className="h-4 w-4 text-hextech-gold" />
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                Calibration Visuelle du HUD TFT (Coordonnées Normalisées)
              </h2>
              <p className="text-[11px] text-slate-400">
                Compatible 1080p / 1440p / 4K · Ajuste les cadres si tu utilises un overlay TFTAcademy ou MetaTFT.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-white/5 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="grid gap-4 overflow-y-auto p-5 md:grid-cols-12">
          {/* Preview 16:9 Canvas with ROI overlays */}
          <div className="md:col-span-8">
            <div className="relative aspect-video w-full overflow-hidden rounded-xl border border-white/10 bg-obsidian-950">
              {hasVideo && game ? (
                <img
                  src={`/api/games/${game.id}/calibration-frame?ts=${frameTs}`}
                  alt="Frame de calibration HUD"
                  className="h-full w-full object-contain"
                />
              ) : (
                <div className="flex h-full w-full flex-col items-center justify-center bg-gradient-to-br from-obsidian-900 to-obsidian-950 text-center">
                  <span className="font-mono text-xs text-slate-400">
                    Canevas de référence TFT 16:9
                  </span>
                  <span className="mt-1 text-[11px] text-slate-500">
                    (Importe un vrai .mp4 pour afficher une vraie capture de ta game ici)
                  </span>
                </div>
              )}

              {/* Drawn ROI boxes */}
              {ROI_META.map((item) => {
                const r = draft[item.key];
                const isSelected = selectedRoi === item.key;
                return (
                  <button
                    key={item.key}
                    type="button"
                    onClick={() => setSelectedRoi(item.key)}
                    style={{
                      left: `${r.x * 100}%`,
                      top: `${r.y * 100}%`,
                      width: `${r.w * 100}%`,
                      height: `${r.h * 100}%`,
                      borderColor: item.color,
                      backgroundColor: isSelected ? `${item.color}28` : `${item.color}10`,
                    }}
                    className={`absolute rounded border-2 text-left transition ${
                      isSelected ? "z-20 ring-2 ring-white/50" : "z-10 opacity-75 hover:opacity-100"
                    }`}
                  >
                    <span
                      style={{ backgroundColor: item.color }}
                      className="inline-block rounded-br px-1.5 py-0.5 font-mono text-[9px] font-bold text-obsidian-950"
                    >
                      {item.label}
                    </span>
                  </button>
                );
              })}
            </div>

            {hasVideo && (
              <div className="mt-2.5 flex items-center justify-between gap-3 text-xs text-slate-400">
                <span>Timestamp de l&apos;image de calibration (secondes) :</span>
                <input
                  type="range"
                  min={30}
                  max={Math.max(120, Math.floor(game?.duration_sec ?? 1800))}
                  value={frameTs}
                  onChange={(e) => setFrameTs(Number(e.target.value))}
                  className="flex-1 accent-hextech-gold"
                />
                <span className="font-mono text-hextech-goldSoft tabular-nums">{frameTs}s</span>
              </div>
            )}
          </div>

          {/* ROI Sliders */}
          <div className="flex flex-col gap-3 md:col-span-4">
            <div className="space-y-1">
              {ROI_META.map((item) => (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setSelectedRoi(item.key)}
                  className={`flex w-full items-center justify-between rounded-lg border px-2.5 py-1.5 text-xs transition ${
                    selectedRoi === item.key
                      ? "border-white/25 bg-obsidian-800 text-white"
                      : "border-white/[0.06] bg-obsidian-950 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <span className="flex items-center gap-2">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: item.color }}
                    />
                    {item.label}
                  </span>
                </button>
              ))}
            </div>

            <div className="space-y-2.5 rounded-xl border border-white/[0.08] bg-obsidian-950 p-3 text-xs">
              {(["x", "y", "w", "h"] as const).map((field) => (
                <div key={field}>
                  <div className="mb-1 flex justify-between font-mono text-[11px]">
                    <span className="uppercase text-slate-400">{field}</span>
                    <span className="text-hextech-goldSoft tabular-nums">
                      {(activeRect[field] * 100).toFixed(1)}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min={field === "w" || field === "h" ? 0.02 : 0}
                    max={1}
                    step={0.005}
                    value={activeRect[field]}
                    onChange={(e) => updateRect(field, Number(e.target.value))}
                    className="w-full accent-hextech-gold"
                  />
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between border-t border-white/[0.08] bg-obsidian-950 px-5 py-3">
          <button
            type="button"
            onClick={() => setDraft(DEFAULT_PROFILE)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-300 hover:bg-white/5"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Réinitialiser 16:9
          </button>

          <div className="flex gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-white/10 px-3.5 py-1.5 text-xs text-slate-300 hover:bg-white/5"
            >
              Fermer
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={handleSave}
              className="inline-flex items-center gap-1.5 rounded-lg border border-hextech-gold/45 bg-hextech-gold/20 px-4 py-1.5 text-xs font-semibold text-hextech-goldSoft hover:bg-hextech-gold/30"
            >
              <Check className="h-3.5 w-3.5" />
              {saving ? "Sauvegarde..." : "Enregistrer le HUD"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
