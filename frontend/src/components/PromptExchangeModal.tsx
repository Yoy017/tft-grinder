import React, { useEffect, useState } from "react";
import {
  Check,
  Copy,
  Cpu,
  Download,
  ExternalLink,
  Sparkles,
  UploadCloud,
  X,
} from "lucide-react";
import { api } from "../api/client";
import type { AnalysisSettings, GameRecord, PromptPack, ReviewPayload } from "../types";

interface PromptExchangeModalProps {
  open: boolean;
  game: GameRecord | null;
  settings: AnalysisSettings;
  onClose: () => void;
  onGameUpdated: (game: GameRecord) => Promise<void>;
}

export const PromptExchangeModal: React.FC<PromptExchangeModalProps> = ({
  open,
  game,
  settings,
  onClose,
  onGameUpdated,
}) => {
  const [pack, setPack] = useState<PromptPack | null>(null);
  const [copiedPrompt, setCopiedPrompt] = useState(false);
  const [copiedCmd, setCopiedCmd] = useState(false);
  const [jsonInput, setJsonInput] = useState("");
  const [placementInput, setPlacementInput] = useState("");
  const [compInput, setCompInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!open || !game) return;
    setError(null);
    setSuccessMsg(null);
    setPlacementInput(game.placement ? String(game.placement) : "");
    setCompInput(game.comp_name || "");
    api
      .getPromptPack(game.id)
      .then(setPack)
      .catch((e: Error) => setError(e.message));
  }, [open, game]);

  if (!open || !game) return null;

  const copyText = async (txt: string, which: "prompt" | "cmd") => {
    await navigator.clipboard.writeText(txt);
    if (which === "prompt") {
      setCopiedPrompt(true);
      setTimeout(() => setCopiedPrompt(false), 1800);
    } else {
      setCopiedCmd(true);
      setTimeout(() => setCopiedCmd(false), 1800);
    }
  };

  const handleImportJson = async () => {
    setError(null);
    setSuccessMsg(null);
    try {
      const cleaned = jsonInput
        .trim()
        .replace(/^```(?:json)?/i, "")
        .replace(/```$/, "")
        .trim();
      const parsed = JSON.parse(cleaned) as ReviewPayload;
      setBusy(true);
      const updated = await api.importReview(
        game.id,
        parsed,
        placementInput ? Number(placementInput) : null,
        compInput.trim() || undefined,
      );
      await onGameUpdated(updated);
      setSuccessMsg("Analyse validée et enregistrée dans SQLite !");
      setJsonInput("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "JSON invalide.");
    } finally {
      setBusy(false);
    }
  };

  const handleRunOllama = async () => {
    setError(null);
    setSuccessMsg(null);
    setBusy(true);
    try {
      const updated = await api.analyzeWithOllama(game.id);
      await onGameUpdated(updated);
      setSuccessMsg(`Analyse Ollama (${settings.ollama_model}) terminée !`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur Ollama.");
    } finally {
      setBusy(false);
    }
  };

  const handleEnrichRiot = async () => {
    setError(null);
    setSuccessMsg(null);
    setBusy(true);
    try {
      const updated = await api.enrichRiot(game.id);
      await onGameUpdated(updated);
      setSuccessMsg("Données du dernier match Riot Match-V1 importées !");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur API Riot.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-white/10 bg-obsidian-900 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-white/[0.08] px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-hextech-gold" />
            <div>
              <h2 className="text-sm font-semibold text-slate-100">
                Centre d&apos;Analyse IA · Zéro Lock-in
              </h2>
              <p className="text-[11px] text-slate-400">
                Antigravity (Pro/Free), GitHub Copilot, Gemini web gratuit, Claude ou Ollama Local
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
        <div className="space-y-4 overflow-y-auto p-5 text-xs">
          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/15 px-3 py-2 text-rose-200">
              {error}
            </div>
          )}
          {successMsg && (
            <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-3 py-2 text-emerald-200">
              {successMsg}
            </div>
          )}

          {/* Option 1: Direct Agent / Ollama / Riot Actions */}
          <div className="grid gap-3 md:grid-cols-2">
            <div className="rounded-xl border border-hextech-gold/25 bg-hextech-gold/[0.05] p-3.5">
              <div className="font-semibold text-hextech-goldSoft">
                1. Agent VS Code (Antigravity / Copilot)
              </div>
              <p className="mt-1 text-[11px] text-slate-300">
                Copie cette commande dans le chat Antigravity (ou Copilot Agent) dans VS Code :
              </p>
              <div className="mt-2 flex items-center justify-between gap-2 rounded-lg border border-white/10 bg-obsidian-950 px-2.5 py-1.5 font-mono text-[11px] text-slate-200">
                <span className="truncate">{pack?.agent_command ?? "..."}</span>
                <button
                  type="button"
                  onClick={() => pack && copyText(pack.agent_command, "cmd")}
                  className="shrink-0 text-hextech-gold hover:text-white"
                >
                  {copiedCmd ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                </button>
              </div>
            </div>

            <div className="flex flex-col justify-between rounded-xl border border-white/[0.08] bg-obsidian-950/80 p-3.5">
              <div>
                <div className="flex items-center gap-1.5 font-semibold text-slate-200">
                  <Cpu className="h-3.5 w-3.5 text-sky-400" />
                  2. Exécution directe (Ollama Local / Riot)
                </div>
                <p className="mt-1 text-[11px] text-slate-400">
                  Lance l&apos;analyse hors-ligne sur ton GPU local ou enrichis avec Riot Match-V1.
                </p>
              </div>
              <div className="mt-2.5 flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleRunOllama}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-sky-400/40 bg-sky-500/15 px-3 py-1.5 text-[11px] font-semibold text-sky-200 hover:bg-sky-500/25 disabled:opacity-50"
                >
                  <Cpu className="h-3.5 w-3.5" />
                  Analyser via Ollama
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleEnrichRiot}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/5 px-3 py-1.5 text-[11px] font-medium text-slate-200 hover:border-hextech-gold/40 disabled:opacity-50"
                >
                  <ExternalLink className="h-3.5 w-3.5" />
                  Enrichir Riot API
                </button>
              </div>
            </div>
          </div>

          {/* Option 2: Universal Free AI Export (Contact Sheets + Prompt) */}
          <div className="rounded-xl border border-white/[0.08] bg-obsidian-950/80 p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="font-semibold text-slate-200">
                  3. Pack Universel (Gemini web gratuit, ChatGPT, Claude…)
                </div>
                <p className="text-[11px] text-slate-400">
                  Mode actuel :{" "}
                  <span className="font-mono text-hextech-goldSoft">
                    {pack?.mode === "deep" ? "DEEP AUDIT" : "STANDARD"}
                  </span>{" "}
                  · Télécharge les planches contact compactes + copie le prompt.
                </p>
              </div>
              <button
                type="button"
                disabled={!pack}
                onClick={() => pack && copyText(pack.prompt, "prompt")}
                className="inline-flex items-center gap-1.5 rounded-lg border border-hextech-gold/40 bg-hextech-gold/15 px-3 py-1.5 text-[11px] font-semibold text-hextech-goldSoft hover:bg-hextech-gold/25"
              >
                {copiedPrompt ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                {copiedPrompt ? "Prompt copié !" : "Copier le Prompt"}
              </button>
            </div>

            {pack && pack.contact_sheets.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-2">
                {pack.contact_sheets
                  .filter((sheetUrl) => sheetUrl.startsWith("/media/games/"))
                  .map((sheetUrl) => (
                    <a
                      key={sheetUrl}
                      href={sheetUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-md border border-white/10 bg-obsidian-900 px-2.5 py-1 font-mono text-[11px] text-sky-300 hover:border-sky-400/40"
                    >
                      <Download className="h-3 w-3" />
                      {sheetUrl.split("/").pop()}
                    </a>
                  ))}
              </div>
            )}
          </div>

          {/* Option 3: Paste & Import JSON Review */}
          <div className="space-y-2.5 rounded-xl border border-white/[0.08] bg-obsidian-950/80 p-3.5">
            <div className="flex items-center gap-1.5 font-semibold text-slate-200">
              <UploadCloud className="h-4 w-4 text-emerald-400" />
              Importer le JSON retourné par l&apos;IA
            </div>

            <div className="grid grid-cols-2 gap-2">
              <input
                type="number"
                min={1}
                max={8}
                placeholder="Placement final (1-8, optionnel)"
                value={placementInput}
                onChange={(e) => setPlacementInput(e.target.value)}
                className="rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 font-mono text-[11px] text-slate-100 outline-none focus:border-hextech-gold/50"
              />
              <input
                type="text"
                placeholder="Nom de la compo (optionnel)"
                value={compInput}
                onChange={(e) => setCompInput(e.target.value)}
                className="rounded-lg border border-white/10 bg-obsidian-900 px-2.5 py-1.5 text-[11px] text-slate-100 outline-none focus:border-hextech-gold/50"
              />
            </div>

            <textarea
              rows={6}
              value={jsonInput}
              onChange={(e) => setJsonInput(e.target.value)}
              placeholder='Colle ici le JSON généré par Gemini / Copilot / Claude (ex: { "overall_score": 5.4, ... })'
              className="w-full rounded-lg border border-white/10 bg-obsidian-900 p-2.5 font-mono text-[11px] text-slate-200 outline-none focus:border-hextech-gold/50"
            />

            <div className="flex justify-end">
              <button
                type="button"
                disabled={busy || !jsonInput.trim()}
                onClick={handleImportJson}
                className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-4 py-1.5 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/25 disabled:opacity-40"
              >
                <Check className="h-3.5 w-3.5" />
                Valider & Enregistrer la Review
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
