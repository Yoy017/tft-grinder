import type {
  AnalysisSettings,
  ErrorDefinition,
  GameRecord,
  HudProfile,
  OllamaStatus,
  PromptPack,
  RecurrenceSummary,
  ReplaysFolderResponse,
  ReviewPayload,
  SetMetaSummary,
} from "../types";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let message = `Erreur HTTP ${res.status}`;
    try {
      const err = await res.json();
      if (err?.detail) {
        message = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
      }
    } catch {
      // keep default message
    }
    throw new Error(message);
  }
  return (await res.json()) as T;
}

export const api = {
  listGames: () => request<GameRecord[]>("/api/games"),

  listReplaysFolder: () => request<ReplaysFolderResponse>("/api/games/replays-folder"),

  uploadGame: async (file: File, title?: string): Promise<GameRecord> => {
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    form.append("auto_extract", "true");
    return request<GameRecord>("/api/games/upload", { method: "POST", body: form });
  },

  registerLocalReplay: (relativePath: string, title?: string) =>
    request<GameRecord>("/api/games/register-local", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ relative_path: relativePath, title }),
    }),

  deleteGame: (gameId: string) =>
    request<{ deleted: boolean }>(`/api/games/${gameId}`, { method: "DELETE" }),

  runExtraction: (gameId: string) =>
    request<GameRecord>(`/api/games/${gameId}/extract`, { method: "POST" }),

  enrichRiot: (gameId: string) =>
    request<GameRecord>(`/api/games/${gameId}/enrich-riot`, { method: "POST" }),

  getPromptPack: (gameId: string) => request<PromptPack>(`/api/games/${gameId}/prompt-pack`),

  importReview: (
    gameId: string,
    review: ReviewPayload,
    placement?: number | null,
    compName?: string,
  ) =>
    request<GameRecord>(`/api/games/${gameId}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        review,
        placement: placement ?? null,
        comp_name: compName || null,
      }),
    }),

  analyzeWithOllama: (gameId: string) =>
    request<GameRecord>(`/api/games/${gameId}/analyze-ollama`, { method: "POST" }),

  getRecurrences: () => request<RecurrenceSummary>("/api/analytics/recurrences"),

  getSettings: () => request<AnalysisSettings>("/api/settings"),

  updateSettings: (settings: AnalysisSettings) =>
    request<AnalysisSettings>("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    }),

  listHudProfiles: () => request<HudProfile[]>("/api/settings/hud-profiles"),

  saveHudProfile: (profile: HudProfile) =>
    request<HudProfile>("/api/settings/hud-profiles", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(profile),
    }),

  checkOllamaStatus: () => request<OllamaStatus>("/api/settings/ollama-status"),

  getSetMeta: () => request<SetMetaSummary>("/api/meta/set"),

  refreshSetMeta: () => request<SetMetaSummary>("/api/meta/set/refresh", { method: "POST" }),

  getTaxonomy: () => request<ErrorDefinition[]>("/api/meta/taxonomy"),

  mergeTaxonomyLabels: (sourceTag: string, targetTag: string) =>
    request<{ merged: boolean; mistakes_migrated: number }>("/api/meta/taxonomy/merge", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source_tag: sourceTag, target_tag: targetTag }),
    }),

  deleteCustomLabel: (tag: string) =>
    request<{ deleted: boolean }>(`/api/meta/taxonomy/${encodeURIComponent(tag)}`, {
      method: "DELETE",
    }),
};
