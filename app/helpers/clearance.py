from datetime import datetime
from ..extensions import db
from ..models.clearance import (ClearanceRequest, ChecklistItem,
                                DepartmentChecklistTemplate)
from .constants import DEPARTMENTS


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — global template management
# ══════════════════════════════════════════════════════════════════════════════

def admin_add_template(department: str, item_text: str, admin_id: int):
    """
    Admin adds a checklist item to a department template.
    → Propagates immediately to every existing clearance request
      (regardless of status) as a new pending item.
    """
    tpl = DepartmentChecklistTemplate(
        department=department,
        item_text=item_text.strip(),
        created_by=admin_id,
    )
    db.session.add(tpl)
    db.session.flush()

    # Propagate to all existing requests
    all_requests = ClearanceRequest.query.all()
    for cr in all_requests:
        db.session.add(ChecklistItem(
            request_id=cr.id,
            department=department,
            item_text=item_text.strip(),
            source='admin',
            status='pending',
        ))
    db.session.commit()
    return tpl


def admin_remove_template(template_id: int):
    """
    Admin removes a global template item.
    → Marks it inactive.
    → Deletes it from any student that still has it PENDING
      (already cleared/rejected items are kept as historical record).
    """
    tpl = DepartmentChecklistTemplate.query.get_or_404(template_id)
    tpl.is_active = False
    db.session.flush()

    # Remove from students where still pending
    ChecklistItem.query.filter_by(
        item_text=tpl.item_text,
        department=tpl.department,
        source='admin',
        status='pending',
    ).delete(synchronize_session=False)
    db.session.commit()
    return tpl


# ══════════════════════════════════════════════════════════════════════════════
# STAFF — per-student item management
# ══════════════════════════════════════════════════════════════════════════════

def staff_add_item(request_id: int, department: str,
                   item_text: str, staff_id: int):
    """
    Staff adds a checklist item for ONE specific student only (source='staff').
    """
    item = ChecklistItem(
        request_id=request_id,
        department=department,
        item_text=item_text.strip(),
        source='staff',
        status='pending',
    )
    db.session.add(item)
    db.session.commit()
    return item


def staff_remove_item(item_id: int, department: str):
    """
    Staff removes a checklist item for a specific student.
    - Can remove both staff-added and admin-sourced items
    - Only pending items can be removed (cleared/rejected kept as history)
    - Only removes for THIS student, does not affect other students or templates
    """
    item = ChecklistItem.query.filter_by(
        id=item_id,
        department=department,
        status='pending',
    ).first_or_404()
    db.session.delete(item)
    db.session.commit()
    return item


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — approve / reject clearance requests
# ══════════════════════════════════════════════════════════════════════════════

def admin_approve_request(cr: ClearanceRequest, admin_id: int):
    """Admin approves a student's clearance request."""
    cr.status      = 'approved'
    cr.approved_by = admin_id
    cr.approved_at = datetime.utcnow()
    cr.admin_remark = None
    db.session.commit()


def admin_reject_request(cr: ClearanceRequest, admin_id: int, remark: str):
    """Admin rejects a student's clearance request with a reason."""
    cr.status       = 'rejected'
    cr.approved_by  = admin_id
    cr.approved_at  = datetime.utcnow()
    cr.admin_remark = remark
    db.session.commit()


# ══════════════════════════════════════════════════════════════════════════════
# STUDENT — submit clearance request
# ══════════════════════════════════════════════════════════════════════════════

def submit_clearance_request(student_id: int) -> ClearanceRequest:
    """
    Student submits a clearance request.
    - Creates ClearanceRequest with status='pending_approval'
    - Copies all active admin templates into ChecklistItem rows
    - If a department has no templates, the department still appears
      (with zero items) so staff/admin can add items later
    """
    cr = ClearanceRequest.query.filter_by(student_id=student_id).first()
    if cr:
        return cr   # already submitted

    cr = ClearanceRequest(student_id=student_id,
                          status='pending_approval')
    db.session.add(cr)
    db.session.flush()   # get cr.id

    # Copy active admin templates
    templates = DepartmentChecklistTemplate.query.filter_by(is_active=True).all()
    for tpl in templates:
        db.session.add(ChecklistItem(
            request_id=cr.id,
            department=tpl.department,
            item_text=tpl.item_text,
            source='admin',
        ))
    # No templates for a dept? That's fine — dept will show with 0 items
    db.session.commit()
    return cr


# ══════════════════════════════════════════════════════════════════════════════
# STAFF — approve / reject individual items
# ══════════════════════════════════════════════════════════════════════════════

def apply_item_action(item: ChecklistItem, action: str,
                      approver_id: int, remark: str = '') -> bool:
    """
    Update a single checklist item.
    action: 'cleared' | 'rejected' | 'pending'
    Returns True if the whole request is now fully cleared.
    """
    item.status      = action
    item.approved_by = approver_id if action != 'pending' else None
    item.approved_at = datetime.utcnow() if action != 'pending' else None
    item.remark      = remark if action == 'rejected' else ''
    db.session.flush()

    cr = item.clearance_request
    cr.recompute_status()
    db.session.commit()
    return cr.status == 'cleared'


def bulk_clear_dept(req_ids: list, department: str, approver_id: int) -> list:
    """
    Bulk-clear all pending items for a department across multiple requests.
    Returns request IDs that became fully cleared.
    """
    now = datetime.utcnow()
    fully_cleared = []
    for rid in req_ids:
        items = ChecklistItem.query.filter_by(
            request_id=rid, department=department, status='pending'
        ).all()
        for item in items:
            item.status      = 'cleared'
            item.approved_by = approver_id
            item.approved_at = now
        db.session.flush()
        cr = ClearanceRequest.query.get(rid)
        if cr:
            cr.recompute_status()
            if cr.status == 'cleared':
                fully_cleared.append(rid)
    db.session.commit()
    return fully_cleared


def ensure_dept_templates():
    """Seed default templates from constants on first run."""
    from .constants import DEFAULT_CHECKLIST
    if DepartmentChecklistTemplate.query.first():
        return
    for dept, items in DEFAULT_CHECKLIST.items():
        for text in items:
            db.session.add(DepartmentChecklistTemplate(
                department=dept, item_text=text
            ))
    db.session.commit()
