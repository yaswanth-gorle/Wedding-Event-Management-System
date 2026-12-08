from flask import Flask
from flask_login import LoginManager
from flask_mail import Mail, Message
import os
from .models import db, User, Notification
from config import Config

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
mail = Mail()

def create_app(config_class=Config):
    app = Flask(__name__, 
                template_folder='../templates', 
                static_folder='../static')
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    # Ensure upload directories exist
    with app.app_context():
        os.makedirs(os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], 'halls'), exist_ok=True)
        os.makedirs(os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], 'users'), exist_ok=True)
        os.makedirs(os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], 'decorations'), exist_ok=True)
        os.makedirs(os.path.join(app.root_path, app.config['UPLOAD_FOLDER'], 'vendors'), exist_ok=True)

    # Register Blueprints
    from .routes.auth import auth_bp
    from .routes.admin import admin_bp
    from .routes.owner import owner_bp
    from .routes.vendor import vendor_bp
    from .routes.customer import customer_bp
    from .routes.main import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(owner_bp)
    app.register_blueprint(vendor_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(main_bp)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.context_processor
    def inject_notifications():
        from flask_login import current_user
        if current_user.is_authenticated:
            unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
            return dict(unread_notifications_count=unread_count)
        return dict(unread_notifications_count=0)

    @app.errorhandler(404)
    def page_not_found(e):
        from flask import render_template
        return render_template('shared/404.html'), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        from flask import render_template
        return render_template('shared/500.html'), 500

    return app
