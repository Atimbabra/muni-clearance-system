from flask import (Blueprint, render_template, redirect,
                   url_for, flash, send_file, request)
from flask_login import login_required, current_user

from ..extensions import db
from ..models.clearance import ClearanceRequest, ChecklistItem
from ..forms.profile_forms import ProfileForm, ChangePasswordForm
from ..helpers.clearance import submit_clearance_request
from ..helpers.pdf import generate_clearance_pdf
from ..helpers.files import save_upload
from ..helpers.audit import audit
from ..helpers.constants import DEPARTMENTS

student_bp = Blueprint('student', __name__, url_prefix='/student')


def _require_student(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'student':
            flash('Access denied.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def _get_cr():
    return ClearanceRequest.query.filter_by(student_id=current_user.id).first()


# ── Dashboard ──────────────────────────────────────────────────────────────
@student_bp.route('/dashboard')
@login_required
@_require_student
def dashboard():
    cr = _get_cr()
    dept_summary = {}
    if cr and cr.status in ('approved', 'cleared'):
        for dk, dv in DEPARTMENTS.items():
            items = cr.items_by_dept(dk)
            done  = sum(1 for i in items if i.status == 'cleared')
            rej   = sum(1 for i in items if i.status == 'rejected')
            dept_summary[dk] = {**dv, 'done': done,
                                 'total': len(items), 'rejected': rej}
    return render_template('student/dashboard.html',
                           cr=cr, dept_summary=dept_summary)


# ── Request Clearance ──────────────────────────────────────────────────────
@student_bp.route('/request-clearance', methods=['GET', 'POST'])
@login_required
@_require_student
def request_clearance():
    cr = _get_cr()
    if cr:
        return redirect(url_for('student.clearance'))

    if request.method == 'POST':
        cr = submit_clearance_request(current_user.id)
        audit(current_user.id, 'CLEARANCE_REQUESTED', f'CLR-{cr.id:04d}')
        flash('Clearance request submitted! '
              'Waiting for admin approval before processing begins.', 'success')
        return redirect(url_for('student.clearance'))

    return render_template('student/request_clearance.html')


# ── Clearance status / checklist ───────────────────────────────────────────
@student_bp.route('/clearance')
@login_required
@_require_student
def clearance():
    cr = _get_cr()
    if not cr:
        # No request submitted — redirect to dashboard where the CTA button is
        flash('Please submit a clearance request first.', 'info')
        return redirect(url_for('student.dashboard'))

    # Build dept_items for all depts (even those with zero items)
    dept_items = {dk: cr.items_by_dept(dk) for dk in DEPARTMENTS}
    return render_template('student/clearance.html',
                           cr=cr, dept_items=dept_items)


# ── Upload document ────────────────────────────────────────────────────────
@student_bp.route('/upload/<int:item_id>', methods=['POST'])
@login_required
@_require_student
def upload_doc(item_id):
    item = ChecklistItem.query.get_or_404(item_id)
    if item.clearance_request.student_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('student.clearance'))
    url = save_upload(request.files.get('document'),
                      prefix=f'item_{item_id}')
    if url:
        item.doc_url = url
        db.session.commit()
        flash('Document uploaded. Staff will review it.', 'success')
    else:
        flash('Invalid file. Allowed: PDF, JPG, PNG.', 'danger')
    return redirect(url_for('student.clearance'))


# ── Download certificate ───────────────────────────────────────────────────
@student_bp.route('/certificate')
@login_required
@_require_student
def certificate():
    cr = _get_cr()
    if not cr or cr.status != 'cleared':
        flash('Certificate not available — clearance is not yet complete.', 'warning')
        return redirect(url_for('student.clearance'))
    items = cr.checklist_items.all()
    pdf   = generate_clearance_pdf(current_user, cr, items)
    audit(current_user.id, 'DOWNLOAD_CERT', f'CLR-{cr.id:04d}')
    return send_file(pdf,
                     download_name=f'MUNI_Clearance_{current_user.student_no}.pdf',
                     as_attachment=True, mimetype='application/pdf')


# ── Profile ────────────────────────────────────────────────────────────────
@student_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@_require_student
def profile():
    form     = ProfileForm(obj=current_user)
    pwd_form = ChangePasswordForm()
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.phone     = form.phone.data.strip()
        current_user.program   = form.program.data
        current_user.acad_year = form.acad_year.data
        url = save_upload(form.avatar.data, prefix=f'avatar_{current_user.id}')
        if url:
            current_user.avatar_url = url
        db.session.commit()
        audit(current_user.id, 'PROFILE_UPDATE')
        flash('Profile updated.', 'success')
        return redirect(url_for('student.profile'))
    return render_template('profile.html', form=form, pwd_form=pwd_form)


@student_bp.route('/change-password', methods=['POST'])
@login_required
@_require_student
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
    return redirect(url_for('student.profile'))
