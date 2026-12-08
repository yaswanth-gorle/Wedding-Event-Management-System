from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from wedding_v2.models import db, Vendor, VendorBooking
import os
from datetime import datetime

vendor_bp = Blueprint('vendor', __name__, url_prefix='/vendor')

@vendor_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'vendor': return redirect(url_for('main.index'))
    vendor_profile = Vendor.query.filter_by(owner_id=current_user.id).first()
    bookings = []
    if vendor_profile:
        bookings = VendorBooking.query.filter_by(vendor_id=vendor_profile.id).all()
    return render_template('vendor/dashboard.html', vendor=vendor_profile, bookings=bookings)

@vendor_bp.route('/setup-profile', methods=['GET', 'POST'])
@login_required
def setup_profile():
    from flask import current_app
    if current_user.role != 'vendor': return redirect(url_for('main.index'))
    vendor_profile = Vendor.query.filter_by(owner_id=current_user.id).first()
    if vendor_profile:
        flash('You have already set up your vendor profile.', 'info')
        return redirect(url_for('vendor.dashboard'))

    if request.method == 'POST':
        name = request.form.get('name')
        category = request.form.get('category')
        price = request.form.get('price')
        contact_number = request.form.get('contact_number')
        email = request.form.get('email')
        description = request.form.get('description')
        portfolio = request.form.get('portfolio')

        image_file = request.files.get('image')
        filename = ''
        if image_file and image_file.filename != '':
            filename = secure_filename(image_file.filename)
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
            image_file.save(os.path.join(current_app.root_path, current_app.config['UPLOAD_FOLDER'], 'vendors', filename))

        new_vendor = Vendor(
            owner_id=current_user.id,
            name=name,
            category=category,
            price=price,
            contact_number=contact_number,
            email=email,
            description=description,
            portfolio=portfolio,
            image=filename,
            is_active=True
        )
        db.session.add(new_vendor)
        db.session.commit()
        flash('Vendor profile setup successful!', 'success')
        return redirect(url_for('vendor.dashboard'))

    return render_template('vendor/setup-profile.html')
