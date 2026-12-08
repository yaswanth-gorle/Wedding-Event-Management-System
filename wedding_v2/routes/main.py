from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from wedding_v2.models import db, Hall, Catering, Decoration, Vendor, State, District, Notification, Booking, VendorBooking, Invitation
import json

main_bp = Blueprint('main', __name__)

# ---------------------------------------------------------------
# PUBLIC HOMEPAGE
# ---------------------------------------------------------------
@main_bp.route('/')
def index():
    halls = Hall.query.filter_by(approved=True).limit(6).all()
    vendors = Vendor.query.filter_by(approved=True).limit(6).all()
    from wedding_v2.models import Inspiration
    inspirations = Inspiration.query.all()
    return render_template('index.html', halls=halls, vendors=vendors, inspirations=inspirations)

# ---------------------------------------------------------------
# HALLS  (public, no login required so guests can browse)
# ---------------------------------------------------------------
@main_bp.route('/halls')
def view_halls():
    location_query = request.args.get('location', '')
    max_price = request.args.get('max_price', '')
    min_capacity = request.args.get('min_capacity', '')
    state_id = request.args.get('state_id')
    
    districts = []
    selected_state = None
    if state_id:
        selected_state = State.query.get(state_id)
        if selected_state:
            districts = District.query.filter_by(state_id=state_id).all()
            
    query = Hall.query.filter_by(approved=True)
    if location_query:
        query = query.filter(Hall.location.ilike(f'%{location_query}%'))
    elif selected_state:
        query = query.filter(Hall.location.ilike(f'%{selected_state.name}%'))

    if max_price:
        query = query.filter(Hall.price <= float(max_price))
    if min_capacity:
        query = query.filter(Hall.capacity >= int(min_capacity))
        
    halls = query.all()
    halls_json = json.dumps([
        {'id': h.id, 'name': h.name, 'location': h.location or '', 'price': h.price}
        for h in halls
    ])
    return render_template(
        'customer/halls.html',
        halls=halls,
        halls_json=halls_json,
        location_query=location_query,
        max_price=max_price,
        min_capacity=min_capacity,
        selected_state=selected_state,
        districts=districts,
        google_api_key=''
    )

@main_bp.route('/hall/<int:hall_id>', methods=['GET', 'POST'])
def hall_details(hall_id):
    from flask import session
    hall = Hall.query.get_or_404(hall_id)
    
    # Handle removal of catering or decoration selections from session
    if request.args.get('remove_catering'):
        session.pop('selected_catering_id', None)
        session.pop('catering_guests', None)
        session.pop('catering_hall_id', None)
        return redirect(url_for('main.hall_details', hall_id=hall_id))
    if request.args.get('remove_decoration'):
        session.pop('selected_decoration_id', None)
        session.pop('decoration_hall_id', None)
        return redirect(url_for('main.hall_details', hall_id=hall_id))

    caterings = Catering.query.filter(~Catering.name.like('Custom Package%')).order_by(Catering.price.asc()).all()
    decorations = Decoration.query.all()
    # Read session-stored selections
    selected_catering = None
    selected_decoration = None
    if session.get('selected_catering_id'):
        selected_catering = Catering.query.get(session['selected_catering_id'])
    if session.get('selected_decoration_id'):
        selected_decoration = Decoration.query.get(session['selected_decoration_id'])
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash('Please login to make a booking.', 'warning')
            return redirect(url_for('auth.login'))
        booking_date = request.form.get('booking_date')
        
        # Check if the hall is already booked for this date
        existing_booking = Booking.query.filter_by(hall_id=hall_id, booking_date=booking_date).filter(Booking.status.in_(['Pending', 'Confirmed'])).first()
        if existing_booking:
            flash(f'This hall is already booked on {booking_date}. Please choose another date.', 'danger')
            return redirect(url_for('main.hall_details', hall_id=hall_id))
            
        catering_id = request.form.get('catering_id') or session.get('selected_catering_id')
        decoration_id = request.form.get('decoration_id') or session.get('selected_decoration_id')
        
        func_type = request.form.get('function_type')
        if func_type == 'Other':
            func_type = request.form.get('custom_function_type')
        host_names = request.form.get('host_names')

        new_booking = Booking(
            user_id=current_user.id,
            hall_id=hall_id,
            booking_date=booking_date,
            status='Pending',
            catering_id=catering_id if catering_id else None,
            decoration_id=decoration_id if decoration_id else None,
            function_type=func_type,
            host_names=host_names
        )
        db.session.add(new_booking)
        db.session.commit()
        # Clear session selections after booking
        session.pop('selected_catering_id', None)
        session.pop('selected_decoration_id', None)
        flash('Booking submitted successfully! Please complete your payment.', 'success')
        return redirect(url_for('main.payment_page', booking_id=new_booking.id))
    reviews = [r for r in hall.reviews if r.status == 'Approved'] if hasattr(hall, 'reviews') else []
    return render_template('customer/hall-details.html', hall=hall,
                           caterings=caterings, decorations=decorations,
                           reviews=reviews, google_api_key='',
                           selected_catering=selected_catering,
                           selected_decoration=selected_decoration)

