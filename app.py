import csv
from io import StringIO
from flask import Flask, render_template, request, jsonify, make_response
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from models import db, FourWheeler, TwoWheeler, UserAccount, ParkingHistory, init_slots

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///swiftpark.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()
    # Only initialize if the user table is empty (prevents duplicate slots)
    if not TwoWheeler.query.first():
        init_slots()
        
# --- AUTHENTICATION ROUTES ---
@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    exists = UserAccount.query.filter_by(username=data.get('email')).first()
    if exists:
        return jsonify({"status": "error", "message": "User already registered!"})
    
    new_user = UserAccount(
        username=data.get('email'),
        password=data.get('password'),
        role=data.get('role'),
        admin_type=data.get('admin_type', 'floor'),
        admin_floor=data.get('admin_floor'), # Add this line
        assigned_site_id=data.get('assigned_site_id', 1) # Defaults to Site 1 if missing
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"status": "success", "message": "Registration Successful!"})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    user = UserAccount.query.filter_by(username=data.get('email'), password=data.get('password')).first()
    if user:
        return jsonify({
            "status": "success", 
            "role": user.role, 
            "adminType": user.admin_type,
            "adminFloor": user.admin_floor,
            "assignedSiteId": user.assigned_site_id # Add this line
        })
    return jsonify({"status": "error", "message": "Invalid email or password!"})

# --- PAGE ROUTES ---
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/admin')
def admin_dashboard():
    return render_template('admin.html')

@app.route('/user')
def user_dashboard():
    return render_template('user.html')

# --- PARKING LOGIC ROUTES ---

@app.route('/api/book', methods=['POST'])
def book_parking():
    data = request.json
    site_id = data.get('site_id')
    if not site_id:
        return jsonify({"status": "error", "message": "Site ID is required"}), 400
    slot_id = data.get('slot_id')
    v_type = data.get('vehicle_type')
    
    table = FourWheeler if v_type == "4-Wheeler" else TwoWheeler
    # Find the slot that matches BOTH ID and Site
    site_id = data.get('site_id') 
    slot = table.query.filter_by(slot_id=slot_id, site_id=site_id).first()

    if slot:
        slot.user_name = data.get('name')
        slot.number_plate = data.get('plate')
        slot.contact_no = data.get('contact')
        slot.start_time = data.get('start')
        slot.end_time = data.get('end')
        slot.billed_hours = data.get('billed_hours')
        
        # FEATURE: Save the tiered fee and valet choice for exit collection
        slot.base_parking_fee = data.get('base_parking_fee')
        slot.valet_service = data.get('valet_service')
        slot.entry_time = datetime.utcnow()
        
        db.session.commit()
        return jsonify({"status": "success", "popup_msg": f"Success! {slot.user_name} booked {slot_id}"})
    
    return jsonify({"status": "error", "message": "Slot not found"}), 404

@app.route('/api/process_exit', methods=['POST'])
def process_exit():
    data = request.json
    site_id = data.get('site_id')
    if not site_id:
        return jsonify({"status": "error", "message": "Site ID is required"}), 400
    slot_id = data.get('slot_id')
    v_type = data.get('vehicle_type')
    penalty = float(data.get('penalty_amount', 0))
    
    table = FourWheeler if v_type == "4-Wheeler" else TwoWheeler
    site_id = data.get('site_id')
    slot = table.query.filter_by(slot_id=slot_id, site_id=site_id).first()

    if slot:
        valet_fee = 50.0 if slot.valet_service else 0.0
        total_final_bill = float(slot.base_parking_fee) + valet_fee + penalty

        # --- SAVE TO PERMANENT HISTORY ---
        history_entry = ParkingHistory(
            slot_id=slot.slot_id,
            site_id=site_id,
            user_name=slot.user_name,            
            number_plate=slot.number_plate,
            vehicle_type=v_type,
            floor=slot.floor,
            start_time=slot.start_time,
            end_time=slot.end_time,
            valet_used=slot.valet_service,
            total_amount_paid=total_final_bill
        )
        db.session.add(history_entry)

        # --- CLEAR THE SLOT ---
        slot.user_name = None
        slot.number_plate = None
        slot.contact_no = None
        slot.base_parking_fee = 0
        slot.valet_service = False
        
        db.session.commit()
        return jsonify({"msg": "Exit Processed. Record logged to history."})
    
    return jsonify({"error": "Slot not found"}), 404

