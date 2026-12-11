import { AlertCircle } from "lucide-react";

export function ErrorMessage({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div className="alert-error" role="alert">
      <AlertCircle size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
      <span>{message}</span>
    </div>
  );
}