# ---------------------------------------------------------------
# CATERING & DECORATION  (public)
# ---------------------------------------------------------------
@main_bp.route('/catering')
def generic_catering():
    caterings = Catering.query.filter(~Catering.name.like('Custom Package%')).order_by(Catering.price.asc()).all()
    hall_id = request.args.get('hall_id', '')
    return render_template('customer/catering.html', caterings=caterings, hall_id=hall_id)

@main_bp.route('/catering/customizer')
@login_required
def catering_customizer():
    hall_id = request.args.get('hall_id', '')
    return render_template('customer/catering-customizer.html', hall_id=hall_id)

@main_bp.route('/catering/select', methods=['POST'])
@login_required
def submit_catering_selection():
    from flask import session
    is_custom = request.form.get('is_custom') == 'true'
    hall_id = request.form.get('hall_id', '')
    
    if is_custom:
        custom_price = float(request.form.get('custom_price', 0))
        custom_items = request.form.get('custom_items', '')
        
        # Check if items contain any non-veg indicators
        menu_type = "veg"
        non_veg_keywords = ["Chicken", "Mutton", "Fish", "Prawns", "Egg", "Prawn"]
        if any(keyword in custom_items for keyword in non_veg_keywords):
            menu_type = "non-veg"
            
        custom_pkg = Catering(
            name=f"Custom Package (₹{custom_price:.0f}/plate)",
            menu_type=menu_type,
            price=custom_price,
            description=f"Customized menu: {custom_items}",
            features=custom_items.replace(', ', '\n')
        )
        db.session.add(custom_pkg)
        db.session.commit()
        session['selected_catering_id'] = custom_pkg.id
        flash('Custom catering package created and selected!', 'success')
    else:
        catering_id = request.form.get('catering_id')
        if catering_id:
            session['selected_catering_id'] = int(catering_id)
        flash('Catering package selected! Now complete your booking.', 'success')
        
    if hall_id:
        return redirect(url_for('main.hall_details', hall_id=hall_id))
    return redirect(url_for('main.generic_catering'))

@main_bp.route('/decoration')
def generic_decoration():
    decorations = Decoration.query.all()
    hall_id = request.args.get('hall_id', '')
    return render_template('customer/decoration.html', decorations=decorations, hall_id=hall_id)

@main_bp.route('/decoration/select', methods=['POST'])
@login_required
def submit_decoration_selection():
    from flask import session
    decoration_id = request.form.get('decoration_id')
    hall_id = request.form.get('hall_id', '')
    if decoration_id:
        session['selected_decoration_id'] = int(decoration_id)
    flash('Decoration package selected! Now complete your booking.', 'success')
    if hall_id:
        return redirect(url_for('main.hall_details', hall_id=hall_id))
    return redirect(url_for('main.generic_decoration'))

