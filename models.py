from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# --- Table for 2-Wheeler (Floors 1, 2, 3) ---
class TwoWheeler(db.Model):
    __tablename__ = 'two_wheelers'
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(100))
    number_plate = db.Column(db.String(20))
    vehicle_type = db.Column(db.String(20), default="2-Wheeler")
    floor = db.Column(db.Integer)
    slot_id = db.Column(db.String(10))    
    contact_no = db.Column(db.String(15))
    entry_time = db.Column(db.DateTime, default=datetime.utcnow)
    
    # NEW COLUMNS FOR TIERED POST-PAID BILLING
    base_parking_fee = db.Column(db.Float, default=0.0) 
    valet_service = db.Column(db.Boolean, default=False)

    
    start_time = db.Column(db.String(20)) 
    end_time = db.Column(db.String(20))
    billed_hours = db.Column(db.Integer)
    site_id = db.Column(db.Integer, default=1)

# --- Table for 4-Wheeler (Floors 4, 5, 6) ---
class FourWheeler(db.Model):
    __tablename__ = 'four_wheelers'
    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(100))
    number_plate = db.Column(db.String(20))
    vehicle_type = db.Column(db.String(20), default="4-Wheeler")
    floor = db.Column(db.Integer)
    slot_id = db.Column(db.String(10))
    contact_no = db.Column(db.String(15))
    entry_time = db.Column(db.DateTime, default=datetime.utcnow)
    
    # NEW COLUMNS FOR TIERED POST-PAID BILLING
    base_parking_fee = db.Column(db.Float, default=0.0) 
    valet_service = db.Column(db.Boolean, default=False)
    
    start_time = db.Column(db.String(20)) 
    end_time = db.Column(db.String(20))
    billed_hours = db.Column(db.Integer)
    site_id = db.Column(db.Integer, default=1)

# --- User/Admin Table ---
class UserAccount(db.Model):
    __tablename__ = 'accounts'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(50))
    role = db.Column(db.String(20)) 
    admin_type = db.Column(db.String(20)) 
    admin_floor = db.Column(db.String(10)) 
    assigned_site_id = db.Column(db.Integer, default=1)

# --- Table for Permanent History Log ---
class ParkingHistory(db.Model):
    __tablename__ = 'parking_history'
    id = db.Column(db.Integer, primary_key=True)
    slot_id = db.Column(db.String(10))
    site_id = db.Column(db.Integer)
    user_name = db.Column(db.String(100))
    number_plate = db.Column(db.String(20))
    vehicle_type = db.Column(db.String(20))
    floor = db.Column(db.Integer)
    
    # History needs to store the final outcome
    valet_used = db.Column(db.Boolean)
    total_amount_paid = db.Column(db.Float) 
    
    start_time = db.Column(db.String(20))
    end_time = db.Column(db.String(20))
    exit_date = db.Column(db.DateTime, default=datetime.utcnow)


# --- INITIALIZATION LOGIC ---
def init_slots():
    # Loop through all 7 sites
    for s_id in range(1, 8):
        # Check if slots for THIS specific site already exist
        # Check if slots for THIS specific site already exist in BOTH tables
        if TwoWheeler.query.filter_by(site_id=s_id).count() == 0 and \
           FourWheeler.query.filter_by(site_id=s_id).count() == 0:            # Floors 1-3: 2W
            prefixes_2w = {1: 'A', 2: 'B', 3: 'C'}
            for f in range(1, 4):
                for s in range(1, 51):
                    db.session.add(TwoWheeler(
                        slot_id=f"{prefixes_2w[f]}-{s}", 
                        floor=f, 
                        site_id=s_id  # <--- CRITICAL: Assign the site
                    ))
            
            # Floors 4-6: 4W
            prefixes_4w = {4: 'D', 5: 'E', 6: 'F'}
            for f in range(4, 7):
                for s in range(1, 51):
                    db.session.add(FourWheeler(
                        slot_id=f"{prefixes_4w[f]}-{s}", 
                        floor=f, 
                        site_id=s_id  # <--- CRITICAL: Assign the site
                    ))
            
            db.session.commit()
            print(f"Initialized 300 slots for Site {s_id}")