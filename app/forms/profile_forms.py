from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SelectField, TelField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo, Optional

PROGRAMS = [
    ('Bachelor of Science in Computer Science',    'BSc Computer Science'),
    ('Bachelor of Science in Information Technology', 'BSc Information Technology'),
    ('Bachelor of Business Administration',        'BBA'),
    ('Bachelor of Arts in Education',              'BA Education'),
    ('Bachelor of Science in Biology',             'BSc Biology'),
    ('Bachelor of Science in Agriculture',         'BSc Agriculture'),
    ('Bachelor of Laws (LLB)',                     'LLB'),
    ('Master of Science in Computer Science',      'MSc Computer Science'),
    ('Master of Business Administration',          'MBA'),
    ('Doctor of Philosophy (PhD)',                 'PhD'),
]

YEARS = [
    ('2021/2022','2021/2022'),('2022/2023','2022/2023'),
    ('2023/2024','2023/2024'),('2024/2025','2024/2025'),
    ('2025/2026','2025/2026'),
]


class ProfileForm(FlaskForm):
    full_name = StringField('Full Name',
                            validators=[DataRequired(), Length(min=3, max=120)])
    phone     = TelField('Phone Number', validators=[Optional()])
    program   = SelectField('Programme', choices=PROGRAMS, validators=[Optional()])
    acad_year = SelectField('Academic Year', choices=YEARS, validators=[Optional()])
    avatar    = FileField('Profile Photo',
                          validators=[Optional(),
                                      FileAllowed(['jpg','jpeg','png'],
                                                  'Images only (jpg, png)')])
    submit    = SubmitField('Save Changes')


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password*',
                                     validators=[DataRequired()])
    new_password     = PasswordField('New Password*',
                                     validators=[DataRequired(), Length(min=8)])
    confirm          = PasswordField('Confirm New Password*',
                                     validators=[DataRequired(),
                                                 EqualTo('new_password',
                                                         message='Passwords must match')])
    submit           = SubmitField('Update Password')
