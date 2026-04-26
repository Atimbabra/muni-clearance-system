import re
from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SelectField,
                     TelField, SubmitField, BooleanField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                ValidationError, Regexp)

MUNI_EMAIL_RE = re.compile(r'^[\w.\-]+@muni\.ac\.ug$', re.IGNORECASE)

PROGRAMS = [
    ('', '-- Select Programme --'),
    ('Higher Education Certificate in Biological Sciences',    'Higher Education Certificate in Biological Sciences'),
    ('Higher Education Certificate in Biological Sciences', 'Higher Education Certificate in Biological Sciences'),
    ('Higher Education Certificate in Physical Sciences',        'Higher Education Certificate in Physical Sciences'),
    ('Bachelor of Science in Agriculture',           'BSc. Agriculture'),
    ('Bachelor of Science in Environmental and Natural Resources',             'BSc. Environmental and Natural Resources'),
    ('Bachelor of Science in Medical Laboratory',         'BSc. Medical Laboratory'),
    ('Bachelor of Science in Nursing',                     'BSc. Nursing'),
    ('Bachelor of Science (Biological)',      'BSc. (Biological)'),
    ('Bachelor of Science (Physical)',          'BSc. (Physical)'),
    ('Bachelor of Education (Agriculture)',                 'BSc. Education (Agriculture)'),
    ('Bachelor of Science in Chemistry',            'MSc. Chemistry'),
    ('Bachelor of Science in Mathematics',          'MSc. Mathematics'),
    ('Master of Science in Computer Science',       'MSc Computer Science'),
    ('Master of Public Health',                     'Master of Public Health'),
    ('Master of Science in Artificial Intelligence','MSc. Artificial Intelligence'),
    ('Master of Tourism and Hospitality Management','Master of Tourism and Hospitality Management'),
    ('Bachelor of Science in Education (Biological-Physical Education)','BSc. Education (Biological-Physical Education)'),
    ('Bachelor of Science in Education (Computer Studies)','BSc. Education (Computer Studies)'),
    ('Bachelor of Science in Education (Economics)','BSc. Education (Economics)'),
    ('Bachelor of Science in Education (Physical)','BSc. Education (Physical)'),
    ('Bachelor of Information Systems','Bachelor of Information Systems (BIS)'),
    ('Bachelor of Economics','Bachelor of Economics (BE)'),
    ('PGD in Education','PGD in Education'),
    ('Bachelor of Information Technology','Bachelor of Information Technology (BIT)'),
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