@app.route('/api/slots/<int:floor>')
def get_slots(floor):
    site_id = request.args.get('site_id', 1, type=int)
    if site_id < 1 or site_id > 7:
        return jsonify({"error": "Invalid Site ID"}), 400 
    
    # SECURITY LAYER:
    # If the request provides an admin_id (you can send this from script.js), 
    # you can verify it here. For now, we will ensure site_id is handled as an integer.
    
    table = TwoWheeler if floor <= 3 else FourWheeler
    slots = table.query.filter_by(floor=floor, site_id=site_id).all()
    
    slot_list = []
    for s in slots:
        slot_list.append({
            "id": s.slot_id,
            "occupied": True if s.user_name else False,
            "user": s.user_name,
            "plate": s.number_plate,
            "start": s.start_time,
            "end": s.end_time,
            "billed_hours": s.billed_hours,
            "base_parking_fee": s.base_parking_fee,
            "valet_service": s.valet_service,
            "site_id": s.site_id # Added for frontend verification
        })
    return jsonify(slot_list)

@app.route('/api/export_csv/<int:floor>')
def export_csv(floor):
    site_id = request.args.get('site_id', 1) # Get site from URL
    records = ParkingHistory.query.filter_by(floor=floor, site_id=site_id).all()
    filename = f"SwiftPark_Site{site_id}_Floor_{floor}_History.csv"

    si = StringIO()
    cw = csv.writer(si)
    cw.writerow(['Slot ID', 'User', 'Plate', 'Start', 'End', 'Valet Used', 'Total Paid', 'Date'])

    for r in records:
        # 1. Create the formatted date string first
        formatted_date = r.exit_date.strftime('%Y-%m-%d %H:%M') if r.exit_date else "N/A"
        
        # 2. Write the row using the new 'formatted_date' variable
        cw.writerow([
            r.slot_id, 
            r.user_name, 
            r.number_plate, 
            r.start_time, 
            r.end_time, 
            "Yes" if r.valet_used else "No", 
            r.total_amount_paid, 
            formatted_date  # <--- Use the formatted variable here
        ])

    output = make_response(si.getvalue())
    output.headers["Content-Disposition"] = f"attachment; filename={filename}"
    output.headers["Content-type"] = "text/csv"
    return output

@app.route('/api/sites/locations')
def get_site_locations():
    # You can store these in a new Site model or a dictionary
    sites = {
        "1": {"name": "Main Central", "lat": 23.0225, "lng": 72.5714},
        "2": {"name": "North Plaza", "lat": 23.0330, "lng": 72.5850},
        "3": {"name": "East Mall", "lat": 23.0120, "lng": 72.6010},
        "4": {"name": "South Metro", "lat": 22.9980, "lng": 72.5650},
        "5": {"name": "West Business", "lat": 23.0300, "lng": 72.5200},
        "6": {"name": "Airport Ext", "lat": 23.0750, "lng": 72.6250},
        "7": {"name": "Railway Side", "lat": 23.0280, "lng": 72.6000}
    }
    return jsonify(sites)

@app.route('/api/admin/overall_revenue')
def overall_revenue():
    # Calculates total revenue collected across all 7 sites
    stats = {}
    for s_id in range(1, 8):
        total = db.session.query(db.func.sum(ParkingHistory.total_amount_paid))\
                  .filter(ParkingHistory.site_id == s_id).scalar() or 0.0
        stats[f"Site {s_id}"] = round(total, 2)
    return jsonify(stats)

if __name__ == '__main__':
    app.run(debug=True)