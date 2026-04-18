"""
extensions.py
─────────────
All Flask extensions are created here WITHOUT the app object.
They are initialised later via init_app() inside create_app().
This prevents circular imports.
"""
from flask_sqlalchemy import SQLAlchemy
from flask_migrate    import Migrate
from flask_bcrypt     import Bcrypt
from flask_login      import LoginManager
from flask_mail       import Mail
from flask_wtf.csrf   import CSRFProtect

db            = SQLAlchemy()
migrate       = Migrate()
bcrypt        = Bcrypt()
login_manager = LoginManager()
mail          = Mail()
csrf          = CSRFProtect()

# Flask-Login settings
login_manager.login_view        = 'auth.login'
login_manager.login_message     = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'
