export type UserRole = "ADMIN" | "STUDENT" | "DEPARTMENT_STAFF";

export interface UserDepartmentSummary {
  department_id: string;
  department_code: string;
  department_name: string;
  title: string | null;
  is_lead: boolean;
}

export interface User {
  id: string;
  university_id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  auth_provider: string;
  last_login_at: string | null;
  departments: UserDepartmentSummary[];
}

export interface LoginRequest {
  identifier: string;
  password: string;
  expected_role?: UserRole;
}

export interface StudentRegisterRequest {
  full_name: string;
  email: string;
  student_id: string;
  password: string;
  confirm_password: string;
}

export interface AdminStaffCreate {
  full_name: string;
  login_id: string;
  email: string;
  department_code: string;
  password?: string;
  title?: string;
  is_lead?: boolean;
}

export interface AdminStaffCreateResponse {
  user: User;
  generated_temporary_password: string | null;
}

export interface AdminReportSummary {
  total_cases: number;
  cases_by_status: Record<string, number>;
  cases_by_urgency: Record<string, number>;
  cases_by_primary_department: Record<string, number>;
  overdue_cases: number;
  multi_department_cases: number;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_at: string;
  auth_mode: string;
  user: User;
}
