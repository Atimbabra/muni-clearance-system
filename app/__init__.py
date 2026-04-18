"""
app/__init__.py
───────────────
Application factory.  Call create_app() to get a configured Flask instance.
"""
import os
from flask import Flask

from .config import config_by_name
from .extensions import db, migrate, bcrypt, login_manager, mail, csrf
from .helpers.context import register_context


def create_app(config_name: str = None) -> Flask:
    config_name = config_name or os.environ.get('FLASK_ENV', 'development')

    app = Flask(
        __name__,
        template_folder='../templates',
        static_folder='../static',
    )
    app.config.from_object(config_by_name[config_name])

    # ── Init extensions ────────────────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    csrf.init_app(app)

    # ── Flask-Login user loader ────────────────────────────────────────────
    from .models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # ── Register blueprints ────────────────────────────────────────────────
    from .routes.public  import public_bp
    from .routes.auth    import auth_bp
    from .routes.student import student_bp
    from .routes.staff   import staff_bp
    from .routes.admin   import admin_bp
    from .routes.api     import api_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # ── Jinja2 globals and filters ─────────────────────────────────────────
    register_context(app)

    # ── Error handlers ─────────────────────────────────────────────────────
    from flask import render_template as rt

    @app.errorhandler(403)
    def forbidden(e):
        return rt('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found(e):
        return rt('errors/404.html'), 404

    @app.errorhandler(500)
    def server_error(e):
        return rt('errors/500.html'), 500

    # ── Create tables + seed defaults on first run ─────────────────────────
    with app.app_context():
        db.create_all()
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        from .helpers.seed import seed_defaults
        seed_defaults()
        from .helpers.clearance import ensure_dept_templates
        ensure_dept_templates()

    return app
