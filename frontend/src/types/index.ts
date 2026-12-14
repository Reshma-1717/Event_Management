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

export type EventScope =
  | "college_wide"
  | "department_specific"
  | "branch_specific"
  | "multi_department"
  | "inter_college";

export type ParticipationMode = "solo" | "team" | "both";

export type EventStatus =
  | "draft"
  | "pending_approval"
  | "changes_requested"
  | "approved"
  | "rejected"
  | "published"
  | "registration_open"
  | "completed"
  | "cancelled";

export interface EventCategory {
  id: number;
  slug: string;
  name: string;
  description: string;
  is_active: boolean;
}

export interface ApprovalRecord {
  id: number;
  event_id: number;
  reviewer_id: number;
  reviewer_name: string | null;
  reviewer_role: string | null;
  action: string;
  remarks: string;
  created_at: string | null;
}

export interface CampusEvent {
  id: number;
  title: string;
  slug: string;
  summary: string;
  description: string;
  category_id: number;
  category_name: string | null;
  category_slug: string | null;
  department_id: number | null;
  department_code: string | null;
  department_name: string | null;
  branch_id: number | null;
  branch_name: string | null;
  scope: EventScope;
  allowed_department_codes: string[];
  sac_council: string;
  participation_mode: ParticipationMode;
  min_team_size: number;
  max_team_size: number;
  max_participants: number;
  venue: string;
  start_at: string;
  end_at: string;
  registration_deadline: string;
  status: EventStatus;
  created_by_id: number;
  created_by_name: string | null;
  approved_by_id: number | null;
  approved_by_name: string | null;
  approval_remarks: string;
  created_at: string | null;
  updated_at: string | null;
  approvals?: ApprovalRecord[];
}
