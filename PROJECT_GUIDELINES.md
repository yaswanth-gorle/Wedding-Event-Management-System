# Project Guidelines & Technical Reference: Smart Wedding Management System

Welcome to the **Smart Wedding Management System** documentation. This file serves as a comprehensive developer reference outlining the system architecture, database schema, design system, key user flows, execution steps, and verification procedures.

---

## 1. Project Overview & Architecture

The **Smart Wedding Management System** is a premium, feature-rich web application built with a Flask backend and a highly polished CSS frontend. It allows:
- **Customers**: To view, book, and edit hall reservations, customize catering packages, select decoration themes, manage invitations, view details of events, and browse vendors.
- **Hall Owners**: To manage hall details, pricing, availability, and bookings.
- **Vendors**: To list services (photography, make-up, music, etc.) and handle requests.
- **Admins**: To oversee the entire ecosystem, verify vendors/halls, and view comprehensive system stats.

### Core Architecture
The application uses a modular Flask configuration.
- **`app.py`**: Initializes the Flask server, registers Blueprints, and binds the SQLAlchemy database context.
- **`config.py`**: Contains standard settings, including session configuration, secret keys, and file upload directories.
- **`wedding_v2/`**: Contains the modularized application code.
  - **`models.py`**: Defines all SQLite models mapped using SQLAlchemy ORM.
  - **`routes/`**: Contains Blueprint route files organized by role:
    - `auth.py`: Standard signup, login, 2FA OTP verification, logout, and password recovery.
    - `customer.py`: Customer dashboard, vendor browsing, invitation maker, and feedback.
    - `main.py`: Core routing including hall searches, detail views, custom catering menu, booking submissions, booking edit wizard, payments, and receipts.
    - `admin.py`: Admin console, user lists, verification queues, and booking audits.
    - `owner.py`: Hall management dashboard, slot availability configurations, and bookings.
    - `vendor.py`: Vendor portal for managing service listings and booking requests.

---

## 2. Technology Stack & Key Dependencies

