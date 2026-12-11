import type { CaseStatus } from "../types/supportCase";
import type { UrgencyLevel } from "../types/triage";

export function StatusBadge({ status }: { status: CaseStatus }) {
  const clsMap: Record<CaseStatus, string> = {
    NEW: "badge-blue",
    TRIAGED: "badge-blue",
    AWAITING_REVIEW: "badge-amber",
    ASSIGNED: "badge-blue",
    IN_PROGRESS: "badge-amber",
    WAITING_FOR_STUDENT: "badge-amber",
    RESOLVED: "badge-green",
    CLOSED: "badge-gray",
  };
  return <span className={`badge ${clsMap[status] || "badge-gray"}`}>{status}</span>;
}

export function UrgencyBadge({ urgency }: { urgency: UrgencyLevel }) {
  const clsMap: Record<UrgencyLevel, string> = {
    LOW: "badge-green",
    MEDIUM: "badge-amber",
    HIGH: "badge-red",
  };
  return <span className={`badge ${clsMap[urgency] || "badge-gray"}`}>{urgency}</span>;
}
