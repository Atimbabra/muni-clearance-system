import secrets
from datetime import datetime, timedelta
from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request)
from flask_login import login_user, logout_user, login_required, current_user

from ..extensions import db
from ..models.user import User
from ..models.password_reset import PasswordReset
from ..forms.auth_forms import (LoginForm, RegisterForm,
                                ForgotPasswordForm, ResetPasswordForm)
from ..helpers.audit import audit
from ..helpers.email_service import send_email, build_email

auth_bp = Blueprint('auth', __name__)


# ── Login ──────────────────────────────────────────────────────────────────
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(
            email=form.email.data.strip().lower()
        ).first()

        if user and user.is_active and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            user.last_login = datetime.utcnow()
            db.session.commit()
            audit(user.id, 'LOGIN', f'role:{user.role}')
            flash(f'Welcome back, {user.full_name.split()[0]}! 👋', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for(f'{user.role}.dashboard'))

        elif user and not user.is_active:
            flash('Your account has been suspended. Contact the administrator.', 'danger')
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('auth/login.html', form=form)


# ── Logout ──────────────────────────────────────────────────────────────────
@auth_bp.route('/logout')
@login_required
def logout():
    audit(current_user.id, 'LOGOUT')
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


# ── Register (students only) ─────────────────────────────────────────────
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    form = RegisterForm()
    if form.validate_on_submit():
        user = User(
            role='student',
            full_name=form.full_name.data.strip(),
            email=form.email.data.strip().lower(),
            phone=form.phone.data.strip(),
            student_no=form.student_no.data.strip().upper(),
            program=form.program.data,
            acad_year=form.acad_year.data,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        audit(user.id, 'REGISTER', f'student_no:{user.student_no}')

        send_email(
            user.email,
            '🎓 Welcome to Muni University Arua Clearance System',
            build_email(
                'Registration Successful!',
                f'<p>Dear <b>{user.full_name}</b>,</p>'
                f'<p>Your account has been created. '
                f'Student number: <b>{user.student_no}</b>.</p>'
                f'<p>Log in to begin your graduation clearance.</p>',
                'Login Now', url_for('auth.login', _external=True),
            )
        )
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', form=form)


# ── Forgot password ──────────────────────────────────────────────────────
@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(
            email=form.email.data.strip().lower()
        ).first()
        if user:
            token  = secrets.token_urlsafe(32)
            reset  = PasswordReset(
                user_id    = user.id,
                token      = token,
                expires_at = datetime.utcnow() + timedelta(hours=2),
            )
            db.session.add(reset)
            db.session.commit()
            link = url_for('auth.reset_password', token=token, _external=True)
            send_email(
                user.email,
                '🔑 Muni University Arua — Password Reset',
                build_email(
                    'Password Reset Request',
                    f'<p>Dear <b>{user.full_name}</b>,</p>'
                    f'<p>Click below to reset your password. '
                    f'This link expires in <b>2 hours</b>.</p>',
                    'Reset Password', link,
                )
            )
        # Always show success (prevents email enumeration)
        flash('If that email is registered, a reset link has been sent.', 'info')
        return redirect(url_for('auth.login'))

    return render_template('auth/forgot_password.html', form=form)


# ── Reset password ────────────────────────────────────────────────────────
@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    reset = PasswordReset.query.filter_by(token=token).first()
    if not reset or not reset.is_valid:
        flash('This reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        reset.user.set_password(form.password.data)
        reset.used = True
        db.session.commit()
        audit(reset.user_id, 'PASSWORD_RESET')
        flash('Password reset successfully. Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/reset_password.html', form=form, token=token)
