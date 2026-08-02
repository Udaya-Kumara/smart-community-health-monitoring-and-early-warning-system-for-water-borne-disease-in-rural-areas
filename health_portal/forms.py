"""Flask-WTF forms — provide CSRF protection and server-side validation."""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, IntegerField
from wtforms.validators import DataRequired, Length, Email, Optional, EqualTo, NumberRange


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=50)])
    password = PasswordField("Password", validators=[DataRequired()])


class UserCreateForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=100)])
    username = StringField("Username", validators=[DataRequired(), Length(min=3, max=50)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password", validators=[DataRequired(), EqualTo("password", message="Passwords must match")]
    )
    role_id = SelectField("Role", coerce=int, validators=[DataRequired()])
    district_id = SelectField("District", coerce=int, validators=[Optional()])
    village_id = SelectField("Village", coerce=int, validators=[Optional()])
    phone = StringField("Phone", validators=[Optional(), Length(min=10, max=15)])


class UserEditForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    role_id = SelectField("Role", coerce=int, validators=[DataRequired()])
    district_id = SelectField("District", coerce=int, validators=[Optional()])
    village_id = SelectField("Village", coerce=int, validators=[Optional()])
    phone = StringField("Phone", validators=[Optional(), Length(min=10, max=15)])


class ResetPasswordForm(FlaskForm):
    new_password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password", validators=[DataRequired(), EqualTo("new_password", message="Passwords must match")]
    )


class DiseaseRecordForm(FlaskForm):
    disease_id = SelectField("Disease", coerce=int, validators=[DataRequired()])
    village_id = SelectField("Village", coerce=int, validators=[DataRequired()])
    patient_name = StringField("Patient Name", validators=[DataRequired(), Length(min=2, max=100)])
    patient_age = IntegerField(
        "Age", validators=[DataRequired(message="Age is required"),
                            NumberRange(min=0, max=120, message="Age must be between 0 and 120")]
    )
    patient_gender = SelectField(
        "Gender", choices=[("Male", "Male"), ("Female", "Female"), ("Other", "Other")], validators=[DataRequired()]
    )
    case_status = SelectField(
        "Status",
        choices=[("Suspected", "Suspected"), ("Confirmed", "Confirmed"),
                 ("Recovered", "Recovered"), ("Deceased", "Deceased")],
        validators=[DataRequired()],
    )
    case_date = StringField("Case Date", validators=[DataRequired()])
    remarks = StringField("Remarks", validators=[Optional(), Length(max=500)])
