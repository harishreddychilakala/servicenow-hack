export interface DepartmentServiceItem {
  id: string;
  department_id: string;
  name: string;
  description: string;
  eligibility_info: string | null;
  estimated_waiting_time: string | null;
  is_active: boolean;
}

export interface Department {
  id: string;
  code: string;
  name: string;
  description: string;
  is_active: boolean;
  eligibility_info: string;
  estimated_waiting_time: string;
  contact_email: string | null;
  services: DepartmentServiceItem[];
  created_at: string;
  updated_at: string;
}
