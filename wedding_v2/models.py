from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from flask import current_app

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'admin', 'owner', 'customer', 'vendor'
    profile_image = db.Column(db.String(200), default='default.png')
    halls = db.relationship('Hall', backref='owner', lazy=True)
    bookings = db.relationship('Booking', backref='customer', lazy=True)
    events = db.relationship('Event', backref='customer', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True, order_by="desc(Notification.created_at)")
    invitations = db.relationship('Invitation', backref='user', lazy=True)

import uuid

class Invitation(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    template_name = db.Column(db.String(50), nullable=False, default='template1')
    couple_name = db.Column(db.String(200), nullable=False)
    event_date = db.Column(db.String(50), nullable=False)
    venue = db.Column(db.String(200), nullable=False)
    stream_link = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    link = db.Column(db.String(200), nullable=True)

class Hall(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(200), nullable=True, default='Mumbai, Maharashtra')
    price = db.Column(db.Float, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(200), nullable=True)
    approved = db.Column(db.Boolean, default=False)
    average_rating = db.Column(db.Float, default=0.0)
    virtual_tour_url = db.Column(db.String(500), nullable=True)
    seating_arrangement_image = db.Column(db.String(200), nullable=True)
    contact_number = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    mandal_id = db.Column(db.Integer, db.ForeignKey('mandal.id'), nullable=True)
    bookings = db.relationship('Booking', backref='hall', lazy=True)
    reviews = db.relationship('HallReview', backref='hall', lazy=True)

class HallReview(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    hall_id = db.Column(db.Integer, db.ForeignKey('hall.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Pending') # Pending, Approved, Rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='hall_reviews', lazy=True)

class State(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    districts = db.relationship('District', backref='state', lazy=True)

class District(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    state_id = db.Column(db.Integer, db.ForeignKey('state.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    mandals = db.relationship('Mandal', backref='district', lazy=True)

class Mandal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    district_id = db.Column(db.Integer, db.ForeignKey('district.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    halls = db.relationship('Hall', backref='mandal', lazy=True)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    hall_id = db.Column(db.Integer, db.ForeignKey('hall.id'), nullable=False)
    booking_date = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='Pending') # Pending, Confirmed, Cancelled
    catering_id = db.Column(db.Integer, db.ForeignKey('catering.id'), nullable=True)
    decoration_id = db.Column(db.Integer, db.ForeignKey('decoration.id'), nullable=True)
    function_type = db.Column(db.String(100), nullable=True)
    host_names = db.Column(db.String(200), nullable=True)

    @property
    def formatted_date(self):
        try:
            d = datetime.strptime(self.booking_date, '%Y-%m-%d')
            return d.strftime('%d %b, %Y')
        except ValueError:
            return self.booking_date

class Catering(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    menu_type = db.Column(db.String(20), default='veg') # 'veg' or 'non-veg'
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)
    features = db.Column(db.Text, nullable=True)
    image = db.Column(db.String(200), nullable=True)
    average_rating = db.Column(db.Float, default=0.0)
    bookings = db.relationship('Booking', backref='catering', lazy=True)
    reviews = db.relationship('CateringReview', backref='catering', lazy=True)

class CateringReview(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    catering_id = db.Column(db.Integer, db.ForeignKey('catering.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='catering_reviews', lazy=True)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    event_type = db.Column(db.String(50), nullable=False) # Engagement, Mehendi, Haldi, Wedding, Reception
    date = db.Column(db.String(50), nullable=False)
    time = db.Column(db.String(50), nullable=True)
    location = db.Column(db.String(200), nullable=True)
    guest_count = db.Column(db.Integer, default=0)
    budget = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def formatted_date(self):
        try:
            d = datetime.strptime(self.date, '%Y-%m-%d')
            return d.strftime('%d %b, %Y')
        except ValueError:
            return self.date

class Decoration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    subtitle = db.Column(db.String(200), nullable=True)
    price = db.Column(db.Float, nullable=False)
    features = db.Column(db.Text, nullable=True) # Stored as clear text separated by newlines
    image = db.Column(db.String(200), nullable=True)
    is_popular = db.Column(db.Boolean, default=False)
    average_rating = db.Column(db.Float, default=0.0)
    bookings = db.relationship('Booking', backref='decoration', lazy=True)
    reviews = db.relationship('DecorationReview', backref='decoration', lazy=True)

class DecorationReview(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    decoration_id = db.Column(db.Integer, db.ForeignKey('decoration.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='decoration_reviews', lazy=True)

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), default='Online/Card')
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Completed')

    booking = db.relationship('Booking', backref='payment', lazy=True)

class Vendor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(200), nullable=True)
    portfolio = db.Column(db.Text, nullable=True) # JSON or comma separated URLs
    average_rating = db.Column(db.Float, default=0.0)
    is_active = db.Column(db.Boolean, default=True)
    approved = db.Column(db.Boolean, default=False)
    contact_number = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    reviews = db.relationship('VendorReview', backref='vendor', lazy=True)
    bookings = db.relationship('VendorBooking', backref='vendor', lazy=True)

class VendorReview(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendor.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='vendor_reviews', lazy=True)

class VendorBooking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendor.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    booking_date = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='Confirmed')
    customer = db.relationship('User', backref='vendor_bookings', lazy=True)

class Inspiration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False) # 'Decoration', 'Mandap', 'Theme', 'Dress'
    title = db.Column(db.String(200), nullable=False)
    image_url = db.Column(db.String(500), nullable=False)

