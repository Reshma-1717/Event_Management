export type RoleName =
  | "super_admin"
  | "college_admin"
  | "faculty_coordinator"
  | "dept_coordinator"
  | "student_organizer"
  | "student";

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: RoleName;
  role_label: string;
  department_id: number | null;
  department_code: string | null;
  department_name: string | null;
  branch_id: number | null;
  branch_name: string | null;
  academic_year: string;
  section: string;
  student_id: string;
  phone: string;
  is_active: boolean;
  created_at: string | null;
}

export interface Branch {
  id: number;
  department_id: number;
  code: string;
  name: string;
  is_active: boolean;
}

export interface Department {
  id: number;
  code: string;
  name: string;
  hod_name: string;
  chapter_name: string;
  flagship_fest: string;
  is_active: boolean;
  branches: Branch[];
}
