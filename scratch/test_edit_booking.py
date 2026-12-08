import requests
import re
import time
import sys
import os
sys.path.append(os.getcwd())

from app import create_app
app = create_app()

user_id = None

# Clean up previous test bookings to ensure fresh state
print("Cleaning up previous bookings for test user...")
with app.app_context():
    from wedding_v2.models import Booking, User, Catering, Decoration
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

# 4. Set selections in session first
print("4. Pre-selecting Catering & Decoration packages in session...")
with app.app_context():
    # Silver Veg (usually ID 1)
    catering = Catering.query.filter_by(menu_type='veg').first()
    # Tier 1 Decoration (usually ID 1)
    decoration = Decoration.query.first()
    
    cat_id = catering.id if catering else 1
    dec_id = decoration.id if decoration else 1

session.post("http://127.0.0.1:5001/catering/select", data={"catering_id": str(cat_id), "is_custom": "false"})
session.post("http://127.0.0.1:5001/decoration/select", data={"decoration_id": str(dec_id)})

# 5. Book Rudra Banquet Hall (Price: 150,000)
print("5. Making initial booking...")
# Total: 150,000 + (catering * 200) + decoration
res_book = session.post(url_hall_book, data={"booking_date": "2027-08-10", "function_type": "Wedding", "host_names": "Rohan & Priya"})

with app.app_context():
    booking = Booking.query.filter_by(user_id=user_id).order_by(Booking.id.desc()).first()
    booking_id = booking.id
    orig_total = booking.hall.price + (booking.catering.price * 200) + booking.decoration.price
    print(f"  Initial Booking ID: {booking_id}")
    print(f"  Initial Booking Price Total: Rs.{orig_total:,.0f}")

# 6. Test Case A: Edit booking to a cheaper Hall (e.g. Radhika Bhuvan, ID 2, Price: 100,000)
print("6. Testing Case A: Downgrading venue (expecting refund)...")
url_edit = f"http://127.0.0.1:5001/booking/{booking_id}/edit"
data_edit_down = {
    "hall_id": "2", # Radhika Bhuvan (100,000)
    "booking_date": "2027-08-10",
    "catering_id": str(cat_id),
    "decoration_id": str(dec_id),
    "function_type": "Wedding",
    "host_names": "Rohan & Priya"
}
res_edit_down = session.post(url_edit, data=data_edit_down, allow_redirects=False)
print("  Response status code:", res_edit_down.status_code)
# It should redirect directly to booking details (because price decreased, no payment needed)
print("  Redirect location:", res_edit_down.headers.get("Location"))
assert res_edit_down.headers.get("Location") == f"/booking/{booking_id}", "Error: Should redirect to booking details page!"

# Follow redirect and verify refund flash message
res_details = session.get(f"http://127.0.0.1:5001/booking/{booking_id}")
if "will be credited to your account within 2 weeks" in res_details.text:
    print("  Success: Refund notification message found in response HTML!")
else:
    print("  Error: Refund notification NOT found!")
    sys.exit(1)

# 7. Test Case B: Edit booking to a more expensive decoration package (e.g. Tier 3, ID 3, Price: 50,000)
print("7. Testing Case B: Upgrading decoration (expecting additional pay redirect)...")
with app.app_context():
    dec_expensive = Decoration.query.order_by(Decoration.price.desc()).first()
    dec_exp_id = dec_expensive.id
    dec_exp_price = dec_expensive.price

data_edit_up = {
    "hall_id": "2", # Radhika Bhuvan (100,000)
    "booking_date": "2027-08-10",
    "catering_id": str(cat_id),
    "decoration_id": str(dec_exp_id), # Upgrade dec
    "function_type": "Wedding",
    "host_names": "Rohan & Priya"
}
res_edit_up = session.post(url_edit, data=data_edit_up, allow_redirects=False)
print("  Response status code:", res_edit_up.status_code)
print("  Redirect location:", res_edit_up.headers.get("Location"))
assert res_edit_up.headers.get("Location") == f"/booking/{booking_id}/edit-payment", "Error: Should redirect to edit-payment page!"

# 8. Post payment for additional charge
print("8. Submitting payment for difference amount...")
url_pay_diff = f"http://127.0.0.1:5001/booking/{booking_id}/edit-payment"
res_pay_diff = session.post(url_pay_diff, data={})
print("  Response status code:", res_pay_diff.status_code)
print("  Redirect location:", res_pay_diff.headers.get("Location"))

with app.app_context():
    updated_booking = Booking.query.get(booking_id)
    print("  Final Decoration ID:", updated_booking.decoration_id)
    assert updated_booking.decoration_id == dec_exp_id, "Error: Booking decoration was not updated!"
    print("  Upgrade assertions passed successfully.")

print("All tests completed successfully!")
