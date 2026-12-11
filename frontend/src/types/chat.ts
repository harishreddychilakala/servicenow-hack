import type { TriageAssessment } from "./triage";

export type MessageSenderType = "STUDENT" | "ASSISTANT";

export interface ChatMessage {
  id: string;
  session_id: string;
  sender_type: MessageSenderType;
  content: string;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

export interface ChatSession {
  id: string;
  student_id: string;
  title: string | null;
  status: string;
  latest_concern_summary: string | null;
  created_at: string;
  updated_at: string;
}

export interface ChatSessionDetail extends ChatSession {
  messages: ChatMessage[];
  linked_case_references: string[];
  latest_triage: TriageAssessment | null;
}

export interface ChatMessageExchangeResponse {
  student_message: ChatMessage;
  assistant_message: ChatMessage | null;
  llm_provider: string | null;
  is_fallback: boolean;
}
