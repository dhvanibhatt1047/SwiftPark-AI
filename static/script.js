// --- GLOBAL STATE ---
let currentFloor = 1;
let selectedSlotId = null;

// --- INITIALIZATION ---
document.addEventListener('DOMContentLoaded', () => {
    const floorSelect = document.getElementById('floorSelect');
    if (floorSelect) {
        currentFloor = floorSelect.value;
        loadParkingSlots(currentFloor);
    }
});

// --- FEATURE 4 & 7: FETCH LIVE DATA FROM DATABASE ---
async function loadParkingSlots(floor) {
    currentFloor = floor;
    const role = localStorage.getItem('role');
    const siteId = (role === 'admin') ? localStorage.getItem('assignedSiteId') : document.getElementById('siteSelect').value;

    // --- SEQUENTIAL LOCKING LOGIC ---
    let isLocked = false;
    const adminType = localStorage.getItem('adminType'); // Get the specific admin role

    // 1. Apply lock ONLY to 'entry' admins and 'user' roles
    // 2. 'exit' admins and 'floor' admins will see the full colored grid
    if (role === 'user' || (role === 'admin' && adminType === 'entry')) {
        if (floor == 2) isLocked = !(await isFloorFull(1, siteId));
        if (floor == 3) isLocked = !(await isFloorFull(2, siteId));
        if (floor == 5) isLocked = !(await isFloorFull(4, siteId));
        if (floor == 6) isLocked = !(await isFloorFull(5, siteId));
    }

    try {
        const response = await fetch(`/api/slots/${floor}?site_id=${siteId}`);
        const slots = await response.json();

        const grid = document.getElementById('parking-grid');
        if (!grid) return;
        grid.innerHTML = ''; 

        slots.forEach(slot => {
            const div = document.createElement('div');
            const slotNum = parseInt(slot.id.split('-')[1]);
            let colorClass = "";

            if (isLocked) {
                colorClass = "slot-locked";
            } else if (slot.occupied) {
                colorClass = "slot-occupied";
            } else {
                if (slotNum <= 20) colorClass = "slot-premium";
                else if (slotNum <= 40) colorClass = "slot-standard";
                else colorClass = "slot-economy";
            }

            div.className = `slot border-2 rounded-xl p-4 flex items-center justify-center cursor-pointer transition-all font-bold h-16 shadow-sm ${colorClass}`;
            div.innerHTML = `<span>${isLocked ? '🔒 ' : ''}${slot.id}</span>`;
            
            // Disable click if locked
            div.onclick = () => {
                if (isLocked) {
                    const role = localStorage.getItem('role');
                    
                    if (role === 'admin') {
                        // Standard operational alert for the Entry-Admin
                        alert("🚫 Floor Locked: Please fill the previous floor completely first!");
                    } else {
                        // Professional "Policy-Based" explanation for the User
                        const prevFloor = (floor == 2 || floor == 3 || floor == 5 || floor == 6) ? (floor - 1) : "the lower";
                        
                        let userMsg = `--- SwiftPark AI: Access Restricted ---\n\n`;
                        userMsg += `📍 Floor ${floor} is currently in 'Standby Mode'.\n\n`;
                        userMsg += `In accordance with our Smart Energy & Space Optimization Policy, this level remains closed until Floor ${prevFloor} reaches 100% occupancy.\n\n`;
                        userMsg += `Please proceed to an available slot on the lower levels. Thank you.`;
                        
                        alert(userMsg);
                    }
                } else {
                    handleSlotInteraction(slot);
                }
            };
            grid.appendChild(div);
        });
    } catch (error) {
        console.error("Fetch error:", error);
    }
}

// --- LOGIC GATEKEEPER (Handles Permissions) ---
function handleSlotInteraction(slot) {
    const role = localStorage.getItem('role'); 
    const adminType = localStorage.getItem('adminType'); 

    if (role === 'user') {
        const rate = calculateTieredRate(slot.id, currentFloor);
        const status = slot.occupied ? "🔴 OCCUPIED" : "🟢 VACANT";
        const type = currentFloor <= 3 ? "2-Wheeler" : "4-Wheeler";
        
        let message = `--- SwiftPark AI: Slot Status ---\n`;
        message += `📍 Slot ID: ${slot.id}\n`;
        message += `📊 Current Status: ${status}\n`;
        message += `🚲 Vehicle: ${type}\n`;
        message += `💰 Rate: ${rate} INR/hr\n\n`;
        
        if (!slot.occupied) {
            message += `✅ This slot is available for booking. Please proceed to the Entry Gate.`;
        } else {
            message += `⏳ This slot is currently in use. Estimated vacancy: ${slot.end}`;
        }
        
        alert(message);
        return;
    }

    if (slot.occupied) {
        if (adminType === 'exit') {
            if (typeof openExitModal === "function") openExitModal(slot);
        } else {
            alert(`SLOT DETAILS: ${slot.id}\nUser: ${slot.user}\nPlate: ${slot.plate}\nBooked: ${slot.start} to ${slot.end}`);
        }
    } else {
        if (adminType === 'entry') {
            selectedSlotId = slot.id;
            if (typeof openBookingModal === "function") openBookingModal();
        } else {
            alert(`Slot ${slot.id} is vacant and ready for booking.`);
        }
    }
}