- **Backend**: Python 3.11 with **Flask**, **Flask-SQLAlchemy**, and **Flask-Session**.
- **Database**: SQLite database stored in the `instance/` folder as `smartwedding.db`.
- **Frontend**:
  - Semantic HTML5 templates rendered dynamically via Jinja2.
  - Custom Vanilla CSS styled using a premium Dark Gold theme (`static/css/style.css`).
  - [FullCalendar.js](https://fullcalendar.io/) integrated on hall pages to display live booking schedules.
  - [FontAwesome 5 Icons](https://fontawesome.com/) for rich modern icons.

---

## 3. Database Schema & Relationships

The database models are located in [models.py](file:///c:/Users/LENOVO/OneDrive/Desktop/Wedding_Management/wedding_v2/models.py). The relationships are defined as follows:

- **State** $\rightarrow$ **District** $\rightarrow$ **Mandal**: A cascading hierarchical model for wedding hall locations.
- **User**: Represents any actor in the system (`role` can be `customer`, `admin`, `hall_owner`, or `vendor`).
- **Hall**: Represents a wedding venue listed by a `hall_owner`. Includes capacity, price, location description, and a relationship to dynamic coordinates.
- **Booking**: Links a `User` (customer) and `Hall` with event details:
  - `booking_date`: Day of event reservation.
  - `status`: `Pending`, `Confirmed`, or `Cancelled`.
  - `catering_id` & `decoration_id`: Optional links to chosen packages.
  - `function_type`: Type of event (e.g. Wedding, Reception, Sangeet, Mehendi).
  - `host_names`: Names of hosts or the couple (e.g., Groom Name & Bride Name).
  - `total_price` & `paid_amount`: Tracks billing states for audits and edit refunds/dues.
- **Catering**: Standard predefined or user-customized food packages. Includes flags for Veg/Non-Veg.
- **Decoration**: Package details, theme name, and pricing.
- **VendorService**: Service listings mapped to a specific `vendor` user.

---

## 4. Key Developer & User Flows

### A. 2FA Authentication Flow
1. **Credentials**: The user logs in via the login page.
2. **OTP Generation**: The server generates a 6-digit random code and prints it to the console terminal (simulating an SMS/Email gateway):
   `>>> [2FA] Login OTP for user@example.com is: XXXXXX`
3. **Verification**: The user is redirected to `/login-verify` to submit the OTP. Once verified, the user is logged into their dashboard.

### B. Multi-Step Booking Wizard
When a customer decides to book a hall:
1. **Step 1: Select Date**: Interactive calendar blocks past and already booked dates.
2. **Step 2: Add-Ons**: Selection of catering menus (Standard Veg/Non-Veg, or Custom Menu) and decoration packages.
3. **Step 3: Event Details**: Input the type of function (Wedding, Engagement, Sangeet, Reception, or Corporate) and host names (e.g., Bride & Groom names).
4. **Step 4: Interactive Review**: Displays all choices. Each section features an **"Edit"** link that lets the user jump back to that step dynamically, modifying choices before confirmation.

### C. Custom Catering Menu Maker
Accessed via `/catering/customizer`:
- **Dynamic Filtering**: A JavaScript-driven search bar updates menu items instantly.
- **Dietary Filter**: Tab switches between "Veg" and "Non-Veg". Switching to Veg automatically hides and deselects Non-Veg items.
- **Live Estimate**: Displays a summary sidebar calculating the total price per plate in real-time.
- **Automatic Meat Detection**: The backend checks for ingredients like `Chicken`, `Mutton`, `Fish`, or `Prawns` to automatically label the custom package as Veg or Non-Veg.

### D. Booking Modification Rules (Upgrades & Refunds)
If a user clicks **Edit Booking** on their dashboard or invoice page:
- **Upgrade (Cost Increase)**: If the edited selections cost more than the original booking:
  - The booking is modified.
  - The user is redirected to an upgraded checkout screen (`/booking/<id>/edit-payment`) to pay the difference.
- **Downgrade (Cost Decrease)**: If the edited selections cost less:
  - The new lower price is applied.
  - The difference is flagged, and a confirmation shows a notice: *"Refund of Rs. XXX will be credited back to your account within 2 weeks."*

---

## 5. Development & Setup Guide

### Prerequisites
- Python 3.11+
- pip (Python package installer)

### Setup Steps
1. **Clone & Navigate**:
   ```powershell
   cd c:\Users\LENOVO\OneDrive\Desktop\Wedding_Management
   ```
2. **Install Dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Initialize Database & Seed Data**:
   Ensure lookup tables (states, districts, mandals) are seeded:
   ```powershell
   python seed_locations.py
   ```
   To seed mock halls, users, and vendor listings for verification:
   ```powershell
   python seed_inspiration.py
   ```
4. **Run the Dev Server**:
   ```powershell
   python app.py
   ```
   The application will be served at **`http://127.0.0.1:5001`**.

---

## 6. Integration Test Suite

The system includes specialized automated integration test scripts in the `scratch/` directory. Developers should execute these to ensure no regressions:

- **`scratch/test_custom_catering.py`**: Verifies login authentication, 2FA OTP extraction, custom menu plate-cost calculations, and booking persistence.
- **`scratch/test_new_items.py`**: Tests menu customizer item updates (including Veg/Non-Veg keyword filters and price mappings).
- **`scratch/test_booking_wizard.py`**: Ensures the multi-step form wizard correctly binds function types and host names during submission.
- **`scratch/test_edit_booking.py`**: Runs through booking upgrade and downgrade checkout procedures, checking correct redirection and refund message outputs.

To run the complete test pipeline:
```powershell
python scratch/test_custom_catering.py
python scratch/test_new_items.py
python scratch/test_booking_wizard.py
python scratch/test_edit_booking.py
```
If all tests print successful logs, the application is stable.
