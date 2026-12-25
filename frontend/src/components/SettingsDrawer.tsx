import React, { useEffect, useState } from "react";
import {
  Check,
  Cpu,
  Database,
  Flame,
  FolderOpen,
  GitMerge,
  RefreshCw,
  Sliders,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "../api/client";
import type {
  AnalysisSettings,
  ErrorDefinition,
  OllamaStatus,
  ReplaysFolderResponse,
  SetMetaSummary,
} from "../types";

interface SettingsDrawerProps {
  open: boolean;
  settings: AnalysisSettings;
  onClose: () => void;
  onSave: (updated: AnalysisSettings) => Promise<void>;
  onTaxonomyChanged?: () => Promise<void>;
}

export const SettingsDrawer: React.FC<SettingsDrawerProps> = ({
  open,
  settings,
  onClose,
  onSave,
  onTaxonomyChanged,
}) => {
  const [draft, setDraft] = useState<AnalysisSettings>(settings);
  const [saving, setSaving] = useState(false);
  const [ollamaStatus, setOllamaStatus] = useState<OllamaStatus | null>(null);
  const [setMeta, setSetMeta] = useState<SetMetaSummary | null>(null);
  const [syncingSet, setSyncingSet] = useState(false);
  const [taxonomy, setTaxonomy] = useState<ErrorDefinition[]>([]);
  const [mergeSource, setMergeSource] = useState("");
  const [mergeTarget, setMergeTarget] = useState("");
  const [mergeFeedback, setMergeFeedback] = useState<string | null>(null);
  const [folderStatus, setFolderStatus] = useState<ReplaysFolderResponse | null>(null);

  useEffect(() => {
    setDraft(settings);
    if (open) {
      setMergeFeedback(null);
      api.getSetMeta().then(setSetMeta).catch(() => {});
      api.getTaxonomy().then(setTaxonomy).catch(() => {});
      api.listReplaysFolder().then(setFolderStatus).catch(() => {});
    }
  }, [settings, open]);

  const customLabels = taxonomy.filter((t) => t.is_custom);

  const handleMergeLabels = async () => {
    if (!mergeSource || !mergeTarget || mergeSource === mergeTarget) return;
    setMergeFeedback(null);
    try {
      const res = await api.mergeTaxonomyLabels(mergeSource, mergeTarget);
      const refreshed = await api.getTaxonomy();
      setTaxonomy(refreshed);
      setMergeSource("");
      setMergeTarget("");
      setMergeFeedback(
        `Fusionné dans ${mergeTarget} (${res.mistakes_migrated} occurrence(s) migrée(s)).`,
      );
      if (onTaxonomyChanged) await onTaxonomyChanged();
    } catch (e) {
      setMergeFeedback(e instanceof Error ? e.message : "Erreur lors de la fusion.");
    }
  };

  if (!open) return null;

  const handleSave = async () => {
    setSaving(true);
    try {
      await onSave(draft);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const handleTestOllama = async () => {
    await onSave(draft);
    const st = await api.checkOllamaStatus();
    setOllamaStatus(st);
  };

  const handleRefreshSet = async () => {
    setSyncingSet(true);
    try {
      const updated = await api.refreshSetMeta();
      setSetMeta(updated);
    } catch {
      // ignore offline
    } finally {
      setSyncingSet(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/65 backdrop-blur-sm">
      <div className="flex h-full w-full max-w-md flex-col border-l border-white/10 bg-obsidian-900 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-white/[0.08] px-5 py-4">
          <div className="flex items-center gap-2">
            <Sliders className="h-4 w-4 text-hextech-gold" />
            <h2 className="text-sm font-semibold text-slate-100">
              Paramètres d&apos;Analyse & Coaching
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-white/5 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 space-y-5 overflow-y-auto p-5 text-xs">
          {/* Primary Toggle: Deep Analysis Checkbox */}
          <label
            className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3.5 transition ${
              draft.deep_analysis
                ? "border-rose-500/45 bg-rose-950/25 shadow-crimson-glow"
                : "border-white/10 bg-obsidian-950 hover:border-white/20"
            }`}
          >
            <input
              type="checkbox"
              checked={draft.deep_analysis}
              onChange={(e) => setDraft({ ...draft, deep_analysis: e.target.checked })}
              className="mt-0.5 h-4 w-4 rounded border-white/20 bg-obsidian-800 accent-rose-500"
            />
            <div>
              <div className="flex items-center gap-2 font-semibold text-slate-100">
                <span>Analyse avancée (Deep Challenger Audit)</span>
                <span className="rounded bg-rose-500/20 px-1.5 py-0.5 font-mono text-[10px] text-rose-300">
                  {draft.deep_analysis ? "ACTIF" : "OFF"}
                </span>
              </div>
              <p className="mt-1 leading-relaxed text-slate-400">
                Décoché : audit standard rapide (~12 frames, très économe en quota). Coché :
                extraction dense (~30+ frames), audit de tous les combats Stage 3–6, rerolls
                d&apos;augments et micro-positionnement.
              </p>
            </div>
          </label>

          {/* Strictness & Elo */}
          <div className="space-y-3 rounded-xl border border-white/[0.08] bg-obsidian-950/70 p-3.5">
            <div className="flex items-center gap-1.5 font-semibold text-slate-200">
              <Flame className="h-3.5 w-3.5 text-rose-400" />
              Exigence & Niveau de Coaching
            </div>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setDraft({ ...draft, strictness: "ruthless" })}
                className={`rounded-lg border px-3 py-2 text-left transition ${
                  draft.strictness === "ruthless"
                    ? "border-rose-500/50 bg-rose-500/15 text-rose-200"
                    : "border-white/10 bg-obsidian-900 text-slate-400"
                }`}
              >
                <div className="font-semibold">Impitoyable</div>
                <div className="text-[10px] opacity-80">Zéro pitié · Cap Challenger</div>
              </button>
              <button
                type="button"
                onClick={() => setDraft({ ...draft, strictness: "strict" })}
                className={`rounded-lg border px-3 py-2 text-left transition ${
                  draft.strictness === "strict"
                    ? "border-hextech-gold/50 bg-hextech-gold/15 text-hextech-goldSoft"
                    : "border-white/10 bg-obsidian-900 text-slate-400"
                }`}
              >
                <div className="font-semibold">Strict</div>
                <div className="text-[10px] opacity-80">Direct · Diamant → Master</div>
              </button>
            </div>

            <div className="grid grid-cols-2 gap-2.5 pt-1">
              <div>
                <label className="mb-1 block text-[11px] text-slate-400">
                  Fenêtre récidives (games)
                </label>
                <input
                  type="number"
                  min={3}
                  max={20}
                  value={draft.recurrence_window_games}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      recurrence_window_games: Math.max(3, Number(e.target.value) || 5),
                    })
                  }
                  className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 font-mono text-slate-100 outline-none focus:border-hextech-gold/50"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-slate-400">
                  Seuil alerte rouge (×)
                </label>
                <input
                  type="number"
                  min={1}
                  max={10}
                  value={draft.recurrence_alert_threshold}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      recurrence_alert_threshold: Math.max(1, Number(e.target.value) || 2),
                    })
                  }
                  className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 font-mono text-slate-100 outline-none focus:border-hextech-gold/50"
                />
              </div>
            </div>
          </div>

          {/* Active Analysis Pillars */}
          <div className="space-y-2 rounded-xl border border-white/[0.08] bg-obsidian-950/70 p-3.5">
            <div className="font-semibold text-slate-200">Axes d&apos;analyse activés</div>
            {(
              [
                ["focus_turning_points", "Moments tournants & erreurs coûteuses en LP"],
                ["focus_augments", "Audit des Augments (2-1, 3-2, 4-2 & rerolls)"],
                ["focus_positioning_scouting", "Positionnement combat & fréquence de scouting"],
                ["focus_tempo_eco", "Tempo de lobby, HP economy & slams"],
              ] as const
            ).map(([key, label]) => (
              <label key={key} className="flex cursor-pointer items-center gap-2.5 text-slate-300">
                <input
                  type="checkbox"
                  checked={draft[key]}
                  onChange={(e) => setDraft({ ...draft, [key]: e.target.checked })}
                  className="h-3.5 w-3.5 rounded accent-hextech-gold"
                />
                <span>{label}</span>
              </label>
            ))}
          </div>

          {/* AI Engine & Local Ollama Config */}
          <div className="space-y-3 rounded-xl border border-white/[0.08] bg-obsidian-950/70 p-3.5">
            <div className="flex items-center gap-1.5 font-semibold text-slate-200">
              <Cpu className="h-3.5 w-3.5 text-sky-400" />
              Moteur d&apos;Analyse IA (sans lock-in)
            </div>

            <select
              value={draft.ai_engine}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  ai_engine: e.target.value as AnalysisSettings["ai_engine"],
                })
              }
              className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-3 py-2 text-slate-100 outline-none focus:border-hextech-gold/50"
            >
              <option value="antigravity">
                Antigravity / Copilot / Gemini Free (Skill & Pack IA)
              </option>
              <option value="ollama">Ollama Local (GPU local · 100 % hors-ligne)</option>
              <option value="local_only">Extraction locale uniquement (0 IA)</option>
            </select>

            {draft.ai_engine === "ollama" && (
              <div className="space-y-2 rounded-lg border border-sky-500/20 bg-sky-950/15 p-3">
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block text-[10px] text-slate-400">URL Ollama</label>
                    <input
                      type="text"
                      value={draft.ollama_url}
                      onChange={(e) => setDraft({ ...draft, ollama_url: e.target.value })}
                      className="w-full rounded border border-white/10 bg-obsidian-900 px-2 py-1 font-mono text-[11px] text-slate-200"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-[10px] text-slate-400">Modèle VLM</label>
                    <input
                      type="text"
                      value={draft.ollama_model}
                      onChange={(e) => setDraft({ ...draft, ollama_model: e.target.value })}
                      placeholder="qwen2.5vl:7b"
                      className="w-full rounded border border-white/10 bg-obsidian-900 px-2 py-1 font-mono text-[11px] text-slate-200"
                    />
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleTestOllama}
                  className="inline-flex items-center gap-1.5 rounded border border-sky-400/35 bg-sky-500/15 px-2.5 py-1 text-[11px] font-medium text-sky-200 hover:bg-sky-500/25"
                >
                  Tester la connexion Ollama
                </button>
                {ollamaStatus && (
                  <p
                    className={`text-[11px] ${
                      ollamaStatus.reachable ? "text-emerald-300" : "text-rose-300"
                    }`}
                  >
                    {ollamaStatus.reachable
                      ? `Connecté (${ollamaStatus.models.length} modèle(s) détecté(s))`
                      : `Hors ligne : ${ollamaStatus.error ?? "injoignable"}`}
                  </p>
                )}
              </div>
            )}
          </div>

          {/* TFTAcademy Replays Directory */}
          <div className="space-y-2.5 rounded-xl border border-white/[0.08] bg-obsidian-950/70 p-3.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 font-semibold text-slate-200">
                <FolderOpen className="h-3.5 w-3.5 text-hextech-gold" />
                Dossier Replays TFTAcademy
              </div>
              {draft.env_sources?.replays_dir && (
                <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[9px] text-emerald-300">
                  via .env
                </span>
              )}
            </div>
            <input
              type="text"
              placeholder="Ex: /replays-tftacademy ou C:/Users/.../TFTAcademy"
              value={draft.replays_dir}
              onChange={(e) => setDraft({ ...draft, replays_dir: e.target.value })}
              className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 font-mono text-[11px] text-slate-100 outline-none focus:border-hextech-gold/50"
            />
            <p className="text-[11px] leading-relaxed text-slate-400">
              Scanne récursivement tous les sous-dossiers TFTAcademy (<code className="font-mono">.mp4</code>) sans dupliquer les vidéos. Configurable via <code className="font-mono">TFT_REPLAYS_DIR</code> dans <code className="font-mono">.env</code>.
            </p>
            {folderStatus && (
              <p
                className={`font-mono text-[10px] ${
                  folderStatus.exists ? "text-emerald-300" : "text-amber-300"
                }`}
              >
                {folderStatus.exists
                  ? `✓ ${folderStatus.count} replay(s) trouvé(s) dans ${folderStatus.directory}`
                  : `⚠ Dossier introuvable : ${folderStatus.directory}`}
              </p>
            )}
          </div>

          {/* Optional Riot API & Set Data */}
          <div className="space-y-3 rounded-xl border border-white/[0.08] bg-obsidian-950/70 p-3.5">
            <div className="flex items-center gap-1.5 font-semibold text-slate-200">
              <Database className="h-3.5 w-3.5 text-hextech-gold" />
              Données du Set & API Riot (Optionnel)
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <div className="mb-1 flex items-center justify-between">
                  <label className="text-[10px] text-slate-400">Riot ID</label>
                  {draft.env_sources?.riot_id && (
                    <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[9px] text-emerald-300">
                      via .env
                    </span>
                  )}
                </div>
                <input
                  type="text"
                  placeholder="Yoyo#5525"
                  value={draft.riot_id}
                  onChange={(e) => setDraft({ ...draft, riot_id: e.target.value })}
                  className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 text-slate-100 outline-none focus:border-hextech-gold/50"
                />
              </div>
              <div>
                <label className="mb-1 block text-[10px] text-slate-400">Région</label>
                <select
                  value={draft.riot_region}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      riot_region: e.target.value as AnalysisSettings["riot_region"],
                    })
                  }
                  className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 text-slate-100"
                >
                  <option value="europe">Europe (EUW / EUNE)</option>
                  <option value="americas">Americas (NA / BR)</option>
                  <option value="asia">Asia (KR / JP)</option>
                  <option value="sea">SEA / OCE</option>
                </select>
              </div>
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-[10px] text-slate-400">
                  Clé API Riot (préfère `.env` → `RIOT_API_KEY`)
                </label>
                {draft.env_sources?.riot_api_key && (
                  <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[9px] text-emerald-300">
                    via .env
                  </span>
                )}
              </div>
              <input
                type="password"
                placeholder={
                  draft.env_sources?.riot_api_key
                    ? "Configurée via .env (masquée)"
                    : "RGAPI-..."
                }
                value={draft.riot_api_key}
                onChange={(e) => setDraft({ ...draft, riot_api_key: e.target.value })}
                className="w-full rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 font-mono text-[11px] text-slate-100 outline-none focus:border-hextech-gold/50"
              />
            </div>

            <div className="flex items-center justify-between border-t border-white/[0.06] pt-2.5">
              <div>
                <div className="text-[11px] font-medium text-slate-200">
                  {setMeta?.set_name ?? "TFT Latest (CDragon en_us)"}
                </div>
                <div className="text-[10px] text-slate-400">
                  {setMeta?.champions_count
                    ? `Patch ${setMeta.patch ?? "latest"} · ${setMeta.champions_count} champions (EN) · ${setMeta.augments_count} augments`
                    : "Sync auto depuis CommunityDragon latest (en_us)"}
                </div>
              </div>
              <button
                type="button"
                disabled={syncingSet}
                onClick={handleRefreshSet}
                className="inline-flex items-center gap-1 rounded-md border border-white/10 bg-obsidian-900 px-2.5 py-1.5 text-[11px] text-slate-200 hover:border-hextech-gold/40 disabled:opacity-50"
              >
                <RefreshCw className={`h-3 w-3 ${syncingSet ? "animate-spin" : ""}`} />
                Sync Set
              </button>
            </div>

            <div className="flex items-center justify-between border-t border-white/[0.06] pt-2">
              <span className="text-[11px] text-slate-400">
                Langue du coaching (noms TFT EN)
              </span>
              <div className="flex gap-1">
                {(["fr", "en"] as const).map((lang) => (
                  <button
                    key={lang}
                    type="button"
                    onClick={() => setDraft({ ...draft, game_language: lang })}
                    className={`rounded px-2.5 py-1 font-mono text-[11px] uppercase ${
                      draft.game_language === lang
                        ? "bg-hextech-gold/20 text-hextech-goldSoft border border-hextech-gold/40"
                        : "bg-obsidian-900 text-slate-400 border border-white/10"
                    }`}
                  >
                    {lang}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Adaptive Error Taxonomy Management */}
          <div className="space-y-2.5 rounded-xl border border-white/[0.08] bg-obsidian-950/70 p-3.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5 font-semibold text-slate-200">
                <Sparkles className="h-3.5 w-3.5 text-violet-400" />
                Taxonomie adaptative (Labels)
              </div>
              <span className="font-mono text-[10px] text-slate-400">
                {taxonomy.length} actifs ({customLabels.length} découverts)
              </span>
            </div>
            <p className="text-[11px] leading-relaxed text-slate-400">
              Le coach peut créer de nouveaux labels précis pendant tes games s&apos;aucun tag
              existant ne capture exactement l&apos;erreur. Si deux labels se recoupent, fusionne-les ici.
            </p>

            {customLabels.length > 0 && (
              <div className="space-y-2 rounded-lg border border-violet-500/20 bg-violet-950/15 p-2.5">
                <div className="flex items-center gap-1.5 text-[11px] font-medium text-violet-200">
                  <GitMerge className="h-3.5 w-3.5" />
                  Fusionner un label découvert dans un tag canonique
                </div>
                <div className="grid grid-cols-2 gap-1.5">
                  <select
                    value={mergeSource}
                    onChange={(e) => setMergeSource(e.target.value)}
                    className="rounded border border-white/10 bg-obsidian-900 px-2 py-1 font-mono text-[10px] text-slate-200"
                  >
                    <option value="">Source (à fusionner)...</option>
                    {customLabels.map((c) => (
                      <option key={c.tag} value={c.tag}>
                        {c.tag}
                      </option>
                    ))}
                  </select>
                  <select
                    value={mergeTarget}
                    onChange={(e) => setMergeTarget(e.target.value)}
                    className="rounded border border-white/10 bg-obsidian-900 px-2 py-1 font-mono text-[10px] text-slate-200"
                  >
                    <option value="">Cible canonique...</option>
                    {taxonomy
                      .filter((t) => t.tag !== mergeSource)
                      .map((t) => (
                        <option key={t.tag} value={t.tag}>
                          {t.tag}
                        </option>
                      ))}
                  </select>
                </div>
                <button
                  type="button"
                  disabled={!mergeSource || !mergeTarget}
                  onClick={handleMergeLabels}
                  className="rounded border border-violet-400/40 bg-violet-500/15 px-2.5 py-1 text-[11px] font-medium text-violet-200 hover:bg-violet-500/25 disabled:opacity-40"
                >
                  Fusionner et migrer l&apos;historique
                </button>
                {mergeFeedback && (
                  <p className="text-[11px] text-emerald-300">{mergeFeedback}</p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-2 border-t border-white/[0.08] bg-obsidian-950 px-5 py-3.5">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-white/10 px-3.5 py-1.5 text-xs text-slate-300 hover:bg-white/5"
          >
            Annuler
          </button>
          <button
            type="button"
            disabled={saving}
            onClick={handleSave}
            className="inline-flex items-center gap-1.5 rounded-lg border border-hextech-gold/45 bg-hextech-gold/20 px-4 py-1.5 text-xs font-semibold text-hextech-goldSoft transition hover:bg-hextech-gold/30 disabled:opacity-50"
          >
            <Check className="h-3.5 w-3.5" />
            {saving ? "Sauvegarde..." : "Enregistrer"}
          </button>
        </div>
      </div>
    </div>
  );
};
