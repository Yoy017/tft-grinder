// Copyright (c) 2026 Yoy017. All Rights Reserved. See LICENSE.
import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle } from "lucide-react";
import { api } from "./api/client";
import { HudCalibrationModal } from "./components/HudCalibrationModal";
import { InspectorPanel } from "./components/InspectorPanel";
import { PromptExchangeModal } from "./components/PromptExchangeModal";
import { RecurrenceBanner } from "./components/RecurrenceBanner";
import { ReplayFolderModal } from "./components/ReplayFolderModal";
import { SettingsDrawer } from "./components/SettingsDrawer";
import { TopBar } from "./components/TopBar";
import { VideoStagePanel } from "./components/VideoStagePanel";
import type {
  AnalysisSettings,
  GameRecord,
  HudProfile,
  InspectorTab,
  RecurrenceSummary,
} from "./types";

const DEFAULT_SETTINGS: AnalysisSettings = {
  deep_analysis: false,
  strictness: "ruthless",
  current_elo: "Diamond",
  target_elo: "Challenger",
  recurrence_window_games: 5,
  recurrence_alert_threshold: 2,
  focus_turning_points: true,
  focus_augments: true,
  focus_positioning_scouting: true,
  focus_tempo_eco: true,
  ai_engine: "antigravity",
  ollama_url: "http://host.docker.internal:11434",
  ollama_model: "qwen2.5vl:7b",
  riot_id: "",
  riot_region: "europe",
  riot_api_key: "",
  replays_dir: "",
  game_language: "fr",
  hud_profile_id: "default_1080p",
};

const DEFAULT_HUD: HudProfile = {
  id: "default_1080p",
  name: "TFTAcademy Standard (16:9)",
  stage_bar: { x: 0.39, y: 0.005, w: 0.22, h: 0.055 },
  hp_panel: { x: 0.87, y: 0.14, w: 0.125, h: 0.62 },
  gold_box: { x: 0.45, y: 0.8, w: 0.1, h: 0.055 },
  augment_cards: { x: 0.18, y: 0.22, w: 0.64, h: 0.52 },
  board_arena: { x: 0.2, y: 0.2, w: 0.6, h: 0.55 },
  bench_zone: { x: 0.2, y: 0.72, w: 0.58, h: 0.12 },
};

