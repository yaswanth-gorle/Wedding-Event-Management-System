import requests
import re
import time
import sys
import os
sys.path.append(os.getcwd())

from app import create_app
app = create_app()

user_id = None

# Clean up previous test bookings to avoid date collision and ensure fresh state
print("Cleaning up previous bookings for test user...")
with app.app_context():
    from wedding_v2.models import Booking, User, Catering
    from app import db
    user = User.query.filter_by(email="customer@example.com").first()
    if user:
        user_id = user.id
        Booking.query.filter_by(user_id=user_id).delete()
        db.session.commit()
        print(f"  Cleaned up existing bookings. User ID: {user_id}")

if not user_id:
    print("Error: test user customer@example.com not found!")
    sys.exit(1)

url_login = "http://127.0.0.1:5001/login"
url_verify = "http://127.0.0.1:5001/login-verify"
url_catering_select = "http://127.0.0.1:5001/catering/select"
url_hall_book = "http://127.0.0.1:5001/hall/1"
log_path = r"C:\Users\LENOVO\.gemini\antigravity\brain\53979642-357e-4d49-baf2-0caea462aefa\.system_generated\tasks\task-997.log"

session = requests.Session()

# 1. Login
print("1. Sending login credentials...")
data_login = {"email": "customer@example.com", "password": "customer123"}
headers = {"X-Requested-With": "XMLHttpRequest"}
res1 = session.post(url_login, data=data_login, headers=headers)

time.sleep(1.5)

# 2. Extract OTP
print("2. Extracting OTP...")
with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
    logs = f.read()

matches = re.findall(r">>> \[2FA\] Login OTP for customer@example.com: (\d{6})", logs)
if not matches:
    print("Failed to find OTP!")
    sys.exit(1)
otp = matches[-1]

# 3. Verify OTP
print("3. Verifying OTP...")
res2 = session.post(url_verify, data={"otp": otp}, headers=headers)

# 4. Test Case A: Custom Selection with Non-Veg (Prawns)
print("4. Testing Case A: Custom package with Prawns Pepper Fry (non-veg)...")
data_catering_a = {
    "hall_id": "1",
    "is_custom": "true",
    "custom_price": "350",
    "custom_items": "Sesame Honey Chilli Potato, Prawns Pepper Fry, Badam Milk"
}
res_a = session.post(url_catering_select, data=data_catering_a)

# Book hall for Case A
booking_date_a = "2027-05-10"
res_book_a = session.post(url_hall_book, data={"booking_date": booking_date_a})
print("  Booking A status:", res_book_a.status_code)

# Verify in DB
with app.app_context():
    last_booking = Booking.query.filter_by(user_id=user_id).order_by(Booking.id.desc()).first()
    
    print(f"  Selected items: {last_booking.catering.description}")
    print(f"  Detected type (should be non-veg): {last_booking.catering.menu_type}")
    print(f"  Price per plate: Rs.{last_booking.catering.price}")
    
    assert last_booking.catering.menu_type == "non-veg", "Error: Type should be non-veg!"
    assert last_booking.catering.price == 350.0, "Error: Price should be 350!"
    print("  Case A assertions passed successfully.")

# 5. Test Case B: Custom Selection with all Veg items
print("5. Testing Case B: Custom package with all Vegetarian items...")
data_catering_b = {
    "hall_id": "1",
    "is_custom": "true",
    "custom_price": "435",
    "custom_items": "Mushroom Duplex, Malai Kofta, Chocolate Lava Cake, Blue Lagoon Mocktail"
}
res_b = session.post(url_catering_select, data=data_catering_b)

# Book hall for Case B
booking_date_b = "2027-05-11"
res_book_b = session.post(url_hall_book, data={"booking_date": booking_date_b})
print("  Booking B status:", res_book_b.status_code)

with app.app_context():
    last_booking = Booking.query.filter_by(user_id=user_id).order_by(Booking.id.desc()).first()
    
    print(f"  Selected items: {last_booking.catering.description}")
    print(f"  Detected type (should be veg): {last_booking.catering.menu_type}")
    print(f"  Price per plate: Rs.{last_booking.catering.price}")
    
    assert last_booking.catering.menu_type == "veg", "Error: Type should be veg!"
    assert last_booking.catering.price == 435.0, "Error: Price should be 435!"
    print("  Case B assertions passed successfully.")

print("All tests completed successfully!")
