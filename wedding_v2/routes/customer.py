from flask import Blueprint, render_template, redirect, url_for, flash, request, session, jsonify
from flask_login import login_required, current_user
from wedding_v2.models import db, Hall, Booking, Catering, Decoration, Vendor, VendorBooking, Event, Payment, Notification, State, District, Mandal, Invitation

from datetime import datetime
import json

customer_bp = Blueprint('customer', __name__, url_prefix='/customer')

@customer_bp.route('/')
@login_required
def dashboard():
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    return redirect(url_for('customer.my_bookings'))

@customer_bp.route('/halls')
@login_required
def view_halls():
    from flask import current_app
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    location_query = request.args.get('location', '')
    min_capacity = request.args.get('min_capacity', type=int)
    max_price = request.args.get('max_price', type=float)
    query = Hall.query.filter_by(approved=True)
    if location_query:
        query = query.filter(Hall.location.ilike(f'%{location_query}%'))
    if min_capacity:
        query = query.filter(Hall.capacity >= min_capacity)
    if max_price:
        query = query.filter(Hall.price <= max_price)
    halls = query.all()
    halls_data = [{'id': h.id, 'name': h.name, 'location': h.location, 'price': float(h.price), 'capacity': h.capacity, 'image': h.image} for h in halls]
    return render_template('customer/halls.html', halls=halls, halls_json=json.dumps(halls_data), google_api_key=current_app.config.get('GOOGLE_MAPS_API_KEY'))

@customer_bp.route('/catering/customizer')
@login_required
def catering_customizer():
    hall_id = request.args.get('hall_id', '')
    return render_template('customer/catering-customizer.html', hall_id=hall_id)

@customer_bp.route('/hall/<int:hall_id>', methods=['GET', 'POST'])
@login_required
def hall_details(hall_id):
    return redirect(url_for('main.hall_details', hall_id=hall_id))

@customer_bp.route('/my-bookings')
@login_required
def my_bookings():
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    from datetime import datetime
    today_str = datetime.now().strftime('%Y-%m-%d')
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.id.desc()).all()
    upcoming  = sum(1 for b in bookings if b.status not in ('Cancelled', 'Completed') and b.booking_date and str(b.booking_date) >= today_str)
    completed = sum(1 for b in bookings if b.status == 'Confirmed')
    spent     = sum(float(b.hall.price) + (float(b.catering.price) * 200 if b.catering else 0) + (float(b.decoration.price) if b.decoration else 0) for b in bookings if b.status == 'Confirmed' and b.hall)
    avg_price = sum(float(b.hall.price) + (float(b.catering.price) * 200 if b.catering else 0) + (float(b.decoration.price) if b.decoration else 0) for b in bookings if b.hall) / max(len(bookings), 1)
    saved     = round(avg_price * 0.10 * completed)
    stats = {
        'upcoming':  upcoming,
        'completed': completed,
        'spent':     '{:,.0f}'.format(spent),
        'saved':     '{:,.0f}'.format(saved),
    }
    return render_template('customer/dashboard.html', bookings=bookings, today=today_str, stats=stats)

@customer_bp.route('/payment/<int:booking_id>')
@login_required
def payment_page(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    total_amount = booking.hall.price
    if booking.catering:
        total_amount += booking.catering.price * 200
    if booking.decoration:
        total_amount += booking.decoration.price
    return render_template('customer/payment.html', booking=booking, total_amount=total_amount)

@customer_bp.route('/vendors')
@login_required
def view_vendors():
    vendors = Vendor.query.filter_by(approved=True).all()
    return render_template('customer/vendors.html', vendors=vendors)

@customer_bp.route('/recommendations', methods=['GET', 'POST'])
@login_required
def venue_recommendations():
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    recommended_halls = []
    form_data = {}
    if request.method == 'POST':
        budget = request.form.get('budget', type=float)
        guest_count = request.form.get('guest_count', type=int)
        location = request.form.get('location', '')
        all_halls = Hall.query.filter_by(approved=True).all()
        scored_halls = []
        for hall in all_halls:
            score = 0
            if hall.capacity >= (guest_count or 0):
                score += 40
            if budget and hall.price <= budget:
                score += 30
            scored_halls.append((hall, score))
        scored_halls.sort(key=lambda x: x[1], reverse=True)
        recommended_halls = [h[0] for h in scored_halls[:5]]
        form_data = request.form
    return render_template('customer/recommendations.html', halls=recommended_halls, form_data=form_data)

@customer_bp.route('/vendor/<int:vendor_id>')
@login_required
def vendor_details(vendor_id):
    vendor = Vendor.query.get_or_404(vendor_id)
    reviews = [r for r in vendor.reviews if r.status == 'Approved']
    return render_template('customer/vendor-details.html', vendor=vendor, reviews=reviews, booked_dates=[])

@customer_bp.route('/book-vendor/<int:vendor_id>', methods=['POST'])
@login_required
def book_vendor(vendor_id):
    booking_date = request.form.get('booking_date')
    new_v_booking = VendorBooking(vendor_id=vendor_id, user_id=current_user.id, booking_date=booking_date, status='Confirmed')
    db.session.add(new_v_booking)
    db.session.commit()
    flash('Vendor booked successfully!', 'success')
    return redirect(url_for('customer.my_bookings'))

@customer_bp.route('/submit-review/<string:entity_type>/<int:entity_id>', methods=['POST'])
@login_required
def submit_review(entity_type, entity_id):
    flash('Review submitted!', 'success')
    return redirect(request.referrer)

@customer_bp.route('/invitations')
@login_required
def my_invitations():
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    invitations = Invitation.query.filter_by(user_id=current_user.id).order_by(Invitation.created_at.desc()).all()
    return render_template('customer/invitations.html', invitations=invitations)

@customer_bp.route('/invitations/create', methods=['GET', 'POST'])
@login_required
def create_invitation():
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    if request.method == 'POST':
        template_name = request.form.get('template_name', 'template1')
        couple_name = request.form.get('couple_name')
        event_date = request.form.get('event_date')
        venue = request.form.get('venue')
        stream_link = request.form.get('stream_link')
        
        new_invitation = Invitation(
            user_id=current_user.id,
            template_name=template_name,
            couple_name=couple_name,
            event_date=event_date,
            venue=venue,
            stream_link=stream_link
        )
        db.session.add(new_invitation)
        db.session.commit()
        flash('Digital invitation created successfully!', 'success')
        return redirect(url_for('customer.my_invitations'))
    return render_template('customer/invitation_form.html')

@customer_bp.route('/invitations/<string:inv_id>/rename', methods=['POST'])
@login_required
def rename_invitation(inv_id):
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    invitation = Invitation.query.get_or_404(inv_id)
    if invitation.user_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('customer.my_invitations'))
    
    new_name = request.form.get('couple_name')
    stream_link = request.form.get('stream_link')
    
    if new_name:
        invitation.couple_name = new_name
    if stream_link is not None:
        invitation.stream_link = stream_link
        
    db.session.commit()
    flash('Invitation updated successfully!', 'success')
    return redirect(url_for('customer.my_invitations'))

@customer_bp.route('/invitations/<string:inv_id>/delete', methods=['POST'])
@login_required
def delete_invitation(inv_id):
    if current_user.role != 'customer': return redirect(url_for('main.index'))
    invitation = Invitation.query.get_or_404(inv_id)
    if invitation.user_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('customer.my_invitations'))
    
    db.session.delete(invitation)
    db.session.commit()
    flash('Invitation deleted successfully!', 'info')
    return redirect(url_for('customer.my_invitations'))


