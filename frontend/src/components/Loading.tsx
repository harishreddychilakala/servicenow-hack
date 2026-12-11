import { Loader2 } from "lucide-react";

export function Loading({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="loading-box" role="status" aria-live="polite">
      <Loader2 size={18} />
      <span>{label}</span>
    </div>
  );
}
