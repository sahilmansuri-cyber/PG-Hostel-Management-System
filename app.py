import os

from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix

from dotenv import load_dotenv

load_dotenv()

from config import Config
from extensions import csrf, db, login_manager, mail
from models import Admin, Tenant, seed_data

def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    app.wsgi_app = ProxyFix(
        app.wsgi_app,
        x_for=1,
        x_proto=1,
        x_host=1
    )

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(
        os.path.join(app.config["UPLOAD_FOLDER"], "tenants"),
        exist_ok=True
    )
    os.makedirs(
        os.path.join(app.config["UPLOAD_FOLDER"], "complaints"),
        exist_ok=True
    )

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from routes.admin_routes import admin_bp
    from routes.auth_routes import auth_bp
    from routes.tenant_routes import tenant_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(tenant_bp, url_prefix="/tenant")

    @login_manager.user_loader
    def load_user(user_id):
        """Load admin or tenant from session ID."""
        role, _, raw_id = user_id.partition(":")

        if role == "admin":
            return db.session.get(Admin, int(raw_id))

        if role == "tenant":
            return db.session.get(Tenant, int(raw_id))

        return None

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500
    
    @app.cli.command("init-db")
    def init_db():
        """Initialize database tables."""
        db.create_all()
        print("Database tables initialized successfully.")
        
    @app.cli.command("create-admin")
    def create_admin():
        """Create an admin account securely from the terminal."""
        from getpass import getpass
        from werkzeug.security import generate_password_hash
        
        name = input("Enter admin name: ").strip()
        email = input("Enter admin email: ").strip().lower()
        password = getpass("Enter admin password: ")
        confirm_password = getpass("Confirm admin password: ")
        
        if not name or not email or not password:
            print("All fields are required.")
            return
        
        if len(password) < 8:
            print("Password must be at least 8 characters.")
            return
        
        if password != confirm_password:
            print("Passwords do not match.")
            return
        
        if Admin.query.filter_by(email=email).first():
            print("An admin with this email already exists.")
            return
        
        admin = Admin(
            name=name,
            email=email,
            password_hash=generate_password_hash(password)
        )
        
        db.session.add(admin)
        db.session.commit()
        
        print("Admin account created successfully.")
        
    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=False)  