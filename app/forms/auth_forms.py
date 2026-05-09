import re
from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SelectField,
                     TelField, SubmitField, BooleanField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                ValidationError, Regexp)

MUNI_EMAIL_RE = re.compile(r'^[\w.\-]+@muni\.ac\.ug$', re.IGNORECASE)

PROGRAMS = [
    ('', '-- Select Programme --'),
    ('Higher Education Certificate in Biological Sciences', 'Higher Education Certificate in Biological Sciences'),
    ('Higher Education Certificate in Humanities', 'Higher Education Certificate in Humanities'),
    ('Higher Education Certificate in Physical Sciences', 'Higher Education Certificate in Physical Sciences'),
    ('BSc. Agriculture', 'BSc. Agriculture'),
    ('BSc. Environmental and Natural Resources', 'BSc. Environmental and Natural Resources'),
    ('BSc. Medical Laboratory', 'BSc. Medical Laboratory'),
    ('BSc. Nursing', 'BSc. Nursing'),
    ('BSc. (Biological)', 'BSc. (Biological)'),
    ('BSc. (Physical)', 'BSc. (Physical)'),
    ('BSc. Education (Agriculture)', 'BSc. Education (Agriculture)'),
    ('BSc. Education (Biological-Physical Education)', 'BSc. Education (Biological-Physical Education)'),
    ('BSc. Education (Computer Studies)', 'BSc. Education (Computer Studies)'),
    ('BSc. Education (Economics)', 'BSc. Education (Economics)'),
    ('BSc. Education (Physical)', 'BSc. Education (Physical)'),
    ('BSc. Education (Physical Education)', 'BSc. Education (Physical Education)'),
    ('Bachelor of Business Administration and Management', 'Bachelor of Business Administration and Management'),
    ('Bachelor of Economics', 'Bachelor of Economics'),
    ('Bachelor of Information Systems', 'Bachelor of Information Systems'),
    ('Bachelor of Information Technology', 'Bachelor of Information Technology'),
    ('Bachelor of Procurement and Supply Chain Management', 'Bachelor of Procurement and Supply Chain Management'),
    ('Bachelor of Early Childhood Care and Education', 'Bachelor of Early Childhood Care and Education'),
    ('Bachelor of Education (Secondary)', 'Bachelor of Education (Secondary)'),
    ('Bachelor of Education Primary (Arts)', 'Bachelor of Education Primary (Arts)'),
    ('Bachelor of Education Primary (Sciences)', 'Bachelor of Education Primary (Sciences)'),
    ('PGD in Education', 'PGD in Education'),
    ('PGD in Financial Management', 'PGD in Financial Management'),
    ('PGD in Human Resource Management', 'PGD in Human Resource Management'),
    ('Master of Business Administration', 'Master of Business Administration'),
    ('Master of Education (Education Planning and Management)', 'Master of Education (Education Planning and Management)'),
    ('Master of Public Health', 'Master of Public Health'),
    ('Master of Tourism and Hospitality Management', 'Master of Tourism and Hospitality Management'),
    ('MSc. Artificial Intelligence', 'MSc. Artificial Intelligence'),
    ('MSc. Biodiversity Conservation', 'MSc. Biodiversity Conservation'),
    ('MSc. Chemistry', 'MSc. Chemistry'),
    ('MSc. Climate Change and Disaster Risk Management', 'MSc. Climate Change and Disaster Risk Management'),
    ('MSc. Computer Science', 'MSc. Computer Science'),
    ('MSc. Mathematics', 'MSc. Mathematics'),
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
