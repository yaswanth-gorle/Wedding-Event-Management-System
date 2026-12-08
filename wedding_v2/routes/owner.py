from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from wedding_v2.models import db, Hall, Booking
import os
from datetime import datetime

owner_bp = Blueprint('owner', __name__, url_prefix='/owner')

@owner_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'owner': return redirect(url_for('main.index'))
    halls = Hall.query.filter_by(owner_id=current_user.id).all()
    hall_ids = [h.id for h in halls]
    bookings = Booking.query.filter(Booking.hall_id.in_(hall_ids)).all() if hall_ids else []
    return render_template('owner/dashboard.html', halls=halls, bookings=bookings)

@owner_bp.route('/add-hall', methods=['GET', 'POST'])
@login_required
def add_hall():
    from flask import current_app
    if current_user.role != 'owner': return redirect(url_for('main.index'))
    if request.method == 'POST':
        name = request.form.get('name')
        price = request.form.get('price')
        capacity = request.form.get('capacity')
        description = request.form.get('description')
        location = request.form.get('location')
        contact_number = request.form.get('contact_number')
        hall_email = request.form.get('email')
        
        image_file = request.files.get('image')
        filename = ''
        if image_file:
            filename = secure_filename(image_file.filename)
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
            image_file.save(os.path.join(current_app.root_path, current_app.config['UPLOAD_FOLDER'], 'halls', filename))
            
        new_hall = Hall(
            owner_id=current_user.id,
            name=name,
            location=location,
            price=price,
            capacity=capacity,
            description=description,
            image=filename,
            contact_number=contact_number,
            email=hall_email,
            approved=False
        )
        db.session.add(new_hall)
        db.session.commit()
        flash('Hall submitted for admin approval.', 'success')
        return redirect(url_for('owner.my_halls'))
        
    return render_template('owner/add-hall.html')

@owner_bp.route('/my-halls')
@login_required
def my_halls():
    if current_user.role != 'owner': return redirect(url_for('main.index'))
    halls = Hall.query.filter_by(owner_id=current_user.id).all()
    return render_template('owner/my-halls.html', halls=halls)
