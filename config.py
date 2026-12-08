import os


def _get_database_uri():
    uri = os.environ.get('DATABASE_URL')
    if uri:
        if uri.startswith('postgres://'):
            uri = uri.replace('postgres://', 'postgresql://', 1)
        return uri
    if os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV'):
        return 'sqlite:////tmp/smartwedding.db'
    return 'sqlite:///smartwedding.db'


class Config:
    IS_VERCEL = bool(os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV'))
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'supersecretkey'
    SQLALCHEMY_DATABASE_URI = _get_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = '/tmp/uploads' if IS_VERCEL else 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    GOOGLE_MAPS_API_KEY = os.environ.get('GOOGLE_MAPS_API_KEY', 'YOUR_API_KEY_HERE')
    
    
    # --- EMAIL SETTINGS (EDIT THESE TO SOLVE THE ISSUE) ---
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'hellosmartwedding@gmail.com'  # <-- CHANGE THIS to your real Gmail
    MAIL_PASSWORD = 'jgpj jnpg ekak zuej'
    MAIL_DEFAULT_SENDER = 'hellosmartwedding@gmail.com'

    # RSA Key config (if needed in future)
    RSA_PUBLIC_KEY = None

    # Debug / Dev settings
    OTP_DEBUG_MODE = False # Set to False so real emails are sent to user inbox!
