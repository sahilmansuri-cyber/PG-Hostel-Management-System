from datetime import datetime
from io import BytesIO

from flask import Blueprint, current_app, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename

from extensions import db
from models import Booking, Complaint, Hostel, Notice, Payment, Room, Staff, Tenant

admin_bp = Blueprint("admin", __name__)
ALLOWED_IMAGES = {"png", "jpg", "jpeg", "gif", "webp"}


def admin_required(view):
    """Protect admin-only views."""
    @login_required
    def wrapped(*args, **kwargs):
        if getattr(current_user, "role", None) != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Show admin dashboard metrics and chart data."""
    total_rooms = Room.query.count()
    occupied_rooms = Room.query.filter_by(status="Occupied").count()
    monthly_revenue = db.session.query(db.func.coalesce(db.func.sum(Payment.amount), 0)).filter(Payment.status == "Paid").scalar()
    stats = {
        "total_rooms": total_rooms,
        "occupied_rooms": occupied_rooms,
        "vacant_rooms": total_rooms - occupied_rooms,
        "total_tenants": Tenant.query.count(),
        "pending_complaints": Complaint.query.filter(Complaint.status != "Resolved").count(),
        "monthly_revenue": monthly_revenue,
    }
    payment_labels = ["Paid", "Pending"]
    payment_values = [Payment.query.filter_by(status="Paid").count(), Payment.query.filter_by(status="Pending").count()]
    return render_template("admin/dashboard.html", stats=stats, payment_labels=payment_labels, payment_values=payment_values)


@admin_bp.route("/hostels")
@admin_required
def hostels():
    return render_template("admin/hostels.html", hostels=Hostel.query.order_by(Hostel.id.desc()).all())


@admin_bp.route("/hostels/add", methods=["POST"])
@admin_required
def add_hostel():
    hostel = Hostel(
        name=request.form["name"],
        address=request.form["address"],
        city=request.form["city"],
        owner_name=request.form["owner_name"],
        contact_number=request.form["contact_number"],
    )
    db.session.add(hostel)
    db.session.commit()
    flash("PG added successfully.", "success")
    return redirect(url_for("admin.hostels"))


@admin_bp.route("/hostels/<int:hostel_id>/edit", methods=["POST"])
@admin_required
def edit_hostel(hostel_id):
    hostel = Hostel.query.get_or_404(hostel_id)
    for field in ["name", "address", "city", "owner_name", "contact_number"]:
        setattr(hostel, field, request.form[field])
    db.session.commit()
    flash("PG updated successfully.", "success")
    return redirect(url_for("admin.hostels"))


@admin_bp.route("/hostels/<int:hostel_id>/delete", methods=["POST"])
@admin_required
def delete_hostel(hostel_id):
    db.session.delete(Hostel.query.get_or_404(hostel_id))
    db.session.commit()
    flash("PG deleted successfully.", "success")
    return redirect(url_for("admin.hostels"))


@admin_bp.route("/rooms")
@admin_required
def rooms():
    return render_template("admin/rooms.html", rooms=Room.query.all(), hostels=Hostel.query.all())


@admin_bp.route("/rooms/save", methods=["POST"])
@admin_required
def save_room():
    room = Room.query.get(request.form.get("id")) if request.form.get("id") else Room()
    room.hostel_id = request.form["hostel_id"]
    room.room_number = request.form["room_number"]
    room.floor = request.form["floor"]
    room.room_type = request.form["room_type"]
    room.ac_type = request.form["ac_type"]
    room.capacity = request.form["capacity"]
    room.rent = request.form["rent"]
    room.status = request.form["status"]
    db.session.add(room)
    db.session.commit()
    flash("Room saved successfully.", "success")
    return redirect(url_for("admin.rooms"))


@admin_bp.route("/rooms/<int:room_id>/delete", methods=["POST"])
@admin_required
def delete_room(room_id):
    db.session.delete(Room.query.get_or_404(room_id))
    db.session.commit()
    flash("Room deleted successfully.", "success")
    return redirect(url_for("admin.rooms"))


@admin_bp.route("/tenants")
@admin_required
def tenants():
    q = request.args.get("q", "")
    query = Tenant.query
    if q:
        query = query.outerjoin(Room).filter(
            (Tenant.name.ilike(f"%{q}%")) | (Tenant.mobile.ilike(f"%{q}%")) |
            (Tenant.aadhaar_number.ilike(f"%{q}%")) | (Room.room_number.ilike(f"%{q}%"))
        )
    return render_template("admin/tenants.html", tenants=query.all(), rooms=Room.query.all(), q=q)


@admin_bp.route("/tenants/save", methods=["POST"])
@admin_required
def save_tenant():
    tenant = Tenant.query.get(request.form.get("id")) if request.form.get("id") else Tenant(password_hash=generate_password_hash("tenant123"))
    tenant.name = request.form["name"]
    tenant.mobile = request.form["mobile"]
    tenant.email = request.form["email"]
    tenant.aadhaar_number = request.form["aadhaar_number"]
    tenant.gender = request.form["gender"]
    tenant.address = request.form["address"]
    tenant.room_id = request.form.get("room_id") or None
    if request.files.get("photo") and request.files["photo"].filename:
        file = request.files["photo"]
        if not allowed_image(file.filename):
            flash("Only image uploads are allowed.", "danger")
            return redirect(url_for("admin.tenants"))
        filename = secure_filename(file.filename)
        file.save(f"{current_app.config['UPLOAD_FOLDER']}/tenants/{filename}")
        tenant.photo = filename
    db.session.add(tenant)
    db.session.commit()
    update_room_statuses()
    flash("Tenant saved successfully.", "success")
    return redirect(url_for("admin.tenants"))


@admin_bp.route("/tenants/<int:tenant_id>/delete", methods=["POST"])
@admin_required
def delete_tenant(tenant_id):
    db.session.delete(Tenant.query.get_or_404(tenant_id))
    db.session.commit()
    update_room_statuses()
    flash("Tenant deleted successfully.", "success")
    return redirect(url_for("admin.tenants"))


@admin_bp.route("/staff", methods=["GET", "POST"])
@admin_required
def staff():
    if request.method == "POST":
        staff_member = Staff(name=request.form["name"], mobile=request.form["mobile"], role=request.form["role"], salary=request.form["salary"])
        db.session.add(staff_member)
        db.session.commit()
        flash("Staff member added.", "success")
        return redirect(url_for("admin.staff"))
    return render_template("admin/staff.html", staff=Staff.query.all())


@admin_bp.route("/bookings")
@admin_required
def bookings():
    return render_template("admin/bookings.html", bookings=Booking.query.order_by(Booking.id.desc()).all())


@admin_bp.route("/bookings/<int:booking_id>/<status>", methods=["POST"])
@admin_required
def update_booking(booking_id, status):
    booking = Booking.query.get_or_404(booking_id)
    if status == "Approved" and not booking.room.has_capacity:
        flash("Cannot approve. Room capacity is full.", "danger")
        return redirect(url_for("admin.bookings"))
    booking.status = status
    if status == "Approved":
        booking.allocated_on = datetime.utcnow()
        booking.tenant.room_id = booking.room_id
    db.session.commit()
    update_room_statuses()
    flash(f"Booking {status.lower()}.", "success")
    return redirect(url_for("admin.bookings"))


@admin_bp.route("/payments", methods=["GET", "POST"])
@admin_required
def payments():
    if request.method == "POST":
        month = request.form["month"]
        count = 0
        for tenant in Tenant.query.filter(Tenant.room_id.isnot(None)).all():
            exists = Payment.query.filter_by(tenant_id=tenant.id, month=month).first()
            if not exists:
                db.session.add(Payment(tenant_id=tenant.id, room_id=tenant.room_id, amount=tenant.room.rent, month=month))
                count += 1
        db.session.commit()
        flash(f"Generated {count} rent records.", "success")
        return redirect(url_for("admin.payments"))
    status = request.args.get("status", "")
    query = Payment.query
    if status:
        query = query.filter_by(status=status)
    return render_template("admin/payments.html", payments=query.order_by(Payment.id.desc()).all(), status=status)


@admin_bp.route("/complaints", methods=["GET", "POST"])
@admin_required
def complaints():
    if request.method == "POST":
        complaint = Complaint.query.get_or_404(request.form["id"])
        complaint.status = request.form["status"]
        complaint.resolution = request.form.get("resolution")
        if complaint.status == "Resolved":
            complaint.resolved_at = datetime.utcnow()
        db.session.commit()
        flash("Complaint updated.", "success")
        return redirect(url_for("admin.complaints"))
    return render_template("admin/complaints.html", complaints=Complaint.query.order_by(Complaint.id.desc()).all())


@admin_bp.route("/notices", methods=["GET", "POST"])
@admin_required
def notices():
    if request.method == "POST":
        notice = Notice.query.get(request.form.get("id")) if request.form.get("id") else Notice()
        notice.title = request.form["title"]
        notice.message = request.form["message"]
        notice.audience = request.form["audience"]
        db.session.add(notice)
        db.session.commit()
        flash("Notice saved.", "success")
        return redirect(url_for("admin.notices"))
    return render_template("admin/notices.html", notices=Notice.query.order_by(Notice.id.desc()).all())


@admin_bp.route("/notices/<int:notice_id>/delete", methods=["POST"])
@admin_required
def delete_notice(notice_id):
    db.session.delete(Notice.query.get_or_404(notice_id))
    db.session.commit()
    flash("Notice deleted.", "success")
    return redirect(url_for("admin.notices"))


@admin_bp.route("/reports")
@admin_required
def reports():
    return render_template("admin/reports.html")


@admin_bp.route("/reports/<kind>.<fmt>")
@admin_required
def export_report(kind, fmt):
    rows = report_rows(kind)
    headers = rows[0] if rows else []
    data = rows[1:] if rows else []
    if fmt == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = kind.title()
        ws.append(headers)
        for row in data:
            ws.append(row)
        stream = BytesIO()
        wb.save(stream)
        stream.seek(0)
        return send_file(stream, as_attachment=True, download_name=f"{kind}_report.xlsx")
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=A4)
    y = 800
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(40, y, f"{kind.title()} Report")
    pdf.setFont("Helvetica", 9)
    for row in rows[:35]:
        y -= 22
        pdf.drawString(40, y, " | ".join(str(item) for item in row))
    pdf.save()
    stream.seek(0)
    return send_file(stream, as_attachment=True, download_name=f"{kind}_report.pdf")


def report_rows(kind):
    """Build simple tabular report data for PDF and Excel exports."""
    if kind == "occupancy":
        return [["Room", "Capacity", "Occupied", "Status"]] + [[r.room_number, r.capacity, r.occupied_count, r.status] for r in Room.query.all()]
    if kind == "revenue":
        return [["Month", "Paid Amount"]] + list(db.session.query(Payment.month, db.func.sum(Payment.amount)).filter_by(status="Paid").group_by(Payment.month).all())
    if kind == "pending":
        return [["Tenant", "Month", "Amount"]] + [[p.tenant.name, p.month, p.amount] for p in Payment.query.filter_by(status="Pending").all()]
    return [["Tenant", "Title", "Status"]] + [[c.tenant.name, c.title, c.status] for c in Complaint.query.all()]


def update_room_statuses():
    """Refresh room occupancy labels after booking or tenant changes."""
    for room in Room.query.all():
        room.status = "Occupied" if room.occupied_count >= room.capacity else "Vacant"
    db.session.commit()


def allowed_image(filename):
    """Validate uploaded image extensions."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGES
