import { apiClient } from "./api";
import type {
  AdminReportSummary,
  AdminStaffCreate,
  AdminStaffCreateResponse,
  User,
} from "../types/auth";
import type { Department } from "../types/department";

export interface RoutingRule {
  id: string;
  name: string;
  concern_category: string;
  min_urgency: string;
  target_department_id: string;
  secondary_department_codes: string[];
  priority: number;
  force_human_review: boolean;
  escalate_to_urgency: string | null;
  keywords: string[];
  is_active: boolean;
}

export const adminService = {
  async listUsers(): Promise<User[]> {
    const { data } = await apiClient.get<User[]>("/admin/users");
    return data;
  },

  async createDepartmentStaff(
    payload: AdminStaffCreate
  ): Promise<AdminStaffCreateResponse> {
    const { data } = await apiClient.post<AdminStaffCreateResponse>(
      "/admin/staff",
      payload
    );
    return data;
  },

  async updateUserActivation(userId: string, isActive: boolean): Promise<User> {
    const { data } = await apiClient.patch<User>(
      `/admin/users/${userId}/activation`,
      { is_active: isActive }
    );
    return data;
  },

  async listDepartments(): Promise<Department[]> {
    const { data } = await apiClient.get<Department[]>("/admin/departments");
    return data;
  },

  async listRoutingRules(): Promise<RoutingRule[]> {
    const { data } = await apiClient.get<RoutingRule[]>("/admin/routing-rules");
    return data;
  },

  async getReportSummary(): Promise<AdminReportSummary> {
    const { data } = await apiClient.get<AdminReportSummary>("/admin/reports/summary");
    return data;
  },
};
