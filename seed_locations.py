from wedding_v2 import create_app, db
from wedding_v2.models import State, District, Mandal, Hall
app = create_app()

# 2. Districts Data (Sample for all states/UTs)
districts_data = {
    "Andhra Pradesh": ["Visakhapatnam", "Vijayawada", "Krishna", "Tirupati", "Guntur", "Rajahmundry", "Kakinada", "Vizianagaram", "Nellore", "Chittoor", "Anantapur", "Kurnool"],
    "Telangana": ["Hyderabad", "Warangal", "Karimnagar", "Nizamabad", "Adilabad", "Khammam", "Mahabubnagar", "Nalgonda", "Medak"],
    "Maharashtra": ["Mumbai", "Pune", "Nagpur", "Thane", "Nashik", "Aurangabad", "Solapur"],
    "Karnataka": ["Bengaluru", "Mysuru", "Hubballi-Dharwad", "Mangaluru", "Belagavi", "Vijayapura"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Tiruchirappalli", "Salem", "Tirunelveli"],
    "Gujarat": ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar", "Jamnagar"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Kota", "Bikaner", "Ajmer", "Udaipur"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Ghaziabad", "Agra", "Meerut", "Varanasi", "Prayagraj"],
    "West Bengal": ["Kolkata", "Howrah", "Durgapur", "Asansol", "Siliguri", "Bardhaman"],
    "Madhya Pradesh": ["Indore", "Bhopal", "Jabalpur", "Gwalior", "Ujjain", "Sagar"],
    "Bihar": ["Patna", "Gaya", "Bhagalpur", "Muzaffarpur", "Purnia", "Darbhanga"],
    "Punjab": ["Ludhiana", "Amritsar", "Jalandhar", "Patiala", "Bathinda"],
    "Haryana": ["Faridabad", "Gurugram", "Panipat", "Ambala", "Yamunanagar"],
    "Kerala": ["Thiruvananthapuram", "Kochi", "Kozhikode", "Kollam", "Thrissur"],
    "Odisha": ["Bhubaneswar", "Cuttack", "Rourkela", "Berhampur", "Sambalpur"],
    "Assam": ["Guwahati", "Silchar", "Dibrugarh", "Jorhat", "Nagaon"],
    "Chhattisgarh": ["Raipur", "Bhilai", "Bilaspur", "Korba", "Rajnandgaon"],
    "Jharkhand": ["Ranchi", "Jamshedpur", "Dhanbad", "Bokaro", "Hazaribagh"],
    "Uttarakhand": ["Dehradun", "Haridwar", "Haldwani", "RoorkEE", "Rudrapur"],
    "Himachal Pradesh": ["Shimla", "Dharamshala", "Solan", "Mandi", "Palampur"],
    "Goa": ["North Goa", "South Goa", "Panaji", "Margao"],
    "Tripura": ["Agartala", "Udaipur", "Dharmanagar", "Kailasahar"],
    "Manipur": ["Imphal", "Thoubal", "Bishnupur", "Churachandpur"],
    "Meghalaya": ["Shillong", "Tura", "Jowai", "Nongpoh"],
    "Mizoram": ["Aizawl", "Lunglei", "Saiha", "Champhai"],
    "Nagaland": ["Kohima", "Dimapur", "Mokokchung", "Tuensang"],
    "Arunachal Pradesh": ["Itanagar", "Tawang", "Ziro", "Pasighat"],
    "Sikkim": ["Gangtok", "Namchi", "Geyzing", "Mangan"],
    "Delhi": ["New Delhi", "North Delhi", "South Delhi", "West Delhi", "East Delhi"],
    "Jammu and Kashmir": ["Srinagar", "Jammu", "Anantnag", "Baramulla"],
    "Chandigarh": ["Chandigarh"],
    "Puducherry": ["Puducherry", "Karaikal", "Mahe", "Yanam"]
}

def seed_locations():
    print("Starting location seeding...")
    with app.app_context():
        # Ensure tables are created (db.create_all() works cumulatively)
        db.create_all()
        
        # 1. Indian States
        indian_states = [
            "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", 
            "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", 
            "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", 
            "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", 
            "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
            "Delhi", "Jammu and Kashmir", "Chandigarh", "Puducherry"
        ]
        
        for state_name in indian_states:
            state = State.query.filter_by(name=state_name).first()
            if not state:
                print(f"Adding state: {state_name}")
                state = State(name=state_name)
                db.session.add(state)
        
        db.session.commit()
        
        default_mandal = None

        print(f"Total states to process: {len(districts_data)}")
        for i, (state_name, districts) in enumerate(districts_data.items()):
            print(f"[{i+1}/{len(districts_data)}] Processing state: {state_name}...", flush=True)
            state_obj = State.query.filter_by(name=state_name).first()
            if not state_obj:
                print(f"  Warning: State {state_name} not found, skipping districts.", flush=True)
                continue

            for dist_name in districts:
                # Check District
                district = District.query.filter_by(name=dist_name, state_id=state_obj.id).first()
                if not district:
                    print(f"  Adding district: {dist_name}", flush=True)
                    district = District(name=dist_name, state_id=state_obj.id)
                    db.session.add(district)
                    db.session.commit()
                
                # Add a default mandal for each district to ensure hall browsing works
                mandal_name = f"{dist_name} Central"
                mandal = Mandal.query.filter_by(name=mandal_name, district_id=district.id).first()
                if not mandal:
                    mandal = Mandal(name=mandal_name, district_id=district.id)
                    db.session.add(mandal)
                    db.session.commit()
                
                if not default_mandal:
                    default_mandal = mandal

        print("Finalizing seeding...", flush=True)
        # 3. Assign existing halls to default mandal (if they don't have one)
        if default_mandal:
            unassigned_halls = Hall.query.filter(Hall.mandal_id.is_(None)).all()
            if unassigned_halls:
                print(f"Assigning {len(unassigned_halls)} existing halls to default mandal ({default_mandal.name})...", flush=True)
                for hall in unassigned_halls:
                    hall.mandal_id = default_mandal.id
                db.session.commit()

        print("Location seeding completed successfully!", flush=True)

if __name__ == '__main__':
    seed_locations()
