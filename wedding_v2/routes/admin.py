from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from wedding_v2.models import db, User, Hall, Booking, Catering, Decoration, Vendor, Notification

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'admin':
        return redirect(url_for('main.index'))
    stats = {
        'customers': User.query.filter_by(role='customer').count(),
        'owners': User.query.filter_by(role='owner').count(),
        'halls': Hall.query.count(),
        'bookings': Booking.query.count()
    }
    customers = User.query.filter_by(role='customer').order_by(User.id.desc()).limit(10).all()
    owners = User.query.filter_by(role='owner').order_by(User.id.desc()).limit(10).all()
    bookings = Booking.query.order_by(Booking.id.desc()).limit(10).all()
    
    pending_halls = Hall.query.filter_by(approved=False).order_by(Hall.id.desc()).limit(5).all()
    pending_vendors = Vendor.query.filter_by(approved=False).order_by(Vendor.id.desc()).limit(5).all()
    
    hall_booking_counts = db.session.query(
        Hall.name, db.func.count(Booking.id)
    ).outerjoin(Booking, Hall.id == Booking.hall_id).group_by(Hall.id).order_by(db.func.count(Booking.id).desc()).limit(5).all()
    
    chart_labels = [h[0] for h in hall_booking_counts]
    chart_data = [h[1] for h in hall_booking_counts]
    
    catering_booking_counts = db.session.query(
        Catering.name, db.func.count(Booking.id)
    ).outerjoin(Booking, Catering.id == Booking.catering_id).group_by(Catering.id).order_by(db.func.count(Booking.id).desc()).limit(5).all()
    
    catering_chart_labels = [c[0] for c in catering_booking_counts]
    catering_chart_data = [c[1] for c in catering_booking_counts]

    decoration_booking_counts = db.session.query(
        Decoration.name, db.func.count(Booking.id)
    ).outerjoin(Booking, Decoration.id == Booking.decoration_id).group_by(Decoration.id).order_by(db.func.count(Booking.id).desc()).limit(5).all()
    
    decoration_chart_labels = [d[0] for d in decoration_booking_counts]
    decoration_chart_data = [d[1] for d in decoration_booking_counts]
    
    return render_template('admin/dashboard.html', stats=stats, customers=customers, owners=owners, bookings=bookings, chart_labels=chart_labels, chart_data=chart_data, catering_chart_labels=catering_chart_labels, catering_chart_data=catering_chart_data, decoration_chart_labels=decoration_chart_labels, decoration_chart_data=decoration_chart_data, pending_halls=pending_halls, pending_vendors=pending_vendors)

@admin_bp.route('/customers')
@login_required
def manage_customers():
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    customers = User.query.filter_by(role='customer').all()
    return render_template('admin/customers.html', customers=customers)

@admin_bp.route('/hall-owners')
@login_required
def manage_hall_owners():
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    owners = User.query.filter_by(role='owner').all()
    return render_template('admin/hall-owners.html', owners=owners)

@admin_bp.route('/approve-halls')
@login_required
def approve_halls():
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    pending_halls = Hall.query.filter_by(approved=False).all()
    return render_template('admin/approve-halls.html', halls=pending_halls)

@admin_bp.route('/approve-hall/<int:hall_id>')
@login_required
def approve_hall_action(hall_id):
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    hall = Hall.query.get_or_404(hall_id)
    hall.approved = True
    notif = Notification(
        user_id=hall.owner_id,
        message=f"Your hall '{hall.name}' has been approved by the admin and is now visible to customers!",
        link=url_for('owner.my_halls')
    )
    db.session.add(notif)
    db.session.commit()
    flash(f'Hall {hall.name} approved!', 'success')
    return redirect(url_for('admin.approve_halls'))

@admin_bp.route('/reject-hall/<int:hall_id>')
@login_required
def reject_hall_action(hall_id):
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    hall = Hall.query.get_or_404(hall_id)
    db.session.delete(hall)
    db.session.commit()
    flash('Hall rejected and deleted successfully.', 'success')
    return redirect(url_for('admin.approve_halls'))

@admin_bp.route('/halls')
@login_required
def manage_halls():
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    halls = Hall.query.order_by(Hall.id.desc()).all()
    return render_template('admin/manage-halls.html', halls=halls)

@admin_bp.route('/hall/<int:hall_id>/status', methods=['POST'])
@login_required
def toggle_hall_status(hall_id):
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    hall = Hall.query.get_or_404(hall_id)
    hall.approved = not hall.approved
    db.session.commit()
    status = 'approved' if hall.approved else 'revoked'
    flash(f"Hall '{hall.name}' status has been {status}.", 'success')
    return redirect(url_for('admin.manage_halls'))

@admin_bp.route('/hall/<int:hall_id>/delete', methods=['POST'])
@login_required
def delete_any_hall(hall_id):
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    hall = Hall.query.get_or_404(hall_id)
    name = hall.name
    db.session.delete(hall)
    db.session.commit()
    flash(f"Hall '{name}' has been permanently deleted.", 'success')
    return redirect(url_for('admin.manage_halls'))

@admin_bp.route('/vendors')
@login_required
def manage_vendors():
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    vendors = Vendor.query.order_by(Vendor.id.desc()).all()
    return render_template('admin/vendors.html', vendors=vendors)

@admin_bp.route('/vendor/<int:vendor_id>/approve', methods=['POST'])
@login_required
def approve_vendor(vendor_id):
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    vendor = Vendor.query.get_or_404(vendor_id)
    vendor.approved = not vendor.approved
    db.session.commit()
    status = 'approved' if vendor.approved else 'revoked'
    flash(f'Vendor {vendor.name} has been {status}.', 'success')
    return redirect(url_for('admin.manage_vendors'))

@admin_bp.route('/vendor/<int:vendor_id>/delete', methods=['POST'])
@login_required
def delete_vendor(vendor_id):
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    vendor = Vendor.query.get_or_404(vendor_id)
    db.session.delete(vendor)
    db.session.commit()
    flash(f"Vendor '{vendor.name}' has been deleted.", 'success')
    return redirect(url_for('admin.manage_vendors'))

@admin_bp.route('/caterings')
@login_required
def caterings():
    if current_user.role != 'admin':
        return redirect(url_for('main.index'))
    from wedding_v2.models import Catering
    caterings_list = Catering.query.all()
    return render_template('admin/caterings.html', caterings=caterings_list)

@admin_bp.route('/decorations')
@login_required
def decorations():
    if current_user.role != 'admin':
        return redirect(url_for('main.index'))
    from wedding_v2.models import Decoration
    decorations_list = Decoration.query.all()
    return render_template('admin/decorations.html', decorations=decorations_list)

@admin_bp.route('/moderate-reviews')
@login_required
def moderate_reviews():
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    # Assume reviews are handled by HallReview, CateringReview, etc.
    return render_template('admin/moderate-reviews.html')

@admin_bp.route('/bookings')
@login_required
def all_bookings():
    if current_user.role != 'admin': return redirect(url_for('main.index'))
    bookings = Booking.query.order_by(Booking.id.desc()).all()
    
    total_bookings = len(bookings)
    confirmed_count = sum(1 for b in bookings if b.status == 'Confirmed')
    pending_count = sum(1 for b in bookings if b.status == 'Pending')
    cancelled_count = sum(1 for b in bookings if b.status == 'Cancelled')
    
    return render_template('admin/bookings.html', bookings=bookings, 
                           stats={'total': total_bookings, 
                                  'confirmed': confirmed_count, 
                                  'pending': pending_count, 
                                  'cancelled': cancelled_count})