// --- NEW HELPER: TIERED PRICING LOGIC ---
function calculateTieredRate(slotId, floor) {
    const slotNum = parseInt(slotId.split('-')[1]);
    if (floor <= 3) { // 2-Wheeler
        if (slotNum <= 20) return 30; // Lines 1-2
        if (slotNum <= 40) return 25; // Lines 3-4
        return 20;                   // Lines 5-6
    } else { // 4-Wheeler
        if (slotNum <= 20) return 50; // Lines 1-2
        if (slotNum <= 40) return 45; // Lines 3-4
        return 40;                   // Lines 5-6
    }
}

// --- FEATURE 6: SUBMIT BOOKING (Updated for Post-Paid, Tiered, and Valet) ---
async function submitBooking() {
    const name = document.getElementById('book-name').value;
    const plate = document.getElementById('book-plate').value;
    const startTimeStr = document.getElementById('book-start').value;
    const endTimeStr = document.getElementById('book-end').value;
    const valetUsed = document.getElementById('valet-checkbox').checked;

    if (!name || !plate || !startTimeStr || !endTimeStr) {
        alert("Please fill in all fields.");
        return;
    }

    // A. Time Calculation
    const start = new Date(`2000-01-01T${startTimeStr}:00`);
    const end = new Date(`2000-01-01T${endTimeStr}:00`);
    if (end <= start) { alert("End time must be after start time."); return; }
    
    const exactMinutes = (end - start) / (1000 * 60);
    const billedHours = Math.ceil(exactMinutes / 60);

    // B. Tiered Rate Calculation
    const ratePerHr = calculateTieredRate(selectedSlotId, currentFloor);
    const baseParkingFee = billedHours * ratePerHr;
    const totalToCollectAtExit = baseParkingFee + (valetUsed ? 50 : 0);

    // C. Data Preparation for Backend
    const bookingData = {
        name: name,
        plate: plate,
        contact: document.getElementById('book-contact').value,
        start: startTimeStr,
        end: endTimeStr,
        billed_hours: billedHours,
        base_parking_fee: baseParkingFee, // NEW: Calculated tiered fee
        valet_service: valetUsed,         // NEW: Valet choice
        floor: currentFloor,
        slot_id: selectedSlotId,
        vehicle_type: currentFloor <= 3 ? "2-Wheeler" : "4-Wheeler",
        site_id: localStorage.getItem('assignedSiteId')
    };

    try {
        const response = await fetch('/api/book', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(bookingData)
        });
        const result = await response.json();

        if (result.status === 'success') {
            alert(`Entry Recorded!\nTotal to collect at Exit: ${totalToCollectAtExit} INR\n(Rate: ${ratePerHr}/hr + Valet: ${valetUsed ? '50' : '0'})`); 
            if (typeof closeBookingModal === "function") closeBookingModal();
            loadParkingSlots(currentFloor);
        }
    } catch (err) {
        alert("Booking failed. Check server connection.");
    }
}

// --- FEATURE: EXPORT DATA ---
function exportCSV() {
    const role = localStorage.getItem('role');
    let siteId;
    
    // Get Site ID based on who is logged in
    if (role === 'admin') {
        siteId = localStorage.getItem('assignedSiteId');
    } else {
        siteId = document.getElementById('siteSelect').value;
    }

    // Now send site_id as a query parameter
    window.location.href = `/api/export_csv/${currentFloor}?site_id=${siteId}`;
}

async function isFloorFull(floor, siteId) {
    const response = await fetch(`/api/slots/${floor}?site_id=${siteId}`);
    const slots = await response.json();
    // Returns true if every single slot is occupied
    return slots.every(slot => slot.occupied === true);
}