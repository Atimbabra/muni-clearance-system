from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SelectField,
                     TelField, TextAreaField, SubmitField)
from wtforms.validators import DataRequired, Email, Length, Optional, ValidationError

DEPARTMENTS = [
    ('library', 'Library'),
    ('finance', 'Finance & Accounts'),
    ('faculty', 'Faculty / Department'),
]

AUDIENCES = [
    ('all',      'All Students'),
    ('cleared',  'Cleared Students Only'),
    ('pending',  'Pending Students Only'),
    ('specific', 'Specific Email(s)'),
]


class CreateStaffForm(FlaskForm):
    full_name  = StringField('Full Name*',
                             validators=[DataRequired(), Length(min=3, max=120)])
    email      = StringField('Email Address*',
                             validators=[DataRequired(), Email()])
    phone      = TelField('Phone Number', validators=[Optional()])
    department = SelectField('Department*',
                             choices=DEPARTMENTS, validators=[DataRequired()])
    position   = StringField('Role / Position',
                             validators=[DataRequired(), Length(max=80)])
    password   = PasswordField('Temporary Password*',
                               validators=[DataRequired(), Length(min=8)])
    submit     = SubmitField('Create Staff Account')

    def validate_email(self, field):
        from ..models.user import User
        if User.query.filter_by(email=field.data.lower()).first():
            raise ValidationError('That email is already registered.')


class BulkEmailForm(FlaskForm):
    audience = SelectField('Send To', choices=AUDIENCES,
                           validators=[DataRequired()])
    emails   = StringField('Specific Emails (comma-separated)',
                           validators=[Optional()])
    subject  = StringField('Subject', validators=[DataRequired(), Length(max=200)])
    body     = TextAreaField('Message Body', validators=[DataRequired()])
    submit   = SubmitField('Send Email')


class StaffActionForm(FlaskForm):
    """Used for approve/reject remarks in staff review."""
    remark = TextAreaField('Remark (required for rejection)', validators=[Optional()])
    submit = SubmitField('Submit')
