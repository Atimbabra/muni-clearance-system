import re
from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SelectField,
                     TelField, SubmitField, BooleanField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                ValidationError, Regexp)

MUNI_EMAIL_RE = re.compile(r'^[\w.\-]+@muni\.ac\.ug$', re.IGNORECASE)

PROGRAMS = [
    ('', '-- Select Programme --'),
    ('Bachelor of Science in Computer Science',    'BSc Computer Science'),
    ('Bachelor of Science in Information Technology', 'BSc Information Technology'),
    ('Bachelor of Business Administration',        'BBA'),
    ('Bachelor of Arts in Education',              'BA Education'),
    ('Bachelor of Science in Biology',             'BSc Biology'),
    ('Bachelor of Science in Agriculture',         'BSc Agriculture'),
    ('Bachelor of Laws (LLB)',                     'Bachelor of Laws (LLB)'),
    ('Master of Science in Computer Science',      'MSc Computer Science'),
    ('Master of Business Administration',          'MBA'),
    ('Doctor of Philosophy (PhD)',                 'PhD'),
]

YEARS = [
    ('', '-- Select Year --'),
    ('2021/2022', '2021/2022'), ('2022/2023', '2022/2023'),
    ('2023/2024', '2023/2024'), ('2024/2025', '2024/2025'),
    ('2025/2026', '2025/2026'),
]


def muni_email(form, field):
    """Custom WTForms validator: email must end with @muni.ac.ug"""
    if not MUNI_EMAIL_RE.match(field.data or ''):
        raise ValidationError('Email must be a valid Muni University address ending in @muni.ac.ug')


class LoginForm(FlaskForm):
    email    = StringField('Email Address*',
                           validators=[DataRequired(), Email()])
    password = PasswordField('Password*',
                             validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit   = SubmitField('Sign In')


class RegisterForm(FlaskForm):
    student_no = StringField('Student Number*',
                             validators=[DataRequired(), Length(max=50)])
    full_name  = StringField('Full Name*',
                             validators=[DataRequired(), Length(min=3, max=120)])
    email      = StringField('MUNI Email Address*',
                             validators=[DataRequired(), Email(), muni_email])
    phone      = TelField('Phone Number')
    program    = SelectField('Programme of Study*',
                             choices=PROGRAMS, validators=[DataRequired()])
    acad_year  = SelectField('Academic Year*',
                             choices=YEARS,    validators=[DataRequired()])
    password   = PasswordField('Password*',
                               validators=[DataRequired(), Length(min=8)])
    confirm    = PasswordField('Confirm Password*',
                               validators=[DataRequired(),
                                           EqualTo('password', message='Passwords must match')])
    submit     = SubmitField('Create Account')

    def validate_email(self, field):
        from ..models.user import User
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError('That email address is already registered.')

    def validate_student_no(self, field):
        from ..models.user import User
        if User.query.filter_by(student_no=field.data.upper()).first():
            raise ValidationError('That student number is already registered.')


class ForgotPasswordForm(FlaskForm):
    email  = StringField('Email Address*',
                         validators=[DataRequired(), Email()])
    submit = SubmitField('Send Reset Link')


class ResetPasswordForm(FlaskForm):
    password = PasswordField('New Password*',
                             validators=[DataRequired(), Length(min=8)])
    confirm  = PasswordField('Confirm New Password*',
                             validators=[DataRequired(),
                                         EqualTo('password', message='Passwords must match')])
    submit   = SubmitField('Reset Password')
