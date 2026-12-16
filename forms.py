from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, Optional, Regexp

from services.device_service import DEVICE_TYPES, OPERATING_SYSTEMS

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=100)])
    email = EmailField(
        "Email",
        validators=[
            DataRequired(),
            Length(max=150),
            Regexp(EMAIL_PATTERN, message="Enter a valid email address."),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=8, max=128, message="Use at least 8 characters.")],
    )
    confirm = PasswordField(
        "Confirm password",
        validators=[DataRequired(), EqualTo("password", message="Passwords do not match.")],
    )
    privacy = BooleanField(
        "I agree to the Privacy Notice",
        validators=[DataRequired(message="Please accept the Privacy Notice to create an account.")],
    )
    submit = SubmitField("Create account")


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Log in")


class ForgotPasswordForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Length(max=150)])
    submit = SubmitField("Send reset link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField(
        "New password",
        validators=[DataRequired(), Length(min=8, max=128, message="Use at least 8 characters.")],
    )
    confirm = PasswordField(
        "Confirm new password", validators=[DataRequired(), EqualTo("password", message="Passwords do not match.")],
    )
    submit = SubmitField("Set new password")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    password = PasswordField(
        "New password",
        validators=[DataRequired(), Length(min=8, max=128, message="Use at least 8 characters.")],
    )
    confirm = PasswordField(
        "Confirm new password", validators=[DataRequired(), EqualTo("password", message="Passwords do not match.")],
    )
    submit = SubmitField("Change password")


class FeedbackForm(FlaskForm):
    rating = SelectField(
        "Star rating", choices=[(str(i), f"{i} stars") for i in range(1, 6)],
        validators=[DataRequired()],
    )
    comment = TextAreaField("Optional feedback", validators=[Optional(), Length(max=500)])
    submit = SubmitField("Send feedback")


class DeviceForm(FlaskForm):
    name = StringField("Device name", validators=[DataRequired(), Length(max=80)])
    device_type = SelectField("Type", choices=[(t, t) for t in DEVICE_TYPES])
    brand = StringField("Brand", validators=[Optional(), Length(max=60)])
    model = StringField("Model", validators=[Optional(), Length(max=80)])
    os = SelectField("Operating system", choices=[(o, o) for o in OPERATING_SYSTEMS])
    notes = TextAreaField(
        "Notes for a technician",
        validators=[Optional(), Length(max=300)],
    )
    is_default = BooleanField("Set as default device")
    submit = SubmitField("Save device")


# Admin controls. CSRF comes from FlaskForm; the hidden action values are checked
# again in the service, never trusted as a path, query or model name.

class AdminConfirmForm(FlaskForm):
    submit = SubmitField("Confirm")


class AdminFileForm(FlaskForm):
    content = TextAreaField("JSON content", validators=[DataRequired(), Length(max=200_000)])
    submit = SubmitField("Save file")
