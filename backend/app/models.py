from datetime import datetime, timezone

from .extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False, index=True)
    label = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(255), default="")

    users = db.relationship("User", back_populates="role")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "label": self.label,
            "description": self.description,
        }


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), unique=True, nullable=False)
    hod_name = db.Column(db.String(120), default="")
    chapter_name = db.Column(db.String(160), default="")
    flagship_fest = db.Column(db.String(120), default="")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    branches = db.relationship("Branch", back_populates="department", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "hod_name": self.hod_name,
            "chapter_name": self.chapter_name,
            "flagship_fest": self.flagship_fest,
            "is_active": self.is_active,
            "branches": [b.to_dict() for b in self.branches],
        }


class Branch(db.Model):
    __tablename__ = "branches"

    id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="CASCADE"), nullable=False, index=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    name = db.Column(db.String(160), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    department = db.relationship("Department", back_populates="branches")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "department_id": self.department_id,
            "code": self.code,
            "name": self.name,
            "is_active": self.is_active,
        }


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    academic_year = db.Column(db.String(20), default="")
    section = db.Column(db.String(20), default="")
    student_id = db.Column(db.String(40), default="")
    phone = db.Column(db.String(30), default="")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    reset_token_hash = db.Column(db.String(255), nullable=True)
    reset_token_expires = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    role = db.relationship("Role", back_populates="users")
    department = db.relationship("Department")
    branch = db.relationship("Branch")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role.name if self.role else "student",
            "role_label": self.role.label if self.role else "Student / Participant",
            "department_id": self.department_id,
            "department_code": self.department.code if self.department else None,
            "department_name": self.department.name if self.department else None,
            "branch_id": self.branch_id,
            "branch_name": self.branch.name if self.branch else None,
            "academic_year": self.academic_year,
            "section": self.section,
            "student_id": self.student_id,
            "phone": self.phone,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EventCategory(db.Model):
    __tablename__ = "event_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "slug": self.slug}


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False, index=True)
    slug = db.Column(db.String(200), unique=True, nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    banner_url = db.Column(db.String(300), default="/assets/campus-aerial.jpg")
    category_id = db.Column(db.Integer, db.ForeignKey("event_categories.id", ondelete="RESTRICT"), nullable=False, index=True)
    organizing_department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    participating_branches = db.Column(db.Text, default="All Branches")
    scope = db.Column(db.String(40), nullable=False, default="college_wide", index=True)
    organizing_club = db.Column(db.String(160), default="Student Activity Council (SAC)")
    event_date = db.Column(db.String(20), nullable=False, index=True)
    start_time = db.Column(db.String(15), nullable=False)
    end_time = db.Column(db.String(15), nullable=False)
    venue = db.Column(db.String(180), nullable=False)
    reg_start_date = db.Column(db.String(20), default="")
    reg_end_date = db.Column(db.String(20), default="")
    capacity = db.Column(db.Integer, nullable=False, default=100)
    participation_type = db.Column(db.String(20), nullable=False, default="individual")
    team_min_size = db.Column(db.Integer, default=1)
    team_max_size = db.Column(db.Integer, default=1)
    fee = db.Column(db.Float, nullable=False, default=0.0)
    contact_info = db.Column(db.String(255), default="")
    rules = db.Column(db.Text, default="")
    eligibility = db.Column(db.Text, default="Open to VVITU students")
    status = db.Column(db.String(30), nullable=False, default="draft", index=True)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)
    highlights = db.Column(db.Text, default="")
    winners_summary = db.Column(db.Text, default="")
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    category = db.relationship("EventCategory")
    organizing_department = db.relationship("Department")
    created_by = db.relationship("User")
    organizers = db.relationship("EventOrganizer", back_populates="event", cascade="all, delete-orphan")
    faculty_coordinators = db.relationship("FacultyCoordinator", back_populates="event", cascade="all, delete-orphan")
    registrations = db.relationship("EventRegistration", back_populates="event", cascade="all, delete-orphan")
    galleries = db.relationship("EventGallery", back_populates="event", cascade="all, delete-orphan")
    approvals = db.relationship("Approval", back_populates="event", cascade="all, delete-orphan")

    def to_dict(self, include_details: bool = False) -> dict:
        confirmed_regs = [r for r in self.registrations if r.status == "confirmed"]
        booked_count = sum(getattr(r, "participant_count", 1) or 1 for r in confirmed_regs)
        data = {
            "id": self.id,
            "title": self.title,
            "slug": self.slug,
            "description": self.description,
            "banner_url": self.banner_url,
            "category_id": self.category_id,
            "category_name": self.category.name if self.category else "",
            "organizing_department_id": self.organizing_department_id,
            "department_code": self.organizing_department.code if self.organizing_department else "ALL",
            "department_name": self.organizing_department.name if self.organizing_department else "College-Wide",
            "participating_branches": self.participating_branches,
            "scope": self.scope,
            "organizing_club": self.organizing_club,
            "event_date": self.event_date,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "venue": self.venue,
            "reg_start_date": self.reg_start_date,
            "reg_end_date": self.reg_end_date,
            "capacity": self.capacity,
            "seats_booked": booked_count,
            "seats_remaining": max(0, self.capacity - booked_count),
            "participation_type": self.participation_type,
            "team_min_size": self.team_min_size,
            "team_max_size": self.team_max_size,
            "fee": self.fee,
            "contact_info": self.contact_info,
            "rules": self.rules,
            "eligibility": self.eligibility,
            "status": self.status,
            "is_featured": self.is_featured,
            "highlights": self.highlights,
            "winners_summary": self.winners_summary,
            "created_by_id": self.created_by_id,
            "organizers": [o.to_dict() for o in self.organizers],
            "faculty_coordinators": [f.to_dict() for f in self.faculty_coordinators],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_details:
            data["gallery"] = [g.to_dict() for g in self.galleries]
            data["approvals"] = [a.to_dict() for a in self.approvals]
        return data


class EventOrganizer(db.Model):
    __tablename__ = "event_organizers"
    __table_args__ = (db.UniqueConstraint("event_id", "user_id", name="uq_event_organizer"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    designation = db.Column(db.String(100), default="Student Coordinator")

    event = db.relationship("Event", back_populates="organizers")
    user = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "user_id": self.user_id,
            "full_name": self.user.full_name if self.user else "",
            "email": self.user.email if self.user else "",
            "designation": self.designation,
        }


class FacultyCoordinator(db.Model):
    __tablename__ = "faculty_coordinators"
    __table_args__ = (db.UniqueConstraint("event_id", "user_id", name="uq_faculty_coord"),)

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)

    event = db.relationship("Event", back_populates="faculty_coordinators")
    user = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "user_id": self.user_id,
            "full_name": self.user.full_name if self.user else "",
            "email": self.user.email if self.user else "",
        }


