import type { DisciplineGrade, Severity } from "../types";

export function formatTimestamp(seconds: number): string {
  const safe = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

export function placementLabel(placement: number | null): string {
  if (placement === null || placement === undefined) return "Top ?";
  return `Top ${placement}`;
}

export function placementColor(placement: number | null): string {
  if (placement === null) return "text-slate-400 border-white/10 bg-white/5";
  if (placement === 1) return "text-hextech-gold border-hextech-gold/40 bg-hextech-gold/10";
  if (placement <= 4) return "text-emerald-300 border-emerald-400/30 bg-emerald-500/10";
  if (placement <= 6) return "text-amber-300 border-amber-400/30 bg-amber-500/10";
  return "text-rose-300 border-rose-500/40 bg-rose-500/15";
}

export function severityBadge(severity: Severity): string {
  switch (severity) {
    case "CRITICAL":
      return "bg-rose-500/15 text-rose-300 border border-rose-500/40";
    case "MAJOR":
      return "bg-amber-500/15 text-amber-300 border border-amber-500/35";
    case "MINOR":
      return "bg-slate-500/15 text-slate-300 border border-slate-500/30";
  }
}

export function gradeMeta(grade: DisciplineGrade): {
  label: string;
  classes: string;
  barColor: string;
} {
  switch (grade) {
    case "CHALLENGER":
      return {
        label: "DISCIPLINE CHALLENGER",
        classes: "text-hextech-gold border-hextech-gold/40 bg-hextech-gold/10",
        barColor: "bg-hextech-gold",
      };
    case "MASTER":
      return {
        label: "NIVEAU MASTER",
        classes: "text-emerald-300 border-emerald-400/30 bg-emerald-500/10",
        barColor: "bg-emerald-400",
      };
    case "DIAMOND":
      return {
        label: "DIAMANT STANDARD",
        classes: "text-sky-300 border-sky-400/30 bg-sky-500/10",
        barColor: "bg-sky-400",
      };
    case "HARDSTUCK":
      return {
        label: "PLAFOND HARDSTUCK",
        classes: "text-amber-300 border-amber-400/40 bg-amber-500/15",
        barColor: "bg-amber-400",
      };
    case "CRITICAL_DEBT":
      return {
        label: "DETTE CRITIQUE",
        classes: "text-rose-300 border-rose-500/50 bg-rose-500/15",
        barColor: "bg-rose-500",
      };
  }
}

export function scoreTextColor(score: number): string {
  if (score >= 7.8) return "text-emerald-300";
  if (score >= 6.2) return "text-hextech-gold";
  if (score >= 5.0) return "text-amber-300";
  return "text-rose-400";
}
