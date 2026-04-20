from datetime import datetime
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify)
from flask_login import login_required, current_user

from sqlalchemy.orm import joinedload
from ..extensions import db
from ..models.clearance import ClearanceRequest, ChecklistItem
from ..models.user import User
from ..forms.profile_forms import ProfileForm, ChangePasswordForm
from ..helpers.clearance import (apply_item_action, bulk_clear_dept,
                                 staff_add_item, staff_remove_item)
from ..helpers.notifications import store_notification
from ..helpers.email_service import send_email, build_email
from ..helpers.audit import audit
from ..helpers.files import save_upload
from ..helpers.constants import DEPARTMENTS

staff_bp = Blueprint('staff', __name__, url_prefix='/staff')


def _require_staff(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'staff':
            flash('Access denied.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ──────────────────────────────────────────────────────────────
@staff_bp.route('/dashboard')
@login_required
@_require_staff
def dashboard():
    dept = current_user.department
    pending_req_ids = (
        db.session.query(ChecklistItem.request_id)
        .filter_by(department=dept, status='pending')
        .distinct().all()
    )
    pending = []
    for (rid,) in pending_req_ids:
        cr = ClearanceRequest.query.get(rid)
        if cr:
            pending.append(cr)

    today_str     = datetime.utcnow().strftime('%Y-%m-%d')
    cleared_today = ChecklistItem.query.filter(
        ChecklistItem.department == dept,
        ChecklistItem.status == 'cleared',
        db.func.date(ChecklistItem.approved_at) == today_str,
    ).count()
    total_cleared = ChecklistItem.query.filter_by(
        department=dept, status='cleared').count()

    return render_template('staff/dashboard.html',
                           pending=pending,
                           cleared_today=cleared_today,
                           total_cleared=total_cleared,
                           dept_info=DEPARTMENTS.get(dept, {}))


# ── Review one student ─────────────────────────────────────────────────────
@staff_bp.route('/review/<int:req_id>')
@login_required
@_require_staff
def review(req_id):
    dept  = current_user.department
    cr    = ClearanceRequest.query.get_or_404(req_id)
    items = (ChecklistItem.query
             .filter_by(request_id=req_id, department=dept)
             .options(joinedload(ChecklistItem.approver))
             .order_by(ChecklistItem.id).all())
    done = sum(1 for i in items if i.status == 'cleared')
    pct  = int(done / len(items) * 100) if items else 0
    return render_template('staff/review.html',
                           cr=cr, items=items, done=done, pct=pct,
                           dept_info=DEPARTMENTS.get(dept, {}))


# ── AJAX: Approve / Reject one item ───────────────────────────────────────
@staff_bp.route('/action', methods=['POST'])
@login_required
@_require_staff
def action():
    data    = request.get_json()
    item_id = data.get('item_id')
    act     = data.get('action')      # cleared | rejected | pending
    remark  = data.get('remark', '')

    item = ChecklistItem.query.get_or_404(item_id)
    if item.department != current_user.department:
        return jsonify({'error': 'Unauthorized'}), 403

    all_cleared = apply_item_action(item, act, current_user.id, remark)
    dept_name   = DEPARTMENTS[current_user.department]['name']
    student     = item.clearance_request.student

    msg = (f"✅ {dept_name} cleared: '{item.item_text[:50]}'"
           if act == 'cleared' else
           f"❌ {dept_name} rejected: '{item.item_text[:50]}'"
           + (f". Remark: {remark}" if remark else "")
           if act == 'rejected' else
           f"↩️ {dept_name} revoked: '{item.item_text[:50]}'")

    store_notification(student.id, msg, url_for('student.clearance'))
    send_email(student.email,
               f'Muni University Arua Clearance Update — {dept_name}',
               build_email(f'Item {"Cleared ✅" if act=="cleared" else "Rejected ❌"}',
                   f'<p>Dear <b>{student.full_name}</b>,</p>'
                   f'<p>Your item <b>"{item.item_text}"</b> has been <b>{act}</b>.</p>'
                   + (f'<p><b>Remark:</b> {remark}</p>' if remark else ''),
                   'View Clearance', url_for('student.clearance', _external=True)))

    if all_cleared:
        store_notification(student.id,
            '🎉 Congratulations! You are fully cleared for graduation!',
            url_for('student.clearance'))

    audit(current_user.id, f'ITEM_{act.upper()}', f'item:{item_id}')
    return jsonify({'ok': True, 'all_cleared': all_cleared, 'action': act,
                    'approved_by': current_user.full_name if act != 'pending' else None,
                    'approved_at': item.approved_at_str, 'remark': remark})


# ── AJAX: Bulk clear ───────────────────────────────────────────────────────
@staff_bp.route('/bulk-clear', methods=['POST'])
@login_required
@_require_staff
def bulk_clear():
    req_ids   = request.get_json().get('req_ids', [])
    dept      = current_user.department
    dept_name = DEPARTMENTS[dept]['name']
    fully     = bulk_clear_dept(req_ids, dept, current_user.id)
    names     = []
    for rid in req_ids:
        cr = ClearanceRequest.query.get(rid)
        if cr and cr.student:
            store_notification(cr.student.id,
                f'✅ {dept_name} bulk-cleared all your pending items.',
                url_for('student.clearance'))
            if rid in fully:
                store_notification(cr.student.id,
                    '🎉 You are now fully cleared for graduation!',
                    url_for('student.clearance'))
            names.append(cr.student.full_name)
    audit(current_user.id, 'BULK_CLEAR', f'dept:{dept} reqs:{req_ids}')
    return jsonify({'ok': True, 'count': len(req_ids), 'students': names})


# ── Add item to ONE specific student ──────────────────────────────────────
@staff_bp.route('/add-item/<int:req_id>', methods=['POST'])
@login_required
@_require_staff
def add_student_item(req_id):
    """
    Staff adds a checklist item for ONE specific student only.
    Does NOT affect any other student or the global template.
    """
    cr        = ClearanceRequest.query.get_or_404(req_id)
    dept      = current_user.department
    item_text = request.form.get('item_text', '').strip()

    if not item_text:
        flash('Item text cannot be empty.', 'danger')
        return redirect(url_for('staff.review', req_id=req_id))
    if len(item_text) > 255:
        flash('Item text too long (max 255 characters).', 'danger')
        return redirect(url_for('staff.review', req_id=req_id))

    staff_add_item(req_id, dept, item_text, current_user.id)
    store_notification(cr.student.id,
        f'📋 {DEPARTMENTS[dept]["name"]} added a new item to your checklist: "{item_text[:60]}"',
        url_for('student.clearance'))
    audit(current_user.id, 'STAFF_ITEM_ADD',
          f'req:{req_id} dept:{dept} text:{item_text[:40]}')
    flash(f'✅ Item added to {cr.student.full_name}\'s checklist.', 'success')
    return redirect(url_for('staff.review', req_id=req_id))


# ── Remove item from ONE specific student ─────────────────────────────────
@staff_bp.route('/remove-item/<int:item_id>', methods=['POST'])
@login_required
@_require_staff
def remove_student_item(item_id):
    """
    Staff removes a checklist item from ONE specific student.
    Both staff-added and admin-sourced items can be removed here
    (removing admin-sourced only affects this student, not others).
    """
    item   = ChecklistItem.query.get_or_404(item_id)
    req_id = item.request_id

    if item.department != current_user.department:
        flash('You can only remove items in your department.', 'danger')
        return redirect(url_for('staff.review', req_id=req_id))
    if item.status != 'pending':
        flash('Only pending items can be removed.', 'danger')
        return redirect(url_for('staff.review', req_id=req_id))

    cr = item.clearance_request
    staff_remove_item(item_id, current_user.department)
    store_notification(cr.student.id,
        f'🗑️ {DEPARTMENTS[current_user.department]["name"]} removed an item: "{item.item_text[:60]}"',
        url_for('student.clearance'))
    audit(current_user.id, 'STAFF_ITEM_REMOVE',
          f'item:{item_id} dept:{current_user.department}')
    flash('Item removed from student checklist.', 'info')
    return redirect(url_for('staff.review', req_id=req_id))


# ── All students ───────────────────────────────────────────────────────────
@staff_bp.route('/students')
@login_required
@_require_staff
def all_students():
    dept     = current_user.department
    q        = request.args.get('q', '').lower()
    status_f = request.args.get('status', '')
    rows = []
    for cr in ClearanceRequest.query.all():
        stu = cr.student
        if not stu:
            continue
        items        = ChecklistItem.query.filter_by(
            request_id=cr.id, department=dept).all()
        dept_total   = len(items)
        dept_cleared = sum(1 for i in items if i.status == 'cleared')
        rows.append((stu, cr, dept_cleared, dept_total))
    if q:
        rows = [r for r in rows
                if q in r[0].full_name.lower()
                or q in (r[0].student_no or '').lower()]
    if status_f == 'pending':
        rows = [r for r in rows if r[2] < r[3]]
    elif status_f == 'cleared':
        rows = [r for r in rows if r[3] > 0 and r[2] == r[3]]
    return render_template('staff/all_students.html',
                           students=rows,
                           dept_info=DEPARTMENTS.get(dept, {}),
                           q=q, status_f=status_f)


# ── Profile ────────────────────────────────────────────────────────────────
@staff_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@_require_staff
def profile():
    form     = ProfileForm(obj=current_user)
    pwd_form = ChangePasswordForm()
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.phone     = form.phone.data.strip()
        url = save_upload(form.avatar.data,
                          prefix=f'avatar_{current_user.id}')
        if url:
            current_user.avatar_url = url
        db.session.commit()
        audit(current_user.id, 'PROFILE_UPDATE')
        flash('Profile updated.', 'success')
        return redirect(url_for('staff.profile'))
    return render_template('profile.html', form=form, pwd_form=pwd_form)


@staff_bp.route('/change-password', methods=['POST'])
@login_required
@_require_staff
def change_password():
    pwd_form = ChangePasswordForm()
    if pwd_form.validate_on_submit():
        if not current_user.check_password(pwd_form.current_password.data):
            flash('Current password is incorrect.', 'danger')
        else:
            current_user.set_password(pwd_form.new_password.data)
            db.session.commit()
            audit(current_user.id, 'PASSWORD_CHANGE')
            flash('Password updated.', 'success')
    return redirect(url_for('staff.profile'))
