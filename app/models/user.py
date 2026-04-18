from datetime import datetime
from flask_login import UserMixin
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from ..extensions import db, bcrypt


class User(UserMixin, db.Model):
    """
    Single users table for all three roles:
        admin   — system administrator
        staff   — departmental staff (library, finance, faculty)
        student — graduating student
    """
    __tablename__ = 'users'

    id         = Column(Integer, primary_key=True)
    role       = Column(String(10),  nullable=False)
    full_name  = Column(String(120), nullable=False)
    email      = Column(String(120), unique=True, nullable=False, index=True)
    phone      = Column(String(30))
    password_h = Column(String(256), nullable=False)

    # Staff-only
    department = Column(String(50))
    position   = Column(String(80))

    # Student-only
    student_no = Column(String(50), unique=True, index=True)
    program    = Column(String(120))
    acad_year  = Column(String(20))

    is_active  = Column(Boolean, default=True,  nullable=False)
    avatar_url = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

    # ── Relationships ──────────────────────────────────────────────────────
    # foreign_keys= is mandatory when the same table is referenced by
    # multiple columns in the related model (e.g. ChecklistItem has both
    # request_id FK and approved_by FK pointing at users).
    notifications = relationship(
        'Notification',
        back_populates='user',
        foreign_keys='Notification.user_id',
        cascade='all, delete-orphan',
        lazy='dynamic',
    )
    password_resets = relationship(
        'PasswordReset',
        back_populates='user',
        foreign_keys='PasswordReset.user_id',
        cascade='all, delete-orphan',
    )
    audit_logs = relationship(
        'AuditLog',
        back_populates='user',
        foreign_keys='AuditLog.user_id',
        cascade='all, delete-orphan',
    )

    # ── Password (using Flask-Bcrypt) ──────────────────────────────────────
    def set_password(self, password: str):
        self.password_h = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password: str) -> bool:
        return bcrypt.check_password_hash(self.password_h, password)

    # ── Flask-Login required ───────────────────────────────────────────────
    def get_id(self):
        return str(self.id)

    # ── Helpers ───────────────────────────────────────────────────────────
    def get_full_name(self) -> str:
        return self.full_name

    @property
    def is_admin(self)   -> bool: return self.role == 'admin'
    @property
    def is_staff(self)   -> bool: return self.role == 'staff'
    @property
    def is_student(self) -> bool: return self.role == 'student'

    @property
    def clearance_request(self):
        from .clearance import ClearanceRequest
        return ClearanceRequest.query.filter_by(student_id=self.id).first()

    @property
    def unread_notification_count(self) -> int:
        return self.notifications.filter_by(is_read=False).count()

    def __repr__(self):
        return f'<User {self.email} [{self.role}]>'
