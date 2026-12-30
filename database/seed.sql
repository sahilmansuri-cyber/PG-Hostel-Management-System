USE pg_hostel_management;

INSERT INTO admin (name, email, password_hash)
VALUES ('System Admin', 'admin@pg.com', 'scrypt:32768:8:1$change-via-app$demo-hash-created-by-flask-seeder');

INSERT INTO hostel (name, address, city, owner_name, contact_number)
VALUES ('Sunrise PG', '12 Lake View Road', 'Bengaluru', 'Priya Sharma', '9876543210');

INSERT INTO room (hostel_id, room_number, floor, room_type, ac_type, capacity, rent, status)
VALUES
(1, '101', '1', 'Double Sharing', 'AC', 2, 8500.00, 'Vacant'),
(1, '102', '1', 'Triple Sharing', 'Non-AC', 3, 6500.00, 'Vacant');

INSERT INTO notice (title, message, audience)
VALUES ('Welcome', 'Rent is due by the 5th of every month.', 'All');

