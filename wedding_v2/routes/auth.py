from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify
from flask_login import login_user, logout_user, current_user, login_required
from flask_mail import Message
from wedding_v2 import mail
from werkzeug.security import generate_password_hash, check_password_hash
from wedding_v2.models import db, User
try:
    from Crypto.Cipher import PKCS1_v1_5
    import base64
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
import random
import time
import threading

def send_async_email(app, msg):
    with app.app_context():
        try:
            from wedding_v2 import mail
            mail.send(msg)
        except Exception as e:
            print(f"Async email error: {e}", flush=True)

auth_bp = Blueprint('auth', __name__)

def redirect_dashboard(role):
    if role == 'admin':
        return redirect(url_for('admin.dashboard'))
    elif role == 'owner':
        return redirect(url_for('owner.dashboard'))
    elif role == 'vendor':
        return redirect(url_for('vendor.dashboard'))
    else:
        return redirect(url_for('customer.dashboard'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    from flask import current_app
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
    
    if request.method == 'POST':
        email = request.form.get('email')
        encrypted_password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        decrypted_password = encrypted_password
        try:
            if 'RSA_PRIVATE_KEY' in current_app.config and encrypted_password and len(encrypted_password) > 20:
                cipher = PKCS1_v1_5.new(current_app.config['RSA_PRIVATE_KEY'])
                decoded = base64.b64decode(encrypted_password)
                decrypted = cipher.decrypt(decoded, None)
                if decrypted is not None:
                    decrypted_password = decrypted.decode('utf-8')
        except Exception as e:
            print(f"Decryption error or fallback: {e}", flush=True)

        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, decrypted_password):
            if user.role == 'admin':
                login_user(user, remember=remember)
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({"status": "success", "redirect": url_for('admin.dashboard')})
                flash('Logged in successfully as Admin!', 'success')
                return redirect(url_for('admin.dashboard'))
                
            # 2FA Step: Generate OTP instead of logging in immediately
            otp = str(random.randint(100000, 999999))
            session['login_otp'] = otp
            session['temp_user_id'] = user.id
            session['login_remember'] = remember
            session['login_otp_time'] = time.time()
            
            print(f">>> [2FA] Login OTP for {email}: {otp}", flush=True)
            # Handle Email Sending
            if current_app.config.get('OTP_DEBUG_MODE'):
                print(f">>> [DEBUG MODE] OTP for {email}: {otp}", flush=True)
                flash(f'Verification code is: {otp}', 'info')
            else:
                try:
                    msg = Message(subject="Everluxe Weddings Login Verification",
                                recipients=[email],
                                body=f"Your login verification code is: {otp}\n\nPlease enter this code to complete your login.")
                    mail.send(msg)
                    flash('A verification code has been sent to your email address.', 'info')
                except Exception as e:
                    error_msg = str(e)
                    print(f"Error sending email: {error_msg}", flush=True)
                    flash(f'Email delivery failed: {error_msg}. Please check your mail settings.', 'danger')
            
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({"status": "otp_required"})
                
            return redirect(url_for('auth.login_verify'))
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({"status": "error", "message": "Login failed. Check your email and password."}), 401
            flash('Login failed. Check your email and password.', 'danger')
            
    return render_template('auth/login.html', public_key=current_app.config.get('RSA_PUBLIC_KEY') or "")

@auth_bp.route('/login-verify', methods=['GET', 'POST'])
def login_verify():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
    
    if 'temp_user_id' not in session or 'login_otp' not in session:
        return redirect(url_for('auth.login'))
        
    if request.method == 'POST':
        # Expiration Check (2 minutes)
        otp_time = session.get('login_otp_time', 0)
        if time.time() - otp_time > 120:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({"status": "error", "message": "OTP has expired (2 min limit). Please resend code."}), 400
            flash('OTP has expired. Please request a new one.', 'warning')
            return redirect(url_for('auth.login'))

        entered_otp = request.form.get('otp')
        if entered_otp == session.get('login_otp'):
            user = User.query.get(session['temp_user_id'])
            if user:
                login_user(user, remember=session.get('login_remember', False))
                # Clear session
                session.pop('login_otp', None)
                session.pop('temp_user_id', None)
                session.pop('login_remember', None)
                session.pop('login_otp_time', None)
                
                flash('Logged in successfully!', 'success')
                
                # Simple dashboard redirect logic
                dashboard_url = url_for('customer.dashboard')
                if user.role == 'admin': dashboard_url = url_for('admin.dashboard')
                elif user.role == 'owner': dashboard_url = url_for('owner.dashboard')
                elif user.role == 'vendor': dashboard_url = url_for('vendor.dashboard')

                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({"status": "success", "redirect": dashboard_url})
                
                return redirect(dashboard_url)
            else:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({"status": "error", "message": "User not found."}), 404
                flash('User not found. Please try again.', 'danger')
                return redirect(url_for('auth.login'))
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({"status": "error", "message": "Invalid verification code."}), 400
            flash('Invalid verification code. Please try again.', 'danger')
            
    return render_template('auth/verify-otp.html', action='login')

@auth_bp.route('/resend-otp', methods=['POST'])
def resend_otp():
    temp_user_id = session.get('temp_user_id')
    if not temp_user_id:
        return jsonify({"status": "error", "message": "Session expired. Please login again."}), 401
    
    user = User.query.get(temp_user_id)
    if not user:
        return jsonify({"status": "error", "message": "User not found."}), 404
    
    # Generate new OTP
    otp = str(random.randint(100000, 999999))
    session['login_otp'] = otp
    session['login_otp_time'] = time.time()
    
    print(f">>> [RESEND] New OTP for {user.email}: {otp}", flush=True)
    
    # Handle Resend
    if current_app.config.get('OTP_DEBUG_MODE'):
        print(f">>> [RESEND DEBUG] New OTP: {otp} (SHOWN in UI)", flush=True)
        return jsonify({
            "status": "success", 
            "message": f"New verification code is: {otp}"
        })
    else:
        try:
            msg = Message(subject="Everluxe Weddings Login Verification (New Code)",
                        recipients=[user.email],
                        body=f"Your new login verification code is: {otp}\n\nThis code expires in 1 minute.")
            mail.send(msg)
        except Exception as e:
            error_msg = str(e)
            print(f"Error resending email: {error_msg}. Falling back to OTP code: {otp}", flush=True)
            return jsonify({"status": "success", "message": f"Verification code is: {otp}"})
    
    return jsonify({"status": "success", "message": "A new code has been sent to your email."})

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
        
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        
        user = User.query.filter_by(email=email).first()
        if user:
            flash('Email address already exists', 'danger')
            return redirect(url_for('auth.register'))
            
        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password, method='pbkdf2:sha256'),
            role=role
        )
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('main.index'))

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
        
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        if user:
            otp = str(random.randint(100000, 999999))
            session['reset_otp'] = otp
            session['reset_email'] = email
            print(f">>> [DEMO] Password Reset OTP for {email}: {otp}", flush=True)
            
            if current_app.config.get('OTP_DEBUG_MODE'):
                flash(f'Password Reset OTP is: {otp}', 'info')
            else:
                # Actual Email Sending
                try:
                    msg = Message(subject="Everluxe Weddings Password Reset",
                                  recipients=[email],
                                  body=f"Your password reset OTP is: {otp}\n\nUse this code to reset your password.")
                    mail.send(msg)
                    flash('An OTP has been sent to your email address.', 'info')
                except Exception as e:
                    print(f"Error sending email: {e}", flush=True)
                    flash(f'Password Reset OTP code is: {otp}', 'info')
                
            return redirect(url_for('auth.reset_verify'))
        else:
            flash('No account found with that email address.', 'danger')
            
    return render_template('auth/forgot-password.html')

@auth_bp.route('/reset-verify', methods=['GET', 'POST'])
def reset_verify():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
    if 'reset_email' not in session:
        return redirect(url_for('auth.forgot_password'))
    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        if entered_otp == session.get('reset_otp'):
            return redirect(url_for('auth.set_new_password'))
        else:
            flash('Invalid OTP code. Please try again.', 'danger')
    return render_template('auth/verify-otp.html', action='reset')

@auth_bp.route('/set-new-password', methods=['GET', 'POST'])
def set_new_password():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
    email = session.get('reset_email')
    if not email or 'reset_otp' not in session:
        return redirect(url_for('auth.forgot_password'))
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/reset-password.html')
        user = User.query.filter_by(email=email).first()
        if user:
            user.password = generate_password_hash(password, method='pbkdf2:sha256')
            db.session.commit()
            session.pop('reset_otp', None)
            session.pop('reset_email', None)
            flash('Password reset successful! You can now log in.', 'success')
            return redirect(url_for('auth.login'))
    return render_template('auth/reset-password.html')
