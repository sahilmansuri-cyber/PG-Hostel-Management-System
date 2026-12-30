from datetime import date, datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash

from extensions import db


class RoleMixin(UserMixin):
    """Give Flask-Login unique ids for multiple user tables."""

    role = "user"

    def get_id(self):
        return f"{self.role}:{self.id}"


class Admin(RoleMixin, db.Model):
    __tablename__ = "admin"

    role = "admin"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Hostel(db.Model):
    __tablename__ = "hostel"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(80), nullable=False, index=True)
    owner_name = db.Column(db.String(120), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    rooms = db.relationship("Room", backref="hostel", cascade="all, delete-orphan")


class Room(db.Model):
    __tablename__ = "room"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostel.id"), nullable=False)
    room_number = db.Column(db.String(30), nullable=False, unique=True, index=True)
    floor = db.Column(db.String(20), nullable=False)
    room_type = db.Column(db.String(50), nullable=False)
    ac_type = db.Column(db.String(20), nullable=False, default="Non-AC")
    capacity = db.Column(db.Integer, nullable=False)
    rent = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Vacant")
    tenants = db.relationship("Tenant", backref="room")
    bookings = db.relationship("Booking", backref="room", cascade="all, delete-orphan")

    @property
    def occupied_count(self):
        return Tenant.query.filter_by(room_id=self.id, is_active=True).count()

    @property
    def has_capacity(self):
        return self.occupied_count < self.capacity


class Tenant(RoleMixin, db.Model):
    __tablename__ = "tenant"

    role = "tenant"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    mobile = db.Column(db.String(20), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    aadhaar_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    gender = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    joining_date = db.Column(db.Date, default=date.today)
    photo = db.Column(db.String(255))
    room_id = db.Column(db.Integer, db.ForeignKey("room.id"))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    bookings = db.relationship("Booking", backref="tenant", cascade="all, delete-orphan")
    payments = db.relationship("Payment", backref="tenant", cascade="all, delete-orphan")
    complaints = db.relationship("Complaint", backref="tenant", cascade="all, delete-orphan")


class Staff(db.Model):
    __tablename__ = "staff"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    mobile = db.Column(db.String(20), unique=True, nullable=False)
    role = db.Column(db.String(80), nullable=False)
    salary = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    joined_on = db.Column(db.Date, default=date.today)


class Booking(db.Model):
    __tablename__ = "booking"

    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey("tenant.id"), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey("room.id"), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Pending")
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    allocated_on = db.Column(db.DateTime)
    remarks = db.Column(db.String(255))


class Payment(db.Model):
    __tablename__ = "payment"

    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey("tenant.id"), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey("room.id"))
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    month = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Pending")
    payment_date = db.Column(db.DateTime)
    receipt_number = db.Column(db.String(40), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Complaint(db.Model):
    __tablename__ = "complaint"

    id = db.Column(db.Integer, primary_key=True)
    tenant_id = db.Column(db.Integer, db.ForeignKey("tenant.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(255))
    status = db.Column(db.String(30), nullable=False, default="Pending")
    resolution = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)


class Notice(db.Model):
    __tablename__ = "notice"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    audience = db.Column(db.String(30), nullable=False, default="All")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def seed_data():
    """Insert beginner-friendly demo records if the database is empty."""
    if Admin.query.first():
        return

    admin = Admin(
        name="System Admin",
        email="admin@pg.com",
        password_hash=generate_password_hash("admin123"),
    )
    hostel = Hostel(
        name="Sunrise PG",
        address="12 Lake View Road",
        city="Bengaluru",
        owner_name="Priya Sharma",
        contact_number="9876543210",
    )
    db.session.add_all([admin, hostel])
    db.session.flush()

    room_101 = Room(
        hostel_id=hostel.id,
        room_number="101",
        floor="1",
        room_type="Double Sharing",
        ac_type="AC",
        capacity=2,
        rent=8500,
        status="Vacant",
    )
    room_102 = Room(
        hostel_id=hostel.id,
        room_number="102",
        floor="1",
        room_type="Triple Sharing",
        ac_type="Non-AC",
        capacity=3,
        rent=6500,
        status="Vacant",
    )
    tenant = Tenant(
        name="Aarav Mehta",
        mobile="9000011111",
        email="tenant@pg.com",
        password_hash=generate_password_hash("tenant123"),
        aadhaar_number="123412341234",
        gender="Male",
        address="Indiranagar, Bengaluru",
        joining_date=date.today(),
    )
    staff = Staff(name="Ramesh Kumar", mobile="9000022222", role="Caretaker", salary=18000)
    notice = Notice(title="Welcome", message="Rent is due by the 5th of every month.", audience="All")

    db.session.add_all([room_101, room_102, tenant, staff, notice])
    db.session.commit()