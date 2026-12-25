import React, { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Film,
  FolderOpen,
  PlayCircle,
  RefreshCw,
  Settings2,
  X,
} from "lucide-react";
import { api } from "../api/client";
import type { GameRecord, ReplaysFolderResponse } from "../types";

interface ReplayFolderModalProps {
  open: boolean;
  onClose: () => void;
  onOpenSettings: () => void;
  onReplayRegistered: (game: GameRecord) => Promise<void>;
}

export const ReplayFolderModal: React.FC<ReplayFolderModalProps> = ({
  open,
  onClose,
  onOpenSettings,
  onReplayRegistered,
}) => {
  const [data, setData] = useState<ReplaysFolderResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [importingPath, setImportingPath] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const scan = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.listReplaysFolder();
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Impossible de scanner le dossier.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) {
      void scan();
    }
  }, [open, scan]);

  if (!open) return null;

  const handleLoad = async (relativePath: string) => {
    setImportingPath(relativePath);
    setError(null);
    try {
      const created = await api.registerLocalReplay(relativePath);
      await onReplayRegistered(created);
      onClose();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur lors du chargement du replay.");
    } finally {
      setImportingPath(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[85vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border border-white/10 bg-obsidian-900 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-white/[0.08] px-5 py-3.5">
          <div className="flex items-center gap-2">
            <FolderOpen className="h-4 w-4 text-hextech-gold" />
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                Dossier Replays TFTAcademy (Scan récursif)
              </h2>
              <p className="font-mono text-[11px] text-slate-400">
                {data?.directory ?? "Chargement..."}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={scan}
              disabled={loading}
              className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-obsidian-850 px-2.5 py-1 text-[11px] text-slate-300 hover:border-white/25 hover:text-white"
            >
              <RefreshCw className={`h-3 w-3 ${loading ? "animate-spin" : ""}`} />
              Actualiser
            </button>
            <button
              type="button"
              onClick={() => {
                onClose();
                onOpenSettings();
              }}
              className="inline-flex items-center gap-1 rounded-lg border border-white/10 bg-obsidian-850 px-2.5 py-1 text-[11px] text-slate-300 hover:border-hextech-gold/40 hover:text-hextech-goldSoft"
            >
              <Settings2 className="h-3 w-3" />
              Changer dossier
            </button>
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1 text-slate-400 hover:bg-white/5 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-3 overflow-y-auto p-5 text-xs">
          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/15 px-3 py-2 text-rose-200">
              {error}
            </div>
          )}

          {data && !data.exists ? (
            <div className="rounded-xl border border-amber-500/35 bg-amber-950/20 p-4 text-amber-200">
              <p className="font-semibold">Dossier introuvable dans le conteneur :</p>
              <p className="mt-1 font-mono text-[11px]">{data.directory}</p>
              <p className="mt-2 text-[11px] text-amber-200/80">
                Définis <code className="font-mono">TFT_REPLAYS_DIR</code> dans ton{" "}
                <code className="font-mono">.env</code> (ou dans Settings). Avec le Dev Container,
                ajoute aussi un mount Docker vers ton dossier TFTAcademy dans{" "}
                <code className="font-mono">.devcontainer/devcontainer.json</code>.
              </p>
            </div>
          ) : data && data.replays.length === 0 ? (
            <div className="rounded-xl border border-dashed border-white/10 p-8 text-center text-slate-400">
              <Film className="mx-auto mb-2 h-6 w-6 text-slate-500" />
              <p className="font-medium text-slate-300">
                Aucun fichier `.mp4` détecté dans ce dossier ni ses sous-dossiers.
              </p>
              <p className="mt-1 text-[11px]">
                Dès que TFTAcademy enregistre une game dans un sous-dossier, clique sur{" "}
                <strong className="text-slate-200">Actualiser</strong>.
              </p>
            </div>
          ) : (
            <div className="space-y-2">
              {data?.replays.map((item) => {
                const isLoading = importingPath === item.relative_path;
                return (
                  <div
                    key={item.relative_path}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-white/[0.08] bg-obsidian-950/85 px-3.5 py-2.5 transition hover:border-white/20"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <Film className="h-3.5 w-3.5 shrink-0 text-hextech-gold" />
                        <span className="truncate font-medium text-slate-100">
                          {item.folder ? `${item.folder} / ` : ""}
                          {item.filename}
                        </span>
                      </div>
                      <div className="mt-0.5 flex items-center gap-3 font-mono text-[10px] text-slate-400 tabular-nums">
                        <span>{item.size_mb} Mo</span>
                        <span>{new Date(item.modified_at).toLocaleString("fr-FR")}</span>
                      </div>
                    </div>

                    {item.already_imported ? (
                      <span className="inline-flex items-center gap-1 rounded-md border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-1 text-[11px] font-medium text-emerald-300">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Déjà importée
                      </span>
                    ) : (
                      <button
                        type="button"
                        disabled={Boolean(importingPath)}
                        onClick={() => handleLoad(item.relative_path)}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-hextech-gold/45 bg-hextech-gold/15 px-3 py-1.5 text-[11px] font-semibold text-hextech-goldSoft transition hover:bg-hextech-gold/25 disabled:opacity-45"
                      >
                        <PlayCircle className="h-3.5 w-3.5" />
                        {isLoading ? "Extraction..." : "Charger sans copier"}
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
