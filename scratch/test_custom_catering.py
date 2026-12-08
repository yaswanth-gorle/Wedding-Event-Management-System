import requests
import re
import time
import sys
import os
sys.path.append(os.getcwd())

url_login = "http://127.0.0.1:5001/login"
url_verify = "http://127.0.0.1:5001/login-verify"
url_catering_select = "http://127.0.0.1:5001/catering/select"
url_hall_book = "http://127.0.0.1:5001/hall/1"
log_path = r"C:\Users\LENOVO\.gemini\antigravity\brain\53979642-357e-4d49-baf2-0caea462aefa\.system_generated\tasks\task-997.log"

session = requests.Session()

# 1. Post to login
data_login = {
    "email": "customer@example.com",
    "password": "customer123"
}
headers = {
    "X-Requested-With": "XMLHttpRequest"
}

print("1. Sending login credentials...")
res1 = session.post(url_login, data=data_login, headers=headers)
print("  Response status:", res1.status_code)
print("  Response json:", res1.json())

# Wait a second for log write
time.sleep(1.5)

# 2. Extract OTP from logs
print("2. Reading OTP from logs...")
with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
    logs = f.read()

matches = re.findall(r">>> \[2FA\] Login OTP for customer@example.com: (\d{6})", logs)
if not matches:
    print("  Failed to find OTP in logs!")
    sys.exit(1)

otp = matches[-1]
print("  Extracted OTP:", otp)

# 3. Post to verify
print("3. Submitting OTP to verify...")
data_verify = {
    "otp": otp
}
res2 = session.post(url_verify, data=data_verify, headers=headers)
print("  Response status:", res2.status_code)
print("  Response json:", res2.json())

# 4. Post custom catering selection
print("4. Selecting custom catering package...")
# Selected custom items: Paneer Tikka (100) + Dal Makhani (120) + Rasmalai (80) = ₹300 per plate
data_catering = {
    "hall_id": "1",
    "is_custom": "true",
    "custom_price": "300",
    "custom_items": "Paneer Tikka, Dal Makhani, Rasmalai"
}
res3 = session.post(url_catering_select, data=data_catering)
print("  Response status:", res3.status_code)

# 5. Book the hall
print("5. Booking Rudra Banquet Hall...")
booking_date = f"2026-12-{int(time.time()) % 28 + 1:02d}"
data_book = {
    "booking_date": booking_date
}
res4 = session.post(url_hall_book, data=data_book)
print("  Response status:", res4.status_code)

# 6. Verify booking detail values
print("6. Getting last booking details...")
# Retrieve bookings list to find last booking ID
from app import create_app
app = create_app()
with app.app_context():
    from wedding_v2.models import Booking, User
    user = User.query.filter_by(email="customer@example.com").first()
    bookings = Booking.query.filter_by(user_id=user.id).order_by(Booking.id.desc()).all()
    if not bookings:
        print("  Error: No bookings found!")
        sys.exit(1)
        
    last_booking = bookings[0]
    print(f"  Booking ID: {last_booking.id}")
    print(f"  Hall: {last_booking.hall.name} (Price: Rs.{last_booking.hall.price})")
    print(f"  Catering: {last_booking.catering.name.replace(chr(8377), 'Rs.')} (Price: Rs.{last_booking.catering.price})")
    print(f"  Catering Description: {last_booking.catering.description}")
    
    # Calculate expected total
    expected_total = last_booking.hall.price + (last_booking.catering.price * 200)
    print(f"  Expected Total for 200 guests: Rs.{expected_total:,.0f}")
    
    # Let's verify dashboard stats calculation
    completed_bookings = [b for b in bookings if b.status == 'Confirmed']
    spent = sum(float(b.hall.price) + (float(b.catering.price) * 200 if b.catering else 0) + (float(b.decoration.price) if b.decoration else 0) for b in bookings if b.status == 'Confirmed' and b.hall)
    print(f"  Dashboard Spent Stat: Rs.{spent:,.0f}")

# 7. Verify payment page html contains the correct total price
print("7. Fetching payment page HTML to verify total amount...")
res5 = session.get(f"http://127.0.0.1:5001/booking/{last_booking.id}/payment")
if "210,000" in res5.text:
    print("  Success: Total amount Rs.210,000 found on the payment page!")
else:
    print("  Error: Total amount Rs.210,000 NOT found on the payment page!")
    sys.exit(1)
    
print("Test completed successfully.")