class Team(db.Model):
    __tablename__ = "teams"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    leader_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_code = db.Column(db.String(40), unique=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    event = db.relationship("Event")
    leader = db.relationship("User")
    members = db.relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "event_title": self.event.title if self.event else "",
            "name": self.name,
            "leader_id": self.leader_id,
            "leader_name": self.leader.full_name if self.leader else "",
            "team_code": self.team_code,
            "members": [m.to_dict() for m in self.members],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class TeamMember(db.Model):
    __tablename__ = "team_members"

    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    member_name = db.Column(db.String(120), nullable=False)
    member_email = db.Column(db.String(160), nullable=False)
    student_id = db.Column(db.String(40), default="")
    role_in_team = db.Column(db.String(40), default="Member")

    team = db.relationship("Team", back_populates="members")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "team_id": self.team_id,
            "user_id": self.user_id,
            "member_name": self.member_name,
            "member_email": self.member_email,
            "student_id": self.student_id,
            "role_in_team": self.role_in_team,
        }


class EventRegistration(db.Model):
    __tablename__ = "event_registrations"
    __table_args__ = (db.UniqueConstraint("event_id", "user_id", name="uq_event_user_reg"),)

    id = db.Column(db.Integer, primary_key=True)
    registration_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id = db.Column(db.Integer, db.ForeignKey("teams.id", ondelete="SET NULL"), nullable=True)
    qr_payload = db.Column(db.String(180), unique=True, nullable=False)
    qr_image_base64 = db.Column(db.Text, nullable=False)
    participant_count = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="confirmed", index=True)
    notes = db.Column(db.String(255), default="")
    registered_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    event = db.relationship("Event", back_populates="registrations")
    user = db.relationship("User")
    team = db.relationship("Team")
    attendance = db.relationship("Attendance", back_populates="registration", uselist=False, cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "registration_code": self.registration_code,
            "event_id": self.event_id,
            "event_title": self.event.title if self.event else "",
            "event_date": self.event.event_date if self.event else "",
            "event_venue": self.event.venue if self.event else "",
            "event_status": self.event.status if self.event else "",
            "department_code": self.event.organizing_department.code if self.event and self.event.organizing_department else "ALL",
            "user_id": self.user_id,
            "user_name": self.user.full_name if self.user else "",
            "user_email": self.user.email if self.user else "",
            "student_id": self.user.student_id if self.user else "",
            "user_department": self.user.department.code if self.user and self.user.department else "",
            "team_id": self.team_id,
            "team_name": self.team.name if self.team else None,
            "qr_payload": self.qr_payload,
            "qr_image_base64": self.qr_image_base64,
            "participant_count": self.participant_count,
            "status": self.status,
            "notes": self.notes,
            "attended": self.attendance is not None,
            "attended_at": self.attendance.marked_at.isoformat() if self.attendance else None,
            "registered_at": self.registered_at.isoformat() if self.registered_at else None,
        }


