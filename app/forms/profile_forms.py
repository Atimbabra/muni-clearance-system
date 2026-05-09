from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SelectField, TelField, SubmitField
from wtforms.validators import DataRequired, Length, EqualTo, Optional

PROGRAMS = [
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
