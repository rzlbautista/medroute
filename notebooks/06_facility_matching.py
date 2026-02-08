# Databricks notebook source
# MAGIC %md
# MAGIC # Intelligent Facility Matching & Ranking (FIXED)
# MAGIC 
# MAGIC **Purpose**: Match patients to appropriate facilities
# MAGIC 
# MAGIC **Fixes:**
# MAGIC - Works without lat/lon coordinates
# MAGIC - Properly parses JSON specialty arrays
# MAGIC - Uses city-based matching as fallback

# COMMAND ----------

%pip install geopy

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 1: Load Data

# COMMAND ----------

from pyspark.sql.functions import col, lower
import pandas as pd
import json

# Load facilities
facilities_df = spark.table("facilities_ghana")
facilities_pd = facilities_df.toPandas()

print(f"✅ Loaded {len(facilities_pd)} facilities")

# Check data structure
print(f"\n📊 Data Quality:")
print(f"   With specialties: {facilities_pd['specialties'].notna().sum()}")
print(f"   With equipment: {facilities_pd['equipment'].notna().sum()}")
print(f"   With latitude: {facilities_pd['latitude'].notna().sum()}")
print(f"   With city: {facilities_pd['address_city'].notna().sum()}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 2: Helper Functions

# COMMAND ----------

def parse_json_array(value):
    """Parse JSON array from CSV (like '["cardiology","emergencyMedicine"]')"""
    if pd.isna(value) or value is None:
        return []
    
    try:
        # Try parsing as JSON
        if isinstance(value, str) and value.startswith('['):
            return json.loads(value)
        # Otherwise split by comma
        return [x.strip() for x in str(value).split(',') if x.strip()]
    except:
        return []

def calculate_specialty_match(facility_specs, required_specs):
    """Calculate how many required specialties are present"""
    if not facility_specs or not required_specs:
        return 0
    
    # Convert to lowercase for comparison
    facility_specs_lower = [s.lower() for s in facility_specs]
    required_specs_lower = [s.lower() for s in required_specs]
    
    matches = sum(1 for req in required_specs_lower 
                  if any(req in fac for fac in facility_specs_lower))
    return matches

def calculate_equipment_match(facility_equip, required_equip):
    """Calculate how many required equipment items are present"""
    if not facility_equip or not required_equip:
        return 0
    
    facility_equip_lower = [e.lower() for e in facility_equip]
    required_equip_lower = [e.lower() for e in required_equip]
    
    matches = sum(1 for req in required_equip_lower 
                  if any(req in fac for fac in facility_equip_lower))
    return matches

print("✅ Helper functions loaded")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3: Intelligent Facility Matching (WITHOUT COORDINATES)

# COMMAND ----------

def match_facilities_by_city(
    city,
    required_specialties,
    required_equipment=None,
    top_n=10
):
    """
    Match facilities to patient needs using city and specialty matching.
    Works even without lat/lon coordinates!
    
    Args:
        city: Patient's city
        required_specialties: List of required specialties
        required_equipment: Optional list of required equipment
        top_n: Number of results to return
    
    Returns:
        List of matching facilities with scores
    """
    
    matches = []
    
    for idx, facility in facilities_pd.iterrows():
        # Parse specialties and equipment
        facility_specialties = parse_json_array(facility.get('specialties'))
        facility_equipment = parse_json_array(facility.get('equipment'))
        facility_city = str(facility.get('address_city', '')).strip()
        
        # Calculate specialty match
        specialty_matches = calculate_specialty_match(
            facility_specialties, 
            required_specialties
        )
        
        # Skip if no specialty match
        if specialty_matches == 0:
            continue
        
        # Calculate equipment match
        equipment_matches = 0
        if required_equipment:
            equipment_matches = calculate_equipment_match(
                facility_equipment,
                required_equipment
            )
        
        # Calculate scores
        specialty_score = specialty_matches / len(required_specialties) if required_specialties else 0
        equipment_score = equipment_matches / len(required_equipment) if required_equipment else 1.0
        
        # Location match (exact city match = bonus)
        location_score = 1.0 if city.lower() in facility_city.lower() else 0.3
        
        # Capacity/staff scores
        capacity = facility.get('capacity', 0)
        doctors = facility.get('numberdoctors', 0)
        
        capacity_score = min(capacity / 100, 1.0) if pd.notna(capacity) and capacity > 0 else 0.5
        staff_score = min(doctors / 20, 1.0) if pd.notna(doctors) and doctors > 0 else 0.5
        
        # Weighted total score
        total_score = (
            0.40 * specialty_score +
            0.25 * equipment_score +
            0.20 * location_score +
            0.10 * capacity_score +
            0.05 * staff_score
        )
        
        matches.append({
            'facility_id': facility.get('unique_id', ''),
            'name': str(facility.get('name', 'Unknown')),
            'city': facility_city,
            'region': str(facility.get('address_stateorregion', '')),
            'specialty_match': specialty_matches,
            'total_specialties': len(required_specialties),
            'equipment_match': equipment_matches,
            'total_equipment': len(required_equipment) if required_equipment else 0,
            'total_score': round(total_score, 3),
            'specialty_score': round(specialty_score, 3),
            'equipment_score': round(equipment_score, 3),
            'location_score': round(location_score, 3),
            'capacity': capacity if pd.notna(capacity) else 0,
            'doctors': doctors if pd.notna(doctors) else 0,
            'phone': str(facility.get('phone_numbers', '')),
            'specialties': facility_specialties,
            'equipment': facility_equipment
        })
    
    # Sort by total score
    matches.sort(key=lambda x: x['total_score'], reverse=True)
    
    return matches[:top_n]

print("✅ Intelligent matching function loaded")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4: Test Facility Matching

# COMMAND ----------

# Test case: Cardiac emergency in Accra
test_patient = {
    "city": "Accra",
    "specialties": ["cardiology", "emergencyMedicine"],
    "equipment": ["ECG", "CT scanner", "cardiac monitor"]
}

print("🧪 Testing Facility Matching (City-based)")
print(f"Patient City: {test_patient['city']}")
print(f"Required Specialties: {', '.join(test_patient['specialties'])}")
print(f"Required Equipment: {', '.join(test_patient['equipment'])}")
print("\n" + "="*80 + "\n")

matches = match_facilities_by_city(
    test_patient['city'],
    test_patient['specialties'],
    test_patient['equipment'],
    top_n=10
)

print(f"✅ Found {len(matches)} matching facilities:\n")

if len(matches) > 0:
    for i, match in enumerate(matches[:5], 1):  # Show top 5
        print(f"{i}. {match['name']}")
        print(f"   Location: {match['city']}, {match['region']}")
        print(f"   Specialty Match: {match['specialty_match']}/{match['total_specialties']}")
        print(f"   Equipment Match: {match['equipment_match']}/{match['total_equipment']}")
        print(f"   Total Score: {match['total_score']}")
        print(f"   Capacity: {int(match['capacity'])} beds, {int(match['doctors'])} doctors")
        if match['phone']:
            print(f"   Phone: {match['phone']}")
        print()
else:
    print("❌ No matching facilities found")
    print("\n💡 Try:")
    print("   - Check if facilities have specialty data")
    print("   - Try different city names")
    print("   - Broaden specialty requirements")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 5: Medical Desert Detection (City-based)

# COMMAND ----------

def detect_medical_desert_by_city(city, required_specialties):
    """
    Detect if a city lacks coverage for required specialties.
    """
    
    deserts = []
    
    for specialty in required_specialties:
        # Find facilities in this city with this specialty
        city_facilities = []
        
        for _, facility in facilities_pd.iterrows():
            facility_city = str(facility.get('address_city', '')).strip()
            facility_specialties = parse_json_array(facility.get('specialties'))
            
            # Check if city matches and has specialty
            if city.lower() in facility_city.lower():
                if any(specialty.lower() in s.lower() for s in facility_specialties):
                    city_facilities.append(facility.get('name'))
        
        # Determine if it's a desert
        if len(city_facilities) == 0:
            deserts.append({
                'specialty': specialty,
                'city': city,
                'status': 'DESERT',
                'facilities_found': 0,
                'warning': 'No facilities found in this city'
            })
        elif len(city_facilities) < 2:
            deserts.append({
                'specialty': specialty,
                'city': city,
                'status': 'LIMITED',
                'facilities_found': 1,
                'warning': 'Only 1 facility - limited coverage',
                'facility': city_facilities[0]
            })
    
    return deserts

# Test medical desert detection
print("🗺️ Testing Medical Desert Detection (City-based)")
print(f"City: {test_patient['city']}\n")

deserts = detect_medical_desert_by_city(
    test_patient['city'],
    test_patient['specialties']
)

if len(deserts) > 0:
    print("🚨 COVERAGE WARNINGS:\n")
    for desert in deserts:
        print(f"  {desert['specialty']}:")
        print(f"    Status: {desert['status']}")
        print(f"    Facilities: {desert['facilities_found']}")
        print(f"    Warning: {desert['warning']}")
        if 'facility' in desert:
            print(f"    Available: {desert['facility']}")
        print()
else:
    print("✅ Adequate coverage for all specialties")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 6: Capability Validation

# COMMAND ----------

def validate_facility_capabilities(facility_id, required_specialties, required_equipment):
    """
    Validate if a facility has the capabilities it claims.
    """
    
    # Find facility
    facility_row = facilities_pd[facilities_pd['unique_id'] == facility_id]
    
    if len(facility_row) == 0:
        return {"error": "Facility not found"}
    
    facility = facility_row.iloc[0]
    
    # Parse data
    facility_specialties = parse_json_array(facility.get('specialties'))
    facility_equipment = parse_json_array(facility.get('equipment'))
    
    validation = {
        'facility_name': str(facility.get('name', 'Unknown')),
        'validation_results': [],
        'is_valid': True,
        'confidence_score': 100,
        'warnings': []
    }
    
    # Check specialties
    for specialty in required_specialties:
        has_specialty = any(specialty.lower() in s.lower() for s in facility_specialties)
        validation['validation_results'].append({
            'type': 'specialty',
            'requirement': specialty,
            'present': has_specialty
        })
        if not has_specialty:
            validation['is_valid'] = False
            validation['confidence_score'] -= 25
            validation['warnings'].append(f"Missing specialty: {specialty}")
    
    # Check equipment
    for equipment in required_equipment:
        has_equipment = any(equipment.lower() in e.lower() for e in facility_equipment)
        validation['validation_results'].append({
            'type': 'equipment',
            'requirement': equipment,
            'present': has_equipment
        })
        if not has_equipment:
            validation['confidence_score'] -= 15
            validation['warnings'].append(f"Missing equipment: {equipment}")
    
    # Check for anomalies
    capacity = facility.get('capacity', 0)
    doctors = facility.get('numberdoctors', 0)
    
    if pd.notna(capacity) and pd.notna(doctors):
        if capacity > 200 and doctors < 5:
            validation['warnings'].append("High bed count but low doctor count - verify data")
            validation['confidence_score'] -= 10
    
    validation['confidence_score'] = max(0, validation['confidence_score'])
    
    return validation

# Test validation on top match
if len(matches) > 0:
    print("🔍 Testing Capability Validation")
    print(f"Validating: {matches[0]['name']}\n")
    
    validation = validate_facility_capabilities(
        matches[0]['facility_id'],
        test_patient['specialties'],
        test_patient['equipment']
    )
    
    print(f"Facility: {validation['facility_name']}")
    print(f"Valid: {'✅ Yes' if validation['is_valid'] else '❌ No'}")
    print(f"Confidence: {validation['confidence_score']}%\n")
    
    if validation['warnings']:
        print("⚠️ Warnings:")
        for warning in validation['warnings']:
            print(f"  - {warning}")
    else:
        print("✅ No validation warnings")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 7: Complete API Function

# COMMAND ----------

def medroute_intelligent_matching_api(
    city,
    required_specialties,
    required_equipment=None
):
    """
    Complete intelligent matching API for MedRoute.
    
    Returns:
    - Top matching facilities
    - Medical desert warnings
    - Capability validation
    """
    
    # Find matches
    matches = match_facilities_by_city(
        city,
        required_specialties,
        required_equipment,
        top_n=5
    )
    
    # Detect medical deserts
    deserts = detect_medical_desert_by_city(
        city,
        required_specialties
    )
    
    # Validate top match
    validation = None
    if len(matches) > 0:
        validation = validate_facility_capabilities(
            matches[0]['facility_id'],
            required_specialties,
            required_equipment or []
        )
    
    return {
        'status': 'success' if len(matches) > 0 else 'no_match',
        'matches_found': len(matches),
        'matches': matches,
        'medical_deserts': deserts,
        'top_facility_validation': validation
    }

# Test complete API
print("🚀 Testing Complete API\n")
print("="*80)

result = medroute_intelligent_matching_api(
    test_patient['city'],
    test_patient['specialties'],
    test_patient['equipment']
)

print(f"\nStatus: {result['status']}")
print(f"Matches Found: {result['matches_found']}")
print(f"Medical Desert Warnings: {len(result['medical_deserts'])}")

if result['matches_found'] > 0:
    print(f"\n🏥 Top Recommendation:")
    top = result['matches'][0]
    print(f"   {top['name']}")
    print(f"   {top['city']}, {top['region']}")
    print(f"   Match Score: {top['total_score']}")
    print(f"   Validation: {result['top_facility_validation']['confidence_score']}%")
else:
    print("\n⚠️ No matching facilities found")

print("\n" + "="*80)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 8: Test Multiple Cities

# COMMAND ----------

# Test different cities
test_cities = ["Accra", "Kumasi", "Tema", "Tamale"]

print("🌍 Testing Multiple Cities\n")
print("="*80)

for city in test_cities:
    matches = match_facilities_by_city(
        city,
        ["cardiology"],
        top_n=3
    )
    
    print(f"\n{city}:")
    print(f"  Cardiology facilities: {len(matches)}")
    if len(matches) > 0:
        print(f"  Top facility: {matches[0]['name']} (score: {matches[0]['total_score']})")

print("\n" + "="*80)

# COMMAND ----------

# MAGIC %md
# MAGIC ## ✅ SUCCESS!
# MAGIC 
# MAGIC **What you have:**
# MAGIC 1. ✅ City-based facility matching (works without coordinates!)
# MAGIC 2. ✅ Specialty and equipment filtering
# MAGIC 3. ✅ Multi-factor scoring and ranking
# MAGIC 4. ✅ Medical desert detection
# MAGIC 5. ✅ Capability validation
# MAGIC 6. ✅ Complete API ready for integration
# MAGIC 
# MAGIC **Key Features:**
# MAGIC - Works with actual data structure (JSON arrays in CSV)
# MAGIC - Doesn't require lat/lon coordinates
# MAGIC - Handles missing data gracefully
# MAGIC - Multi-factor ranking system
# MAGIC - Validates facility capabilities
# MAGIC 
# MAGIC **Next Steps:**
# MAGIC 1. Integrate with Notebook 04 (routing model)
# MAGIC 2. Add geocoding for distance calculations (optional)
# MAGIC 3. Deploy to production
# MAGIC 
# MAGIC **Note:** To enable distance-based matching:
# MAGIC - Add latitude/longitude to your facilities data
# MAGIC - Or use geocoding API to convert addresses to coordinates