# ---------------------------------------------------------------
# VENDORS  (public)
# ---------------------------------------------------------------
@main_bp.route('/vendors')
def view_vendors():
    category = request.args.get('category')
    if category:
        vendors = Vendor.query.filter_by(approved=True, category=category).all()
    else:
        vendors = Vendor.query.filter_by(approved=True).all()
    return render_template('customer/vendors.html', vendors=vendors, category=category)

@main_bp.route('/vendor/<int:vendor_id>')
def vendor_details(vendor_id):
    vendor = Vendor.query.get_or_404(vendor_id)
    reviews = [r for r in vendor.reviews if r.status == 'Approved'] if hasattr(vendor, 'reviews') else []
    return render_template('customer/vendor-details.html', vendor=vendor, reviews=reviews, booked_dates=[])

# ---------------------------------------------------------------
# AI RECOMMENDATIONS  (public)
# ---------------------------------------------------------------
@main_bp.route('/recommendations', methods=['GET', 'POST'])
def venue_recommendations():
    recommended_halls = []
    if request.method == 'POST':
        budget = request.form.get('budget', type=float)
        guest_count = request.form.get('guest_count', type=int)
        location = request.form.get('location', '')
        all_halls = Hall.query.filter_by(approved=True).all()
        scored = []
        for hall in all_halls:
            score = 0
            if guest_count and hall.capacity >= guest_count:
                score += 40
            if budget and hall.price <= budget:
                score += 30
            if location and location.lower() in (hall.location or '').lower():
                score += 30
            scored.append((hall, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        recommended_halls = [h for h, s in scored[:5]]
    return render_template('customer/recommendations.html', halls=recommended_halls, form_data=request.form)

# ---------------------------------------------------------------
# LOGGED-IN CUSTOMER AREA
# ---------------------------------------------------------------
@main_bp.route('/my-bookings')
@login_required
def my_bookings():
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
    return render_template('customer/dashboard.html', bookings=bookings,
                           today=today_str, stats=stats)

@main_bp.route('/my-events')
@login_required
def my_events():
    from wedding_v2.models import Event
    events = Event.query.filter_by(user_id=current_user.id).order_by(Event.date.asc()).all()
    total_guests = sum(e.guest_count or 0 for e in events)
    total_budget = sum(float(e.budget or 0) for e in events)
    return render_template('customer/events.html', events=events,
                           total_guests=total_guests, total_budget=total_budget)

@main_bp.route('/book-vendor/<int:vendor_id>', methods=['POST'])
@login_required
def book_vendor(vendor_id):
    booking_date = request.form.get('booking_date', '')
    vb = VendorBooking(vendor_id=vendor_id, user_id=current_user.id,
                       booking_date=booking_date, status='Confirmed')
    db.session.add(vb)
    db.session.commit()
    flash('Vendor booked successfully!', 'success')
    return redirect(url_for('main.my_bookings'))

@main_bp.route('/submit-review/<string:entity_type>/<int:entity_id>', methods=['POST'])
@login_required
def submit_review(entity_type, entity_id):
    flash('Review submitted!', 'success')
    return redirect(request.referrer or url_for('main.index'))

# ---------------------------------------------------------------
# NOTIFICATIONS
# ---------------------------------------------------------------
@main_bp.route('/notifications')
@login_required
def view_notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    return render_template('shared/notifications.html', notifications=notifs)

@main_bp.route('/notifications/read-all', methods=['POST'])
@login_required
def read_all_notifications():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    return redirect(url_for('main.view_notifications'))

@main_bp.route('/notifications/read/<int:notif_id>')
@login_required
def read_notification(notif_id):
    notif = Notification.query.get_or_404(notif_id)
    notif.is_read = True
    db.session.commit()
    return redirect(notif.link or url_for('main.view_notifications'))

# ---------------------------------------------------------------
# DASHBOARDS  (redirect shortcuts)
# ---------------------------------------------------------------
@main_bp.route('/customer/dashboard')
@login_required
def customer_dashboard():
    return redirect(url_for('main.my_bookings'))

@main_bp.route('/admin/dashboard')
@login_required
def admin_dashboard():
    return redirect(url_for('admin.dashboard'))

@main_bp.route('/owner/dashboard')
@login_required
def owner_dashboard():
    return redirect(url_for('owner.dashboard'))

@main_bp.route('/vendor/dashboard')
@login_required
def vendor_dashboard():
    return redirect(url_for('vendor.dashboard'))

# ---------------------------------------------------------------
# API
# ---------------------------------------------------------------
@main_bp.route('/api/states')
def api_states():
    states = State.query.all()
    return jsonify([{'id': s.id, 'name': s.name} for s in states])

@main_bp.route('/api/districts/<int:state_id>')
def api_districts(state_id):
    from wedding_v2.models import District
    districts = District.query.filter_by(state_id=state_id).all()
    return jsonify([{'id': d.id, 'name': d.name} for d in districts])

@main_bp.route('/location/state/<int:state_id>')
def location_state(state_id):
    halls = Hall.query.filter_by(approved=True).all()
    halls_json = json.dumps([
        {'id': h.id, 'name': h.name, 'location': h.location or '', 'price': h.price}
        for h in halls
    ])
    return render_template('customer/halls.html', halls=halls, halls_json=halls_json,
                           location_query='', max_price='', min_capacity='', google_api_key='')

@main_bp.route('/location/district/<int:district_id>')
def location_district(district_id):
    from wedding_v2.models import District, Mandal
    district = District.query.get_or_404(district_id)
    mandals = Mandal.query.filter_by(district_id=district_id).all()
    return render_template('customer/location_mandals.html', district=district, mandals=mandals)

@main_bp.route('/location/mandal/<int:mandal_id>')
def location_mandal(mandal_id):
    from wedding_v2.models import Mandal
    mandal = Mandal.query.get_or_404(mandal_id)
    halls = Hall.query.filter(Hall.approved==True, Hall.mandal_id==mandal_id).all()
    return render_template('customer/location_halls.html', mandal=mandal, halls=halls)

# ---------------------------------------------------------------
# BOOKING ACTIONS
# ---------------------------------------------------------------
@main_bp.route('/booking/<int:booking_id>')
@login_required
def booking_details(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    return render_template('customer/booking-details.html', booking=booking)

@main_bp.route('/booking/<int:booking_id>/cancel', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id == current_user.id and booking.status != 'Cancelled':
        booking.status = 'Cancelled'
        db.session.commit()
        flash('Booking cancelled successfully.', 'info')
    return redirect(url_for('main.my_bookings'))

@main_bp.route('/booking/<int:booking_id>/payment')
@login_required
def payment_page(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    total_amount = booking.hall.price
    if booking.catering:
        total_amount += booking.catering.price * 200
    if booking.decoration:
        total_amount += booking.decoration.price
    return render_template('customer/payment.html', booking=booking, total_amount=total_amount)

@main_bp.route('/booking/<int:booking_id>/process-payment', methods=['POST'])
@login_required
def process_payment(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    booking.status = 'Confirmed'
    db.session.commit()
    flash('Payment successful! Your booking is confirmed.', 'success')
    return redirect(url_for('main.booking_details', booking_id=booking_id))

# ---------------------------------------------------------------
# EVENT ACTIONS
# ---------------------------------------------------------------
@main_bp.route('/events/add', methods=['POST'])
@login_required
def add_event():
    from wedding_v2.models import Event
    event = Event(
        user_id=current_user.id,
        name=request.form.get('name', ''),
        event_type=request.form.get('event_type', 'Wedding'),
        date=request.form.get('date', ''),
        time=request.form.get('time', None),
        location=request.form.get('location', ''),
        guest_count=int(request.form.get('guest_count', 0) or 0),
        budget=float(request.form.get('budget', 0) or 0),
        notes=request.form.get('notes', ''),
    )
    db.session.add(event)
    db.session.commit()
    flash('Event added!', 'success')
    return redirect(url_for('main.my_events'))

@main_bp.route('/events/<int:event_id>/edit', methods=['POST'])
@login_required
def edit_event(event_id):
    from wedding_v2.models import Event
    event = Event.query.get_or_404(event_id)
    if event.user_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('main.my_events'))
    event.name = request.form.get('name', event.name)
    event.event_type = request.form.get('event_type', event.event_type)
    event.date = request.form.get('date', event.date)
    event.time = request.form.get('time', event.time)
    event.location = request.form.get('location', event.location)
    event.guest_count = int(request.form.get('guest_count', event.guest_count) or event.guest_count or 0)
    event.budget = float(request.form.get('budget', event.budget) or event.budget or 0)
    event.notes = request.form.get('notes', event.notes)
    db.session.commit()
    flash('Event updated!', 'success')
    return redirect(url_for('main.my_events'))

@main_bp.route('/events/<int:event_id>/delete', methods=['POST'])
@login_required
def delete_event(event_id):
    from wedding_v2.models import Event
    event = Event.query.get_or_404(event_id)
    if event.user_id == current_user.id:
        db.session.delete(event)
        db.session.commit()
        flash('Event deleted.', 'info')
    return redirect(url_for('main.my_events'))

# ---------------------------------------------------------------
# PROFILE
# ---------------------------------------------------------------
@main_bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    if request.method == 'POST':
        current_user.name = request.form.get('name', current_user.name)
        # Handle profile image upload
        img = request.files.get('profile_image')
        if img and img.filename:
            from flask import current_app
            from werkzeug.utils import secure_filename
            filename = secure_filename(img.filename)
            import os
            img.save(os.path.join(current_app.root_path,
                                  current_app.config.get('UPLOAD_FOLDER', 'static/uploads'),
                                  'users', filename))
            current_user.profile_image = filename
        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('main.edit_profile'))
    return render_template('customer/edit-profile.html')

@main_bp.route('/help-support')
@login_required
def help_support():
    return render_template('customer/help-support.html')

@main_bp.route('/invitation/<string:inv_id>')
def view_invitation(inv_id):
    invitation = Invitation.query.get_or_404(inv_id)
    template_file = f"invitation/{invitation.template_name}.html"
    return render_template(template_file, invitation=invitation)

@main_bp.route('/inspiration')
def inspiration_gallery():
    # Dynamically fetch all inspiration images mapping to their category
    from wedding_v2.models import Inspiration
    inspirations = Inspiration.query.all()
    return render_template('shared/inspiration.html', inspirations=inspirations)


@main_bp.route('/about')
def about():
    return render_template('shared/about.html')

@main_bp.route('/how-it-works')
def how_it_works():
    return render_template('shared/how_it_works.html')

@main_bp.route('/pricing')
def pricing():
    return render_template('shared/pricing.html')

@main_bp.route('/faq')
def faq():
    return render_template('shared/faq.html')

@main_bp.route('/contact')
def contact():
    return render_template('shared/contact.html')

@main_bp.route('/vendor-category/<string:category>')
def vendor_category(category):
    return render_template('shared/vendor_category.html', category=category.replace('-', ' ').title())

@main_bp.route('/booking/<int:booking_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_booking(booking_id):
    from flask import session
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.customer_dashboard'))

    halls = Hall.query.all()
    caterings = Catering.query.filter(~Catering.name.like('Custom Package%')).order_by(Catering.price.asc()).all()
    if booking.catering and booking.catering.name.startswith("Custom Package"):
        caterings = [booking.catering] + list(caterings)
    decorations = Decoration.query.all()

    # Calculate current booking total
    current_total = booking.hall.price
    if booking.catering:
        current_total += booking.catering.price * 200
    if booking.decoration:
        current_total += booking.decoration.price

    if request.method == 'POST':
        new_hall_id = int(request.form.get('hall_id'))
        new_booking_date = request.form.get('booking_date')
        new_catering_id = request.form.get('catering_id')
        new_decoration_id = request.form.get('decoration_id')
        new_catering_id = int(new_catering_id) if new_catering_id else None
        new_decoration_id = int(new_decoration_id) if new_decoration_id else None
        function_type = request.form.get('function_type')
        if function_type == 'Other':
            function_type = request.form.get('custom_function_type')
        host_names = request.form.get('host_names')

        # Check date conflict
        existing_booking = Booking.query.filter_by(hall_id=new_hall_id, booking_date=new_booking_date)\
            .filter(Booking.id != booking_id)\
            .filter(Booking.status.in_(['Pending', 'Confirmed'])).first()
        if existing_booking:
            flash(f'The selected hall is already booked on {new_booking_date}. Please choose another date.', 'danger')
            return redirect(url_for('main.edit_booking', booking_id=booking_id))

        # Calculate new total
        new_hall = Hall.query.get(new_hall_id)
        new_total = new_hall.price
        if new_catering_id:
            new_catering = Catering.query.get(new_catering_id)
            new_total += new_catering.price * 200
        if new_decoration_id:
            new_decoration = Decoration.query.get(new_decoration_id)
            new_total += new_decoration.price

        if new_total > current_total:
            # Store proposed changes in session
            session['pending_edit_booking'] = {
                'booking_id': booking_id,
                'hall_id': new_hall_id,
                'booking_date': new_booking_date,
                'catering_id': new_catering_id,
                'decoration_id': new_decoration_id,
                'function_type': function_type,
                'host_names': host_names,
                'additional_charge': new_total - current_total
            }
            return redirect(url_for('main.edit_booking_payment', booking_id=booking_id))
        else:
            # Update booking directly
            booking.hall_id = new_hall_id
            booking.booking_date = new_booking_date
            booking.catering_id = new_catering_id
            booking.decoration_id = new_decoration_id
            booking.function_type = function_type
            booking.host_names = host_names
            db.session.commit()

            if new_total < current_total:
                refund_amount = current_total - new_total
                flash(f'Booking updated successfully! A refund of ₹{refund_amount:,.0f} will be credited to your account within 2 weeks.', 'success')
            else:
                flash('Booking updated successfully!', 'success')
            return redirect(url_for('main.booking_details', booking_id=booking_id))

    return render_template('customer/edit-booking.html', booking=booking, halls=halls, caterings=caterings, decorations=decorations, current_total=current_total)

@main_bp.route('/booking/<int:booking_id>/edit-payment', methods=['GET', 'POST'])
@login_required
def edit_booking_payment(booking_id):
    from flask import session
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('main.customer_dashboard'))

    pending_edit = session.get('pending_edit_booking')
    if not pending_edit or pending_edit['booking_id'] != booking_id:
        flash('No pending changes to pay for.', 'warning')
        return redirect(url_for('main.booking_details', booking_id=booking_id))

    additional_charge = pending_edit['additional_charge']

    if request.method == 'POST':
        # Apply edits
        booking.hall_id = pending_edit['hall_id']
        booking.booking_date = pending_edit['booking_date']
        booking.catering_id = pending_edit['catering_id']
        booking.decoration_id = pending_edit['decoration_id']
        booking.function_type = pending_edit['function_type']
        booking.host_names = pending_edit['host_names']
        booking.status = 'Confirmed'
        db.session.commit()

        # Clear session
        session.pop('pending_edit_booking', None)

        flash(f'Payment of ₹{additional_charge:,.0f} successful! Booking changes confirmed.', 'success')
        return redirect(url_for('main.booking_details', booking_id=booking_id))

    return render_template('customer/edit-payment.html', booking=booking, additional_charge=additional_charge)