export default function App(): React.ReactElement {
  const [games, setGames] = useState<GameRecord[]>([]);
  const [selectedGameId, setSelectedGameId] = useState<string | null>(null);
  const [recurrence, setRecurrence] = useState<RecurrenceSummary | null>(null);
  const [settings, setSettings] = useState<AnalysisSettings>(DEFAULT_SETTINGS);
  const [hudProfile, setHudProfile] = useState<HudProfile>(DEFAULT_HUD);

  const [activeTab, setActiveTab] = useState<InspectorTab>("verdict");
  const [seekTarget, setSeekTarget] = useState<{ ts: number; nonce: number } | null>(null);

  const [settingsOpen, setSettingsOpen] = useState(false);
  const [calibrationOpen, setCalibrationOpen] = useState(false);
  const [promptOpen, setPromptOpen] = useState(false);
  const [replaysOpen, setReplaysOpen] = useState(false);

  const [uploading, setUploading] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const notify = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => setToast((curr) => (curr === msg ? null : curr)), 3200);
  }, []);

  const loadAll = useCallback(async (keepGameId?: string | null) => {
    try {
      setBannerError(null);
      const [gList, rec, setg, profiles] = await Promise.all([
        api.listGames(),
        api.getRecurrences(),
        api.getSettings(),
        api.listHudProfiles(),
      ]);
      setGames(gList);
      setRecurrence(rec);
      setSettings(setg);
      const activeHud =
        profiles.find((p) => p.id === setg.hud_profile_id) ?? profiles[0] ?? DEFAULT_HUD;
      setHudProfile(activeHud);

      setSelectedGameId((prev) => {
        const candidate = keepGameId ?? prev;
        if (candidate && gList.some((g) => g.id === candidate)) return candidate;
        return gList[0]?.id ?? null;
      });
    } catch (e) {
      setBannerError(
        e instanceof Error
          ? `Backend API injoignable (${e.message}). Lance 'make dev' dans le Dev Container.`
          : "Backend API injoignable.",
      );
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const selectedGame = games.find((g) => g.id === selectedGameId) ?? null;

  const handleSeek = useCallback((ts: number) => {
    setSeekTarget({ ts, nonce: Date.now() });
  }, []);

  const handleUploadFile = async (file: File) => {
    setUploading(true);
    try {
      const created = await api.uploadGame(file);
      await loadAll(created.id);
      setActiveTab("verdict");
      notify(`Replay "${created.title}" importé et pré-extrait.`);
    } catch (e) {
      setBannerError(e instanceof Error ? e.message : "Erreur lors de l'import .mp4.");
    } finally {
      setUploading(false);
    }
  };

  const handleReExtract = async (gameId: string) => {
    setExtracting(true);
    try {
      await api.runExtraction(gameId);
      await loadAll(gameId);
      notify("Extraction vidéo mise à jour avec tes Settings actuels.");
    } catch (e) {
      setBannerError(e instanceof Error ? e.message : "Erreur lors de l'extraction.");
    } finally {
      setExtracting(false);
    }
  };

  const handleDeleteGame = async (gameId: string) => {
    await api.deleteGame(gameId);
    await loadAll(null);
    notify("Partie supprimée.");
  };

  const handleSaveSettings = async (updated: AnalysisSettings) => {
    const saved = await api.updateSettings(updated);
    setSettings(saved);
    const rec = await api.getRecurrences();
    setRecurrence(rec);
    notify(
      saved.deep_analysis
        ? "Settings enregistrés · Mode Analyse Avancée activé."
        : "Settings enregistrés.",
    );
  };

  const handleSaveHud = async (profile: HudProfile) => {
    const saved = await api.saveHudProfile(profile);
    setHudProfile(saved);
    notify("Profil HUD sauvegardé.");
  };

  return (
    <div className="war-room-grid flex min-h-screen flex-col bg-obsidian-950 text-slate-100">
      <TopBar
        games={games}
        selectedGame={selectedGame}
        settings={settings}
        uploading={uploading}
        onSelectGame={(id) => {
          setSelectedGameId(id);
          setSeekTarget({ ts: 0, nonce: Date.now() });
        }}
        onUploadFile={handleUploadFile}
        onDeleteGame={handleDeleteGame}
        onOpenReplayFolder={() => setReplaysOpen(true)}
        onOpenSettings={() => setSettingsOpen(true)}
        onOpenCalibration={() => setCalibrationOpen(true)}
        onOpenPromptPack={() => setPromptOpen(true)}
      />

      <RecurrenceBanner
        recurrence={recurrence}
        onJumpToRecurrences={() => setActiveTab("recurrences")}
      />

      {bannerError && (
        <div className="mx-auto mt-3 flex w-full max-w-[1680px] items-center gap-2 px-4">
          <div className="flex w-full items-center gap-2 rounded-lg border border-rose-500/40 bg-rose-500/15 px-3.5 py-2 text-xs text-rose-200">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{bannerError}</span>
          </div>
        </div>
      )}

      {/* Single-Page Split War Room Workspace */}
      <main className="mx-auto grid w-full max-w-[1680px] flex-1 grid-cols-1 gap-4 p-4 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <VideoStagePanel
            game={selectedGame}
            seekTarget={seekTarget}
            onSelectTimestamp={handleSeek}
            onUploadFile={handleUploadFile}
            onReExtract={handleReExtract}
            extracting={extracting}
          />
        </div>

        <div className="lg:col-span-5">
          <InspectorPanel
            game={selectedGame}
            recurrence={recurrence}
            activeTab={activeTab}
            onChangeTab={setActiveTab}
            onSeek={handleSeek}
          />
        </div>
      </main>

      {/* Slide-over Drawers & Modals (Single-Page UX) */}
      <SettingsDrawer
        open={settingsOpen}
        settings={settings}
        onClose={() => setSettingsOpen(false)}
        onSave={handleSaveSettings}
        onTaxonomyChanged={() => loadAll(selectedGameId)}
      />

      <HudCalibrationModal
        open={calibrationOpen}
        profile={hudProfile}
        game={selectedGame}
        onClose={() => setCalibrationOpen(false)}
        onSave={handleSaveHud}
      />

      <PromptExchangeModal
        open={promptOpen}
        game={selectedGame}
        settings={settings}
        onClose={() => setPromptOpen(false)}
        onGameUpdated={async (g) => {
          await loadAll(g.id);
          setActiveTab("verdict");
        }}
      />

      <ReplayFolderModal
        open={replaysOpen}
        onClose={() => setReplaysOpen(false)}
        onOpenSettings={() => setSettingsOpen(true)}
        onReplayRegistered={async (g) => {
          await loadAll(g.id);
          setActiveTab("verdict");
          notify(`Replay TFTAcademy "${g.title}" chargé et pré-extrait.`);
        }}
      />

      {/* Toast Notification */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 rounded-xl border border-hextech-gold/35 bg-obsidian-900/95 px-4 py-2.5 text-xs font-medium text-hextech-goldSoft shadow-2xl backdrop-blur">
          {toast}
        </div>
      )}
    </div>
  );
}
