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
    from wedding_v2.models import Booking, User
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

# 4. Book Hall with function type and names
print("4. Submitting booking with function type 'Reception' and host names 'Rahul & Sneha'...")
data_book = {
    "booking_date": "2027-06-20",
    "function_type": "Reception",
    "host_names": "Rahul & Sneha"
}
res_book = session.post(url_hall_book, data=data_book, allow_redirects=False)
print("  Response status code (should be 302 redirect):", res_book.status_code)
print("  Redirect location:", res_book.headers.get("Location"))

# 5. Verify database columns
print("5. Verifying booking in database...")
with app.app_context():
    last_booking = Booking.query.filter_by(user_id=user_id).order_by(Booking.id.desc()).first()
    print("  Booking ID:", last_booking.id)
    print("  Booking Date:", last_booking.booking_date)
    print("  Function Type:", last_booking.function_type)
    print("  Host Names:", last_booking.host_names)
    
    assert last_booking.function_type == "Reception", "Error: function_type was not set correctly!"
    assert last_booking.host_names == "Rahul & Sneha", "Error: host_names was not set correctly!"
    print("  Database assertions passed successfully.")

# 6. Fetch payment page HTML to verify details
print("6. Fetching payment page HTML...")
res_pay = session.get(f"http://127.0.0.1:5001/booking/{last_booking.id}/payment")
if "Event:</strong> Reception" in res_pay.text and "Hosts:</strong> Rahul &amp; Sneha" in res_pay.text:
    print("  Success: Function details found on payment page!")
else:
    print("  Error: Function details NOT found on payment page!")
    sys.exit(1)

# 7. Fetch booking details page HTML to verify details
print("7. Fetching booking details page HTML...")
res_details = session.get(f"http://127.0.0.1:5001/booking/{last_booking.id}")
if "Type of Function:</div>" in res_details.text and "Reception" in res_details.text and "Rahul &amp; Sneha" in res_details.text:
    print("  Success: Function details found on booking details receipt page!")
else:
    print("  Error: Function details NOT found on booking details receipt page!")
    sys.exit(1)

print("All tests completed successfully!")
