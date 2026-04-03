# SwiftPark AI 🚗🅿️
**Smart Multi-Site Parking Management System**

SwiftPark AI is a high-performance parking management solution developed during my internship at **Aparaitech**. This project streamlines parking operations across 7 different sites in Ahmedabad, featuring role-based access for Entry, Exit, and Floor admins.

## 🌟 Key Features
- **Multi-Site Architecture:** Centralized management for 7 locations (Main Central, North Plaza, etc.).
- **Tiered Sequential Parking:** Intelligent floor-locking logic that optimizes space and energy by filling lower floors before opening higher ones.
- **Dynamic Post-Paid Billing:** - **Premium (Slots 1-20):** Higher rates for proximity.
  - **Standard (Slots 21-40):** Balanced pricing.
  - **Economy (Slots 41-50):** Budget-friendly options.
- **Valet Integration:** Add-on valet service with automated fee calculation (50 INR).
- **Role-Based Dashboards:**
  - **Entry Admin:** Handles bookings and valet assignment.
  - **Exit Admin:** Processes payments, penalties for overstaying, and vacates slots.
  - **Floor Admin:** Focused monitoring for specific assigned levels.
  - **User Portal:** Real-time "View Only" map with Leaflet.js integration.
- **Data Analytics:** Export floor-wise and site-wise history logs to CSV.

## 🛠️ Tech Stack
- **Backend:** Python 3.14 (Flask)
- **Database:** SQLite with Flask-SQLAlchemy (Relational Mapping)
- **Frontend:** Tailwind CSS, JavaScript (ES6+), HTML5
- **Mapping:** Leaflet.js (OpenStreetMap)
- **Data Processing:** Pandas & CSV modules

## 📂 Project Structure
```text
SwiftPark AI/
├── app.py              # Flask Server & API Endpoints
├── models.py           # SQLAlchemy Database Models (2W, 4W, History, Accounts)
├── static/
│   ├── script.js       # Global Frontend Logic & API Integration
│   └── style.css       # Custom UI & Slot Tier Styling
├── templates/
│   ├── index.html      # Authentication (Login/Register)
│   ├── admin.html      # Staff Management Interface
│   └── user.html       # Public Availability Portal
├── requirements.txt    # Dependency Manifest
└── README.md           # Project Documentation