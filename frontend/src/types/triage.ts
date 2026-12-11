export type ConcernCategory =
  | "MENTAL_HEALTH"
  | "ACADEMIC_SUPPORT"
  | "FINANCIAL_AID"
  | "STUDENT_WELFARE"
  | "ACCESSIBILITY"
  | "OTHER";

export type UrgencyLevel = "LOW" | "MEDIUM" | "HIGH";

export interface RecommendationItem {
  department_id: string;
  department_code: string;
  department_name: string;
  service_name: string;
  recommendation_reason: string;
  eligibility_info: string;
  estimated_waiting_time: string;
  next_steps: string[];
  is_primary: boolean;
}

export interface TriageAssessment {
  id: string;
  session_id: string;
  student_id: string;
  concern_text: string;
  llm_provider: string;
  is_fallback: boolean;
  student_reply: string;
  concern_category: ConcernCategory;
  urgency: UrgencyLevel;
  suggested_department_id: string | null;
  suggested_department_code: string;
  recommendation_reason: string;
  case_summary: string;
  requires_human_review: boolean;
  recommended_next_steps: string[];
  recommendations: RecommendationItem[];
  created_at: string;
}

export interface TriageAnalyzeRequest {
  session_id: string;
  concern_text?: string;
}
