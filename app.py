"""
Smart Wedding - Main Entry Point
Run with: python app.py
"""
import os
import shutil
import sys
import traceback
from datetime import datetime

# --- BOOT LOGGING ---
IS_VERCEL = bool(os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV'))
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
LOG_FILE = '/tmp/RUN_LOG.txt' if IS_VERCEL else os.path.join(BASE_DIR, "RUN_LOG.txt")

def log(msg):
    line = f"[{datetime.now()}] {msg}\n"
    try:
        with open(LOG_FILE, "a") as f:
            f.write(line)
    except OSError:
        pass
    print(line.strip())

try:
    with open(LOG_FILE, "w") as f:
        f.write(f"=== RUN.PY STARTUP {datetime.now()} ===\n")
except OSError:
    pass

log("Loading modular app package...")

try:
    from wedding_v2 import create_app, db
    from wedding_v2.models import User, Hall, Catering, Decoration, State, District
    from werkzeug.security import generate_password_hash
    log("App package loaded OK.")
except Exception as e:
    log(f"FATAL IMPORT ERROR: {e}")
    log(traceback.format_exc())
    sys.exit(1)

app = create_app()

# ------------------------------------------------------------------
# Database Setup & Seeding
# ------------------------------------------------------------------
def seed_states():
    indian_states = [
        "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
        "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
        "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
        "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
        "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
        "Delhi", "Jammu and Kashmir", "Chandigarh", "Puducherry"
    ]
    for name in indian_states:
        if not State.query.filter_by(name=name).first():
            db.session.add(State(name=name))
    db.session.commit()

def setup_db():
    with app.app_context():
        db.create_all()
        log("Database tables created.")
        seed_states()
        if User.query.count() == 0:
            hashed = generate_password_hash('admin123', method='pbkdf2:sha256')
            admin = User(name='Admin', email='admin@example.com', password=hashed, role='admin')
            cust_pw = generate_password_hash('customer123', method='pbkdf2:sha256')
            customer = User(name='Demo Customer', email='customer@example.com', password=cust_pw, role='customer')
            owner_pw = generate_password_hash('owner123', method='pbkdf2:sha256')
            owner = User(name='Hall Owner', email='owner@example.com', password=owner_pw, role='owner')
            db.session.add_all([admin, customer, owner])
            db.session.commit()
            log("Default users created: admin@example.com / admin123")

            h1 = Hall(owner_id=owner.id,
                      name='Rudra Banquet Hall & Outdoor Catering',
                      location='Andheri West, Mumbai',
                      price=150000.0, capacity=1000,
                      description='Luxurious grand ballroom and event space.',
                      image='https://res.cloudinary.com/djjbplhl2/image/upload/v1769517069/the-grand-ballroom-banquet_ung6gx.jpg',
                      approved=True)
            db.session.add(h1)
            db.session.commit()
            log("Sample hall seeded.")

        if Catering.query.filter(~Catering.name.like('Custom Package%')).count() == 0:
            # Veg Packages
            c1 = Catering(name='Silver Package', menu_type='veg', price=450.0,
                          description='A delightful vegetarian spread.',
                          features="Fresh Fruit Punch\nPaneer Tikka Starter\nVeg Pulao & Dal Tadka\nVanilla Ice Cream",
                          image='https://images.unsplash.com/photo-1548943487-a2e4e43b4852?w=800&q=80')
            c2 = Catering(name='Gold Package', menu_type='veg', price=750.0,
                          description='Premium vegetarian buffet.',
                          features="2 Veg Welcome Drinks\nVeg Spring Rolls & Paneer Tikka\nPaneer Butter Masala & Veg Biryani\nGulab Jamun & Ice Cream",
                          image='https://images.unsplash.com/photo-1555244162-803834f70033?w=800&q=80')
            c3 = Catering(name='Platinum Package', menu_type='veg', price=1200.0,
                          description='Ultimate grand luxury vegetarian catering.',
                          features="Unlimited Veg Mocktails\nLive Pasta Counter\n3 Veg Starters & 2 Mains\nExotic Sweets & Desserts",
                          image='https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=800&q=80')

            # Non-Veg Packages
            c4 = Catering(name='Silver Package', menu_type='non-veg', price=550.0,
                          description='Delightful non-vegetarian menu.',
                          features="Welcome Drink\nChicken Tikka Starter\nChicken Biryani & Raitha\nVanilla Ice Cream",
                          image='https://images.unsplash.com/photo-1548943487-a2e4e43b4852?w=800&q=80')
            c5 = Catering(name='Gold Package', menu_type='non-veg', price=950.0,
                          description='Premium vegetarian and non-vegetarian buffet.',
                          features="2 Welcome Drinks\nChicken Tikka & Fish Fry\nMutton Rogan Josh & Chicken Biryani\nDouble Ka Meetha & Ice Cream",
                          image='https://images.unsplash.com/photo-1555244162-803834f70033?w=800&q=80')
            c6 = Catering(name='Platinum Package', menu_type='non-veg', price=1500.0,
                          description='Ultimate grand luxury catering with live non-veg counters.',
                          features="Premium Mocktails\nLive Chicken Shawarma Counter\n3 Non-Veg Starters & 3 Mains\nExotic Dessert & Fruit Salad",
                          image='https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=800&q=80')

            db.session.add_all([c1, c2, c3, c4, c5, c6])
            db.session.commit()
            log("Sample catering packages seeded.")

        if Decoration.query.count() == 0:
            d1 = Decoration(name='Essential Elegance', subtitle='Beautiful basics', price=75000.0,
                            image='https://res.cloudinary.com/djjbplhl2/image/upload/v1769763940/Sindhu-Nikhilesh-Wedding-Banner_xo74jb.jpg',
                            features="Stage backdrop\nFloral arrangements", is_popular=False)
            d2 = Decoration(name='Royal Palace', subtitle='Premium traditional feel', price=150000.0,
                            image='https://res.cloudinary.com/djjbplhl2/image/upload/v1769428016/decoration_gwnqq1.jpg',
                            features="Grand entrance arch\nRoyal stage lighting\nFloral walkways", is_popular=True)
            d3 = Decoration(name='Dream Theme', subtitle='Ultimate modern setup', price=250000.0,
                            image='https://images.unsplash.com/photo-1519741497674-611481863552?w=800&q=80',
                            features="Exotic glass walkways\nModern thematic backdrops\nFairy lights canopy", is_popular=False)
            db.session.add_all([d1, d2, d3])
            db.session.commit()
            log("Sample decoration packages seeded.")

def _prepare_vercel_sqlite():
    """Copy bundled SQLite DB to writable /tmp on Vercel if no DATABASE_URL is set."""
    if not IS_VERCEL or os.environ.get('DATABASE_URL'):
        return
    tmp_db = '/tmp/smartwedding.db'
    bundled_db = os.path.join(BASE_DIR, 'instance', 'smartwedding.db')
    if not os.path.exists(tmp_db) and os.path.exists(bundled_db):
        try:
            shutil.copy2(bundled_db, tmp_db)
            log("Copied bundled database to /tmp/smartwedding.db.")
        except OSError as e:
            log(f"Could not copy bundled database: {e}")

# ------------------------------------------------------------------
# Startup
# ------------------------------------------------------------------
if IS_VERCEL:
    _prepare_vercel_sqlite()
    setup_db()

if __name__ == '__main__':
    try:
        setup_db()
        port = 5001
        log(f"Starting Flask on http://127.0.0.1:{port}")
        app.run(debug=True, port=port, host='127.0.0.1')
    except Exception as e:
        log(f"CRITICAL STARTUP ERROR: {e}")
        log(traceback.format_exc())
