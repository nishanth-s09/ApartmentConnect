export type UserRole = "management" | "resident" | "security";
export type UserStatus = "pending" | "active" | "rejected" | "deactivated" | "archived";

export interface ActiveFlatLink {
  residency_id: string;
  flat_id: string;
  flat_number: string;
  block_code: string;
  block_name: string;
  floor_number: number;
  residency_type: "owner" | "tenant" | "family_member";
  is_billing_contact: boolean;
  move_in_date: string;
}

export interface UserDTO {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  role: UserRole;
  status: UserStatus;
  rejection_reason?: string | null;
  registration_note?: string | null;
  approved_at?: string | null;
  last_login_at?: string | null;
  is_demo: boolean;
  created_at?: string | null;
  active_flats?: ActiveFlatLink[];
}

export interface PublicBlockDTO {
  id: string;
  code: string;
  name: string;
  floor_count: number;
  flats_per_floor: number;
  total_flats: number;
  position: [number, number, number];
  rotation_y: number;
  color_tint: string;
}

export interface PublicCampusDTO {
  apartment_name: string;
  is_demo: boolean;
  total_blocks: number;
  total_flats: number;
  parking_capacity: number;
  facilities: string[];
  blocks: PublicBlockDTO[];
}

export interface SummaryCardDTO {
  id: string;
  label: string;
  value: string;
  hint: string;
}

export interface ActivityItemDTO {
  id: string;
  title: string;
  description: string;
  created_at: string;
}

export interface OverviewDTO {
  role: UserRole;
  is_demo: boolean;
  summary_cards: SummaryCardDTO[];
  recent_activity: ActivityItemDTO[];
}

export interface BlockDTO {
  id: string;
  code: string;
  name: string;
  floor_count: number;
  flats_per_floor: number;
  total_flats?: number;
  occupied_flats?: number;
  vacant_flats?: number;
  occupancy_percent?: number;
  scene_metadata?: Record<string, unknown>;
  is_demo?: boolean;
}

export interface ResidencyDTO {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  phone: string | null;
  user_status: UserStatus;
  residency_type: "owner" | "tenant" | "family_member";
  is_billing_contact: boolean;
  move_in_date: string;
  move_out_date: string | null;
  is_active: boolean;
}

export interface FlatDTO {
  id: string;
  block_id: string;
  block_code: string;
  block_name: string;
  floor_number: number;
  flat_number: string;
  occupancy_status?: "vacant" | "owner_occupied" | "tenant_occupied";
  billing_contact_user_id?: string | null;
  is_demo?: boolean;
  residencies?: ResidencyDTO[];
}

export interface SocietySettingsDTO {
  id: string;
  apartment_name: string;
  default_maintenance_paise: number;
  due_day_of_month: number;
  late_fee_paise: number;
  late_fee_grace_days: number;
  escalation_low_hours: number;
  escalation_medium_hours: number;
  escalation_high_hours: number;
  escalation_urgent_hours: number;
  parking_capacity: number;
  facility_summary: { items: string[] };
  is_demo: boolean;
  updated_at?: string | null;
}

export interface NotificationDTO {
  id: string;
  type: string;
  title: string;
  body: string;
  link_url: string | null;
  is_read: boolean;
  created_at: string;
}

export interface AuditLogDTO {
  id: string;
  actor_id: string | null;
  actor_name: string;
  actor_email: string | null;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  before_state: Record<string, unknown> | null;
  after_state: Record<string, unknown> | null;
  reason: string | null;
  ip_address: string | null;
  created_at: string;
}

export interface LoginHistoryDTO {
  id: string;
  user_id: string | null;
  user_name: string | null;
  user_role: string | null;
  email_attempted: string;
  success: boolean;
  failure_reason: string | null;
  ip_address: string | null;
  user_agent: string | null;
  is_suspicious: boolean;
  suspicious_reason: string | null;
  created_at: string;
}

export interface ContactInquiryDTO {
  id: string;
  name: string;
  email: string;
  subject: string;
  message: string;
  status: "new" | "read" | "resolved";
  created_at: string;
}

export interface NoticeDTO {
  id: string;
  title: string;
  body: string;
  category: string;
  priority: "low" | "normal" | "high" | "urgent";
  is_pinned: boolean;
  is_active: boolean;
  is_expired: boolean;
  is_read: boolean;
  expires_at: string | null;
  author_name: string;
  read_count?: number;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

export interface StaffOptionDTO {
  id: string;
  full_name: string;
  staff_type: string;
  employment_type: string;
}

export interface ComplaintPhotoDTO {
  id: string;
  original_name: string;
  mime_type: string;
  url: string;
}

export interface ComplaintHistoryDTO {
  id: string;
  actor_name: string;
  actor_role: string;
  event_type: string;
  from_value: string | null;
  to_value: string | null;
  note: string | null;
  created_at: string;
}

export interface ComplaintDTO {
  id: string;
  flat_id: string;
  flat_number: string;
  created_by: string;
  created_by_name: string;
  assigned_staff_id: string | null;
  assigned_staff_name: string | null;
  assigned_staff_type: string | null;
  title: string;
  description: string;
  category: string;
  priority: "low" | "medium" | "high" | "urgent";
  status: "open" | "in_progress" | "resolved" | "closed" | "reopened";
  is_escalated: boolean;
  escalated_at: string | null;
  sla_due_at: string | null;
  resolved_at: string | null;
  photos: ComplaintPhotoDTO[];
  history?: ComplaintHistoryDTO[];
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}
