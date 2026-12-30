from flask import Blueprint, flash, redirect, render_template, request, url_for, current_app
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash
from flask_mail import Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature

from extensions import db, mail
from models import Admin, Tenant

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    """Redirect users to the correct dashboard."""
    if current_user.is_authenticated:
        if current_user.role == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("tenant.dashboard"))

    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate admin or tenant credentials."""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "tenant").strip().lower()

        if not email or not password:
            flash("Please enter email and password.", "warning")
            return render_template("auth/login.html")

        if role not in ("admin", "tenant"):
            flash("Invalid login role.", "danger")
            return render_template("auth/login.html")

        if role == "admin":
            user = Admin.query.filter_by(email=email).first()
        else:
            user = Tenant.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user, fresh=True)
            flash("Login successful.", "success")

            if role == "admin":
                return redirect(url_for("admin.dashboard"))

            return redirect(url_for("tenant.dashboard"))

        flash("Invalid email, password, or role.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new tenant account."""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        mobile = request.form.get("mobile", "").strip()
        aadhaar = request.form.get("aadhaar_number", "").strip()
        gender = request.form.get("gender", "Other")
        address = request.form.get("address", "").strip()
        password = request.form.get("password", "")

        if not all([name, email, mobile, aadhaar, address, password]):
            flash("Please fill in all required fields.", "warning")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters long.", "warning")
            return redirect(url_for("auth.register"))

        existing_tenant = Tenant.query.filter(
            (Tenant.email == email)
            | (Tenant.mobile == mobile)
            | (Tenant.aadhaar_number == aadhaar)
        ).first()

        if existing_tenant:
            flash(
                "Tenant with same email, mobile, or Aadhaar already exists.",
                "danger"
            )
            return redirect(url_for("auth.register"))

        tenant = Tenant(
            name=name,
            mobile=mobile,
            email=email,
            aadhaar_number=aadhaar,
            gender=gender,
            address=address,
            password_hash=generate_password_hash(password),
        )

        db.session.add(tenant)
        db.session.commit()

        flash("Registration complete. Please login.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")



@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    """Send a password reset link to the registered email."""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        user = Admin.query.filter_by(email=email).first()

        if not user:
            user = Tenant.query.filter_by(email=email).first()

        if user:
            serializer = URLSafeTimedSerializer(
                current_app.config["SECRET_KEY"]
            )

            token = serializer.dumps(
                email,
                salt="password-reset-salt"
            )

            reset_url = url_for(
                "auth.reset_password",
                token=token,
                _external=True
            )

            msg = Message(
                subject="PG Hostel Management - Password Reset",
                recipients=[email]
            )

            msg.body = f"""
Hello,

You requested a password reset.

Click the link below to reset your password:

{reset_url}

This link expires in 15 minutes.

If you did not request this, please ignore this email.
"""

            mail.send(msg)

        flash(
            "If this email is registered, a password reset link has been sent.",
            "info"
        )

        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    """Reset password using a time-limited token."""

    serializer = URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"]
    )

    try:
        email = serializer.loads(
            token,
            salt="password-reset-salt",
            max_age=900
        )

    except SignatureExpired:
        flash("Reset link has expired. Please request a new one.", "danger")
        return redirect(url_for("auth.forgot_password"))

    except BadSignature:
        flash("Invalid reset link.", "danger")
        return redirect(url_for("auth.forgot_password"))

    user = Admin.query.filter_by(email=email).first()

    if not user:
        user = Tenant.query.filter_by(email=email).first()

    if not user:
        flash("User account not found.", "danger")
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")

        elif password != confirm_password:
            flash("Passwords do not match.", "danger")

        else:
            user.password_hash = generate_password_hash(password)
            db.session.commit()

            flash("Password reset successful. Please login.", "success")
            return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html")


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    """Allow logged-in admin or tenant to change password."""

    if request.method == "POST":
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not check_password_hash(
            current_user.password_hash, current_password
        ):
            flash("Current password is incorrect.", "danger")

        elif len(new_password) < 8:
            flash("New password must be at least 8 characters.", "warning")

        elif new_password != confirm_password:
            flash("New passwords do not match.", "danger")

        elif current_password == new_password:
            flash("New password must be different from current password.", "warning")

        else:
            current_user.password_hash = generate_password_hash(new_password)
            db.session.commit()

            flash("Password changed successfully.", "success")
            return redirect(url_for("auth.index"))

    return render_template("auth/change_password.html")

@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """End the current login session."""

    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
