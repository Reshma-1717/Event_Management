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

export interface EventCategory {
  id: number;
  name: string;
  slug: string;
}

export interface GalleryItem {
  id: number;
  event_id: number;
  event_title: string;
  department_code: string;
  title: string;
  image_url: string;
  caption: string;
  created_at: string | null;
}

export interface EventItem {
  id: number;
  title: string;
  slug: string;
  description: string;
  banner_url: string;
  category_id: number;
  category_name: string;
  organizing_department_id: number | null;
  department_code: string;
  department_name: string;
  participating_branches: string;
  scope: string;
  organizing_club: string;
  event_date: string;
  start_time: string;
  end_time: string;
  venue: string;
  reg_start_date: string;
  reg_end_date: string;
  capacity: number;
  seats_booked: number;
  seats_remaining: number;
  participation_type: "individual" | "team";
  team_min_size: number;
  team_max_size: number;
  fee: number;
  contact_info: string;
  rules: string;
  eligibility: string;
  status: string;
  is_featured: boolean;
  highlights: string;
  winners_summary: string;
  created_by_id: number;
  organizers: { id: number; user_id: number; full_name: string; email: string; designation: string }[];
  faculty_coordinators: { id: number; user_id: number; full_name: string; email: string }[];
  gallery?: GalleryItem[];
  approvals?: { id: number; reviewer_name: string; decision: string; remarks: string; decided_at: string }[];
}

export interface Registration {
  id: number;
  registration_code: string;
  event_id: number;
  event_title: string;
  event_date: string;
  event_venue: string;
  event_status: string;
  department_code: string;
  user_id: number;
  user_name: string;
  user_email: string;
  student_id: string;
  user_department: string;
  team_id: number | null;
  team_name: string | null;
  qr_payload: string;
  qr_image_base64: string;
  participant_count: number;
  status: "confirmed" | "cancelled";
  notes: string;
  attended: boolean;
  attended_at: string | null;
  registered_at: string;
}

export interface Team {
  id: number;
  event_id: number;
  event_title: string;
  name: string;
  leader_id: number;
  leader_name: string;
  team_code: string;
  members: {
    id: number;
    member_name: string;
    member_email: string;
    student_id: string;
    role_in_team: string;
  }[];
}

export interface NotificationItem {
  id: number;
  title: string;
  message: string;
  category: string;
  link: string;
  is_read: boolean;
  created_at: string;
}
