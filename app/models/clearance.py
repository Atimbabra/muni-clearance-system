from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from ..extensions import db


class DepartmentChecklistTemplate(db.Model):
    """
    ADMIN-managed global checklist templates per department.
    When admin adds an item here it propagates to ALL students.
    When admin removes it, it is removed from students who still have it pending.
    """
    __tablename__ = 'dept_checklist_templates'

    id         = Column(Integer, primary_key=True)
    department = Column(String(50),  nullable=False, index=True)
    item_text  = Column(String(255), nullable=False)
    is_active  = Column(Boolean, default=True, nullable=False)
    created_by = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'))
    created_at = Column(DateTime, default=datetime.utcnow)

    creator = relationship('User', foreign_keys=[created_by])

    def __repr__(self):
        return f'<Template dept={self.department} active={self.is_active}>'


class ClearanceRequest(db.Model):
    """
    A student's graduation clearance request.

    Status lifecycle:
        pending_approval  →  student submitted, waiting for admin to approve
        approved          →  admin approved, staff can now clear items
        rejected          →  admin rejected with a reason
        cleared           →  all checklist items cleared, certificate available
    """
    __tablename__ = 'clearance_requests'

    id              = Column(Integer, primary_key=True)
    student_id      = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'),
                             unique=True, nullable=False, index=True)
    # pending_approval | approved | rejected | cleared
    status          = Column(String(20), default='pending_approval')
    admin_remark    = Column(Text)          # rejection reason from admin
    approved_by     = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'))
    approved_at     = Column(DateTime)
    submitted_at    = Column(DateTime, default=datetime.utcnow)
    completed_at    = Column(DateTime)

    student  = relationship('User', foreign_keys=[student_id])
    approver = relationship('User', foreign_keys=[approved_by])

    checklist_items = relationship(
        'ChecklistItem',
        back_populates='clearance_request',
        foreign_keys='ChecklistItem.request_id',
        cascade='all, delete-orphan',
        lazy='dynamic',
    )

    # ── Computed helpers ────────────────────────────────────────────────────
    @property
    def total_items(self) -> int:
        return self.checklist_items.count()

    @property
    def cleared_items(self) -> int:
        return self.checklist_items.filter_by(status='cleared').count()

    @property
    def progress_pct(self) -> int:
        t = self.total_items
        return int(self.cleared_items / t * 100) if t else 0

    def items_by_dept(self, department: str):
        return self.checklist_items.filter_by(department=department).all()

    def recompute_status(self):
        """
        Mark 'cleared' only when:
          - request is 'approved' AND
          - at least one item exists AND
          - every item is cleared
        """
        if self.status not in ('approved', 'cleared'):
            return   # can't clear if pending_approval or rejected
        items = self.checklist_items.all()
        if items and all(i.status == 'cleared' for i in items):
            self.status       = 'cleared'
            self.completed_at = datetime.utcnow()
        else:
            self.status       = 'approved'
            self.completed_at = None

    # ── Status display helpers ──────────────────────────────────────────────
    @property
    def status_label(self) -> str:
        return {
            'pending_approval': 'Pending Admin Approval',
            'approved':         'In Progress',
            'rejected':         'Rejected by Admin',
            'cleared':          'Fully Cleared',
        }.get(self.status, self.status.replace('_', ' ').title())

    @property
    def status_badge_class(self) -> str:
        return {
            'pending_approval': 'bp',
            'approved':         'bb',
            'rejected':         'br',
            'cleared':          'bc',
        }.get(self.status, 'bp')

    def __repr__(self):
        return f'<ClearanceRequest id={self.id} status={self.status}>'


class ChecklistItem(db.Model):
    """
    Per-student checklist row.

    source:
        'admin'  – propagated from DepartmentChecklistTemplate (affects ALL students)
        'staff'  – added by staff for THIS specific student only
    """
    __tablename__ = 'checklist_items'

    id          = Column(Integer, primary_key=True)
    request_id  = Column(Integer, ForeignKey('clearance_requests.id',
                          ondelete='CASCADE'), nullable=False, index=True)
    department  = Column(String(50),  nullable=False)
    item_text   = Column(String(255), nullable=False)
    source      = Column(String(10),  default='admin')    # 'admin' | 'staff'
    status      = Column(String(20),  default='pending')  # pending|cleared|rejected
    remark      = Column(Text)
    approved_by = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'))
    approved_at = Column(DateTime)
    doc_url     = Column(String(255))

    clearance_request = relationship('ClearanceRequest',
                                     back_populates='checklist_items',
                                     foreign_keys=[request_id])
    approver = relationship('User', foreign_keys=[approved_by])

    @property
    def approved_at_str(self) -> str:
        return (self.approved_at.strftime('%d %b %Y %H:%M')
                if self.approved_at else '')

    def __repr__(self):
        return (f'<ChecklistItem dept={self.department} '
                f'src={self.source} status={self.status}>')
