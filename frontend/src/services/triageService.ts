import { apiClient } from "./api";
import type {
  RecommendationItem,
  TriageAnalyzeRequest,
  TriageAssessment,
} from "../types/triage";

export const triageService = {
  async analyzeConcern(payload: TriageAnalyzeRequest): Promise<TriageAssessment> {
    const { data } = await apiClient.post<TriageAssessment>("/triage/analyze", payload);
    return data;
  },

  async getAssessment(assessmentId: string): Promise<TriageAssessment> {
    const { data } = await apiClient.get<TriageAssessment>(`/triage/${assessmentId}`);
    return data;
  },

  async getRecommendations(assessmentId: string): Promise<RecommendationItem[]> {
    const { data } = await apiClient.get<RecommendationItem[]>(
      `/triage/${assessmentId}/recommendations`
    );
    return data;
  },
};