class Attendance(db.Model):
    __tablename__ = "attendance"

    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(db.Integer, db.ForeignKey("event_registrations.id", ondelete="CASCADE"), unique=True, nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    marked_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    marked_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    registration = db.relationship("EventRegistration", back_populates="attendance")
    user = db.relationship("User", foreign_keys=[user_id])
    marked_by = db.relationship("User", foreign_keys=[marked_by_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "registration_id": self.registration_id,
            "registration_code": self.registration.registration_code if self.registration else "",
            "event_id": self.event_id,
            "user_id": self.user_id,
            "user_name": self.user.full_name if self.user else "",
            "student_id": self.user.student_id if self.user else "",
            "marked_by": self.marked_by.full_name if self.marked_by else "",
            "marked_at": self.marked_at.isoformat() if self.marked_at else None,
        }


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), default="general")
    link = db.Column(db.String(200), default="")
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "message": self.message,
            "category": self.category,
            "link": self.link,
            "is_read": self.is_read,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EventGallery(db.Model):
    __tablename__ = "event_galleries"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    image_url = db.Column(db.String(350), nullable=False)
    caption = db.Column(db.String(255), default="")
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    event = db.relationship("Event", back_populates="galleries")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "event_title": self.event.title if self.event else "",
            "department_code": self.event.organizing_department.code if self.event and self.event.organizing_department else "ALL",
            "title": self.title,
            "image_url": self.image_url,
            "caption": self.caption,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Approval(db.Model):
    __tablename__ = "approvals"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision = db.Column(db.String(30), nullable=False)
    remarks = db.Column(db.Text, default="")
    decided_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    event = db.relationship("Event", back_populates="approvals")
    reviewer = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "reviewer_name": self.reviewer.full_name if self.reviewer else "",
            "decision": self.decision,
            "remarks": self.remarks,
            "decided_at": self.decided_at.isoformat() if self.decided_at else None,
        }


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    entity_type = db.Column(db.String(60), nullable=False)
    entity_id = db.Column(db.String(60), default="")
    details = db.Column(db.Text, default="")
    ip_address = db.Column(db.String(60), default="")
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    actor = db.relationship("User")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "actor_id": self.actor_id,
            "actor_name": self.actor.full_name if self.actor else "System",
            "actor_email": self.actor.email if self.actor else "",
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "details": self.details,
            "ip_address": self.ip_address,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class PlatformSetting(db.Model):
    __tablename__ = "platform_settings"

    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, nullable=False, default="")
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
