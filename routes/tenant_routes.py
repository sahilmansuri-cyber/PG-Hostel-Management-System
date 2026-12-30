from datetime import datetime
from io import BytesIO

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename

from extensions import db
from models import Booking, Complaint, Notice, Payment, Room

tenant_bp = Blueprint("tenant", __name__)
ALLOWED_IMAGES = {"png", "jpg", "jpeg", "gif", "webp"}


def tenant_required(view):
    """Protect tenant-only views."""
    @login_required
    def wrapped(*args, **kwargs):
        if getattr(current_user, "role", None) != "tenant":
            flash("Tenant access required.", "danger")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


@tenant_bp.route("/dashboard")
@tenant_required
def dashboard():
    return render_template(
        "tenant/dashboard.html",
        booking=Booking.query.filter_by(tenant_id=current_user.id).order_by(Booking.id.desc()).first(),
        payments=Payment.query.filter_by(tenant_id=current_user.id).order_by(Payment.id.desc()).limit(5).all(),
        complaints=Complaint.query.filter_by(tenant_id=current_user.id).order_by(Complaint.id.desc()).limit(5).all(),
    )


@tenant_bp.route("/profile", methods=["GET", "POST"])
@tenant_required
def profile():
    """Allow tenants to maintain their profile."""
    if request.method == "POST":
        current_user.name = request.form["name"]
        current_user.mobile = request.form["mobile"]
        current_user.gender = request.form["gender"]
        current_user.address = request.form["address"]
        if request.form.get("password"):
            current_user.password_hash = generate_password_hash(request.form["password"])
        if request.files.get("photo") and request.files["photo"].filename:
            file = request.files["photo"]
            if not allowed_image(file.filename):
                flash("Only image uploads are allowed.", "danger")
                return redirect(url_for("tenant.profile"))
            filename = secure_filename(file.filename)
            file.save(f"{current_app.config['UPLOAD_FOLDER']}/tenants/{filename}")
            current_user.photo = filename
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("tenant.profile"))
    return render_template("tenant/profile.html")


@tenant_bp.route("/rooms")
@tenant_required
def rooms():
    return render_template("tenant/rooms.html", rooms=Room.query.filter_by(status="Vacant").all())


@tenant_bp.route("/book-room/<int:room_id>", methods=["POST"])
@tenant_required
def book_room(room_id):
    """Create a room booking only when capacity is available."""
    room = Room.query.get_or_404(room_id)
    if not room.has_capacity:
        flash("This room is already full.", "danger")
    elif Booking.query.filter_by(tenant_id=current_user.id, status="Pending").first():
        flash("You already have a pending booking.", "warning")
    else:
        db.session.add(Booking(tenant_id=current_user.id, room_id=room.id))
        db.session.commit()
        flash("Booking request submitted.", "success")
    return redirect(url_for("tenant.booking_status"))


@tenant_bp.route("/booking-status")
@tenant_required
def booking_status():
    return render_template("tenant/booking_status.html", bookings=Booking.query.filter_by(tenant_id=current_user.id).order_by(Booking.id.desc()).all())


@tenant_bp.route("/payments")
@tenant_required
def payments():
    return render_template("tenant/payments.html", payments=Payment.query.filter_by(tenant_id=current_user.id).order_by(Payment.id.desc()).all())


@tenant_bp.route("/payments/<int:payment_id>/pay", methods=["POST"])
@tenant_required
def pay(payment_id):
    """Simulate a payment gateway success response."""
    payment = Payment.query.filter_by(id=payment_id, tenant_id=current_user.id).first_or_404()
    payment.status = "Paid"
    payment.payment_date = datetime.utcnow()
    payment.receipt_number = f"RCPT-{payment.id:05d}"
    db.session.commit()
    flash("Dummy payment completed.", "success")
    return redirect(url_for("tenant.payments"))


@tenant_bp.route("/payments/<int:payment_id>/receipt")
@tenant_required
def receipt(payment_id):
    """Generate a rent receipt as a PDF."""
    payment = Payment.query.filter_by(id=payment_id, tenant_id=current_user.id).first_or_404()
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(70, 770, "Rent Receipt")
    pdf.setFont("Helvetica", 11)
    lines = [
        f"Receipt No: {payment.receipt_number or 'Pending'}",
        f"Tenant: {payment.tenant.name}",
        f"Room: {payment.tenant.room.room_number if payment.tenant.room else '-'}",
        f"Month: {payment.month}",
        f"Amount: Rs. {payment.amount}",
        f"Status: {payment.status}",
        f"Paid On: {payment.payment_date.strftime('%d-%m-%Y') if payment.payment_date else '-'}",
    ]
    y = 720
    for line in lines:
        pdf.drawString(70, y, line)
        y -= 28
    pdf.save()
    stream.seek(0)
    return send_file(stream, as_attachment=True, download_name=f"receipt_{payment.id}.pdf")


@tenant_bp.route("/complaints", methods=["GET", "POST"])
@tenant_required
def complaints():
    if request.method == "POST":
        filename = None
        if request.files.get("image") and request.files["image"].filename:
            file = request.files["image"]
            if not allowed_image(file.filename):
                flash("Only image uploads are allowed.", "danger")
                return redirect(url_for("tenant.complaints"))
            filename = secure_filename(file.filename)
            file.save(f"{current_app.config['UPLOAD_FOLDER']}/complaints/{filename}")
        db.session.add(Complaint(
            tenant_id=current_user.id,
            title=request.form["title"],
            description=request.form["description"],
            image=filename,
        ))
        db.session.commit()
        flash("Complaint submitted.", "success")
        return redirect(url_for("tenant.complaints"))
    return render_template("tenant/complaints.html", complaints=Complaint.query.filter_by(tenant_id=current_user.id).order_by(Complaint.id.desc()).all())


@tenant_bp.route("/notices")
@tenant_required
def notices():
    return render_template("tenant/notices.html", notices=Notice.query.order_by(Notice.id.desc()).all())


def allowed_image(filename):
    """Validate uploaded image extensions."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGES
