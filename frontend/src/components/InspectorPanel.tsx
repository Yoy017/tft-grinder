import React from "react";
import { AlertOctagon, Flame, Shield, Sparkles } from "lucide-react";
import type { GameRecord, InspectorTab, RecurrenceSummary } from "../types";
import { AugmentsTab } from "./AugmentsTab";
import { PositioningScoutingTab } from "./PositioningScoutingTab";
import { RecurrencesTab } from "./RecurrencesTab";
import { TurningPointsTab } from "./TurningPointsTab";

interface InspectorPanelProps {
  game: GameRecord | null;
  recurrence: RecurrenceSummary | null;
  activeTab: InspectorTab;
  onChangeTab: (tab: InspectorTab) => void;
  onSeek: (ts: number) => void;
}

export const InspectorPanel: React.FC<InspectorPanelProps> = ({
  game,
  recurrence,
  activeTab,
  onChangeTab,
  onSeek,
}) => {
  const alertCount = recurrence?.active_alerts.length ?? 0;

  const tabs: {
    id: InspectorTab;
    label: string;
    icon: React.ReactNode;
    badge?: number;
    danger?: boolean;
  }[] = [
    {
      id: "verdict",
      label: "Verdict",
      icon: <AlertOctagon className="h-3.5 w-3.5" />,
    },
    {
      id: "augments",
      label: "Augments",
      icon: <Sparkles className="h-3.5 w-3.5" />,
    },
    {
      id: "positioning",
      label: "Pos. & Scout",
      icon: <Shield className="h-3.5 w-3.5" />,
    },
    {
      id: "recurrences",
      label: "Récidives",
      icon: <Flame className="h-3.5 w-3.5" />,
      badge: alertCount,
      danger: alertCount > 0,
    },
  ];

  return (
    <aside className="flex flex-col overflow-hidden rounded-xl border border-white/[0.08] bg-obsidian-900 shadow-panel lg:max-h-[calc(100vh-132px)]">
      {/* Segmented Single-Page Inspector Tabs */}
      <div className="grid grid-cols-4 gap-1 border-b border-white/[0.07] bg-obsidian-950/90 p-1.5">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onChangeTab(tab.id)}
              className={`flex items-center justify-center gap-1.5 rounded-lg px-2 py-2 text-xs font-medium transition ${
                isActive
                  ? tab.danger
                    ? "border border-rose-500/40 bg-rose-500/15 text-rose-200"
                    : "border border-hextech-gold/35 bg-obsidian-800 text-hextech-goldSoft"
                  : "border border-transparent text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
              }`}
            >
              {tab.icon}
              <span className="truncate">{tab.label}</span>
              {tab.badge !== undefined && tab.badge > 0 && (
                <span className="rounded-full bg-rose-500 px-1.5 py-0.5 font-mono text-[10px] font-bold text-white tabular-nums">
                  {tab.badge}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Scrollable Inspector Body */}
      <div className="flex-1 overflow-y-auto p-4">
        {!game && activeTab !== "recurrences" ? (
          <div className="rounded-xl border border-dashed border-white/10 p-8 text-center text-xs text-slate-400">
            Sélectionne ou importe une partie pour afficher le coaching.
          </div>
        ) : (
          <>
            {activeTab === "verdict" && game && (
              <TurningPointsTab game={game} recurrence={recurrence} onSeek={onSeek} />
            )}
            {activeTab === "augments" && game && (
              <AugmentsTab game={game} onSeek={onSeek} />
            )}
            {activeTab === "positioning" && game && (
              <PositioningScoutingTab game={game} onSeek={onSeek} />
            )}
            {activeTab === "recurrences" && <RecurrencesTab recurrence={recurrence} />}
          </>
        )}
      </div>
    </aside>
  );
};
