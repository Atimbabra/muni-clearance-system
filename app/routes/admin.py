from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, jsonify)
from flask_login import login_required, current_user

from sqlalchemy.orm import joinedload
from ..extensions import db
from ..models.user import User
from ..models.clearance import (ClearanceRequest, ChecklistItem,
                                DepartmentChecklistTemplate)
from ..models.audit import AuditLog
from ..forms.admin_forms import CreateStaffForm, BulkEmailForm
from ..forms.profile_forms import ProfileForm, ChangePasswordForm
from ..helpers.clearance import (admin_add_template, admin_remove_template,
                                 admin_approve_request, admin_reject_request)
from ..helpers.audit import audit
from ..helpers.notifications import store_notification
from ..helpers.email_service import send_email, build_email
from ..helpers.files import save_upload
from ..helpers.constants import DEPARTMENTS

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def _require_admin(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Access denied.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ──────────────────────────────────────────────────────────────
@admin_bp.route('/dashboard')
@login_required
@_require_admin
def dashboard():
    total_students      = User.query.filter_by(role='student').count()
    total_staff         = User.query.filter_by(role='staff').count()
    total_cleared       = ClearanceRequest.query.filter_by(status='cleared').count()
    total_approved      = ClearanceRequest.query.filter_by(status='approved').count()
    total_pending_approval = ClearanceRequest.query.filter_by(
                              status='pending_approval').count()
    total_rejected      = ClearanceRequest.query.filter_by(status='rejected').count()

    recent_cleared = (
        db.session.query(User, ClearanceRequest)
        .join(ClearanceRequest, ClearanceRequest.student_id == User.id)
        .filter(ClearanceRequest.status == 'cleared')
        .order_by(ClearanceRequest.completed_at.desc())
        .limit(5).all()
    )
    recent_reg = (
        User.query.filter_by(role='student')
        .order_by(User.created_at.desc()).limit(5).all()
    )
    dept_stats = {}
    for dk in DEPARTMENTS:
        total   = ChecklistItem.query.filter_by(department=dk).count()
        cleared = ChecklistItem.query.filter_by(
            department=dk, status='cleared').count()
        dept_stats[dk] = {
            'total': total, 'cleared': cleared,
            'pct': int(cleared / total * 100) if total else 0,
        }
    return render_template(
        'admin/dashboard.html',
        total_students=total_students, total_staff=total_staff,
        total_cleared=total_cleared,   total_approved=total_approved,
        total_pending_approval=total_pending_approval,
        total_rejected=total_rejected,
        recent_cleared=recent_cleared, recent_reg=recent_reg,
        dept_stats=dept_stats,
    )


# ── Approve / reject clearance requests ───────────────────────────────────
@admin_bp.route('/clearance-requests')
@login_required
@_require_admin
def clearance_requests():
    """List all student clearance requests with their status."""
    status_filter = request.args.get('status', '')
    q             = request.args.get('q', '').lower()

    rows = (ClearanceRequest.query
             .options(joinedload(ClearanceRequest.student))
             .order_by(ClearanceRequest.submitted_at.desc())
             .all())
    if q:
        rows = [r for r in rows
                if q in r.student.full_name.lower()
                or q in (r.student.student_no or '').lower()]
    if status_filter:
        rows = [r for r in rows if r.status == status_filter]

    return render_template('admin/clearance_requests.html',
                           rows=rows, status_filter=status_filter, q=q)


@admin_bp.route('/clearance-requests/<int:req_id>/approve', methods=['POST'])
@login_required
@_require_admin
def approve_request(req_id):
    cr = ClearanceRequest.query.get_or_404(req_id)
    if cr.status != 'pending_approval':
        flash('This request is not pending approval.', 'warning')
        return redirect(url_for('admin.clearance_requests'))

    admin_approve_request(cr, current_user.id)
    audit(current_user.id, 'CR_APPROVED', f'req:{req_id} student:{cr.student_id}')

    store_notification(
        cr.student_id,
        '✅ Your clearance request has been approved! '
        'Departments can now clear your checklist items.',
        url_for('student.clearance'),
    )
    send_email(
        cr.student.email,
        'Muni University Arua — Clearance Request Approved ✅',
        build_email(
            'Your Clearance Request Has Been Approved!',
            f'<p>Dear <b>{cr.student.full_name}</b>,</p>'
            '<p>Your graduation clearance request has been <b>approved</b>. '
            'Department staff will now review and clear your checklist items.</p>'
            '<p>Log in to track your progress.</p>',
            'View My Clearance', url_for('student.clearance', _external=True),
        )
    )
    flash(f'Clearance request for {cr.student.full_name} approved.', 'success')
    return redirect(url_for('admin.clearance_requests'))


@admin_bp.route('/clearance-requests/<int:req_id>/reject', methods=['POST'])
@login_required
@_require_admin
def reject_request(req_id):
    cr     = ClearanceRequest.query.get_or_404(req_id)
    remark = request.form.get('remark', '').strip()
    if not remark:
        flash('Please provide a reason for rejection.', 'danger')
        return redirect(url_for('admin.clearance_requests'))

    admin_reject_request(cr, current_user.id, remark)
    audit(current_user.id, 'CR_REJECTED', f'req:{req_id}')

    store_notification(
        cr.student_id,
        f'❌ Your clearance request was rejected. Reason: {remark}',
        url_for('student.clearance'),
    )
    send_email(
        cr.student.email,
        'Muni University Arua — Clearance Request Rejected',
        build_email(
            'Clearance Request Rejected',
            f'<p>Dear <b>{cr.student.full_name}</b>,</p>'
            f'<p>Your clearance request has been <b>rejected</b>.</p>'
            f'<p><b>Reason:</b> {remark}</p>'
            '<p>Please address this issue and re-submit your request.</p>',
            'Contact Admin', url_for('public.index', _external=True),
        )
    )
    flash(f'Request for {cr.student.full_name} rejected.', 'warning')
    return redirect(url_for('admin.clearance_requests'))


# ── Global checklist template management ──────────────────────────────────
@admin_bp.route('/checklist-templates')
@login_required
@_require_admin
def checklist_templates():
    dept_filter = request.args.get('dept', '')
    query = DepartmentChecklistTemplate.query.order_by(
        DepartmentChecklistTemplate.department,
        DepartmentChecklistTemplate.id
    )
    if dept_filter:
        query = query.filter_by(department=dept_filter)
    items = query.all()
    return render_template('admin/checklist_templates.html',
                           items=items, dept_filter=dept_filter)


@admin_bp.route('/checklist-templates/add', methods=['POST'])
@login_required
@_require_admin
def add_template():
    department = request.form.get('department', '').strip()
    item_text  = request.form.get('item_text', '').strip()

    if not department or department not in DEPARTMENTS:
        flash('Please select a valid department.', 'danger')
        return redirect(url_for('admin.checklist_templates'))
    if not item_text:
        flash('Item text cannot be empty.', 'danger')
        return redirect(url_for('admin.checklist_templates'))

    tpl = admin_add_template(department, item_text, current_user.id)
    audit(current_user.id, 'TEMPLATE_ADD',
          f'dept:{department} text:{item_text[:40]}')

    students_affected = ClearanceRequest.query.count()
    flash(f'✅ Item added to {DEPARTMENTS[department]["name"]} template '
          f'and propagated to {students_affected} existing student(s).', 'success')
    return redirect(url_for('admin.checklist_templates'))


@admin_bp.route('/checklist-templates/remove/<int:tid>', methods=['POST'])
@login_required
@_require_admin
def remove_template(tid):
    tpl = admin_remove_template(tid)
    audit(current_user.id, 'TEMPLATE_REMOVE', f'tid:{tid}')
    flash(f'Item removed from template. '
          f'Students who still had it pending have had it removed.', 'info')
    return redirect(url_for('admin.checklist_templates'))


# ── Students list ──────────────────────────────────────────────────────────
@admin_bp.route('/students')
@login_required
@_require_admin
def students():
    q       = request.args.get('q', '').lower()
    status  = request.args.get('status', '')
    program = request.args.get('program', '')
    rows    = User.query.filter_by(role='student').order_by(User.created_at.desc()).all()
    if q:
        rows = [u for u in rows
                if q in u.full_name.lower()
                or q in (u.student_no or '').lower()
                or q in u.email.lower()]
    if status:
        rows = [u for u in rows if u.clearance_request
                and u.clearance_request.status == status]
    if program:
        rows = [u for u in rows if u.program == program]
    return render_template('admin/students.html',
                           students=rows, q=q, status=status, program=program)


# ── Staff management ───────────────────────────────────────────────────────
@admin_bp.route('/staff', methods=['GET', 'POST'])
@login_required
@_require_admin
def staff():
    form = CreateStaffForm()
    if form.validate_on_submit():
        user = User(role='staff',
                    full_name=form.full_name.data.strip(),
                    email=form.email.data.strip().lower(),
                    phone=form.phone.data.strip(),
                    department=form.department.data,
                    position=form.position.data.strip())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        send_email(user.email, '👔 Muni University Arua — Staff Account Created',
                   build_email('Your Staff Account is Ready',
                       f'<p>Dear <b>{user.full_name}</b>,</p>'
                       f'<p>Your account for <b>{DEPARTMENTS[user.department]["name"]}</b> '
                       f'has been created.</p>'
                       f'<p>Email: <b>{user.email}</b> | '
                       f'Password: <b>{form.password.data}</b></p>',
                       'Login Now', url_for('auth.login', _external=True)))
        audit(current_user.id, 'CREATE_STAFF',
              f'email:{user.email} dept:{user.department}')
        flash(f'Staff account created for {user.full_name}.', 'success')
        return redirect(url_for('admin.staff'))

    staff_list = (User.query.filter_by(role='staff')
                  .order_by(User.department, User.full_name).all())
    return render_template('admin/staff.html', form=form, staff=staff_list)


# ── Toggle / delete user ───────────────────────────────────────────────────
@admin_bp.route('/toggle-user/<int:uid>', methods=['POST'])
@login_required
@_require_admin
def toggle_user(uid):
    user = User.query.get_or_404(uid)
    user.is_active = not user.is_active
    db.session.commit()
    audit(current_user.id, 'TOGGLE_USER', f'uid:{uid} active:{user.is_active}')
    return jsonify({'ok': True, 'is_active': user.is_active})


@admin_bp.route('/delete-user/<int:uid>', methods=['POST'])
@login_required
@_require_admin
def delete_user(uid):
    user = User.query.get_or_404(uid)
    db.session.delete(user)
    db.session.commit()
    audit(current_user.id, 'DELETE_USER', f'uid:{uid}')
    flash('User deleted.', 'success')
    return redirect(request.referrer or url_for('admin.students'))


# ── Bulk email ─────────────────────────────────────────────────────────────
@admin_bp.route('/send-email', methods=['GET', 'POST'])
@login_required
@_require_admin
def send_email_page():
    form = BulkEmailForm()
    if form.validate_on_submit():
        audience = form.audience.data
        if audience == 'specific':
            emails = [e.strip() for e in form.emails.data.split(',') if e.strip()]
        else:
            q = User.query.filter_by(role='student')
            if audience == 'cleared':
                ids = [cr.student_id for cr in
                       ClearanceRequest.query.filter_by(status='cleared').all()]
                q   = q.filter(User.id.in_(ids))
            elif audience == 'pending':
                ids = [cr.student_id for cr in
                       ClearanceRequest.query.filter_by(
                           status='pending_approval').all()]
                q   = q.filter(User.id.in_(ids))
            emails = [u.email for u in q.all()]

        html = build_email(form.subject.data,
                           f'<p>{form.body.data.replace(chr(10), "<br>")}</p>')
        for em in emails:
            send_email(em, form.subject.data, html)
        audit(current_user.id, 'BULK_EMAIL',
              f'audience:{audience} count:{len(emails)}')
        flash(f'Email sent to {len(emails)} recipient(s).', 'success')
        return redirect(url_for('admin.send_email_page'))
    return render_template('admin/send_email.html', form=form)


# ── Audit log ──────────────────────────────────────────────────────────────
@admin_bp.route('/audit')
@login_required
@_require_admin
def audit_log():
    logs = (AuditLog.query
            .options(joinedload(AuditLog.user))
            .order_by(AuditLog.created_at.desc())
            .limit(200).all())
    return render_template('admin/audit.html', logs=logs)


# ── Reports ────────────────────────────────────────────────────────────────
@admin_bp.route('/reports')
@login_required
@_require_admin
def reports():
    q      = request.args.get('q', '').lower()
    status = request.args.get('status', '')

    crs = (ClearanceRequest.query
           .options(joinedload(ClearanceRequest.student))
           .order_by(ClearanceRequest.submitted_at.desc()).all())

    # Build flat row dicts so the template can access all fields simply
    rows = []
    for cr in crs:
        stu = cr.student
        if not stu:
            continue
        row = {
            'req_id':       cr.id,
            'status':       cr.status,
            'status_label': cr.status_label,
            'status_badge': cr.status_badge_class,
            'submitted_at': cr.submitted_at,
            'completed_at': cr.completed_at,
            'progress_pct': cr.progress_pct,
            'cleared':      cr.cleared_items,
            'total':        cr.total_items,
            'full_name':    stu.full_name,
            'email':        stu.email,
            'student_no':   stu.student_no or '—',
            'program':      stu.program or '—',
            'acad_year':    stu.acad_year or '—',
        }
        rows.append(row)

    if q:
        rows = [r for r in rows
                if q in r['full_name'].lower()
                or q in r['student_no'].lower()
                or q in r['email'].lower()]
    if status:
        rows = [r for r in rows if r['status'] == status]

    return render_template('admin/reports.html', rows=rows, q=q, status=status)


# ── Profile ────────────────────────────────────────────────────────────────
@admin_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@_require_admin
def profile():
    form     = ProfileForm(obj=current_user)
    pwd_form = ChangePasswordForm()
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.phone     = form.phone.data.strip()
        url = save_upload(form.avatar.data, prefix=f'avatar_{current_user.id}')
        if url:
            current_user.avatar_url = url
        db.session.commit()
        audit(current_user.id, 'PROFILE_UPDATE')
        flash('Profile updated.', 'success')
        return redirect(url_for('admin.profile'))
    return render_template('profile.html', form=form, pwd_form=pwd_form)


@admin_bp.route('/change-password', methods=['POST'])
@login_required
@_require_admin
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
    return redirect(url_for('admin.profile'))
