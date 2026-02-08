-- MEDROUTE AI - SQL DASHBOARD QUERIES

-- ============================================================================
-- QUERY 1: Specialty Distribution (Bar Chart)
-- ============================================================================
SELECT 
  CASE 
    WHEN LOWER(specialties) LIKE '%cardiology%' THEN 'Cardiology'
    WHEN LOWER(specialties) LIKE '%neurology%' THEN 'Neurology'
    WHEN LOWER(specialties) LIKE '%gynecology%' THEN 'Obstetrics/Gynecology'
    WHEN LOWER(specialties) LIKE '%orthopedic%' THEN 'Orthopedics'
    WHEN LOWER(specialties) LIKE '%emergency%' THEN 'Emergency Medicine'
    WHEN LOWER(specialties) LIKE '%internal%' THEN 'Internal Medicine'
    ELSE 'Other'
  END as specialty,
  COUNT(*) as facility_count
FROM facilities_ghana
WHERE specialties IS NOT NULL
GROUP BY specialty
ORDER BY facility_count DESC;

-- ============================================================================
-- QUERY 2: Medical Deserts by Region (Table + Map)
-- ============================================================================
SELECT 
  address_stateorregion as region,
  COUNT(*) as total_facilities,
  SUM(CASE WHEN LOWER(specialties) LIKE '%cardiology%' THEN 1 ELSE 0 END) as cardiology,
  SUM(CASE WHEN LOWER(specialties) LIKE '%neurology%' THEN 1 ELSE 0 END) as neurology,
  SUM(CASE WHEN LOWER(specialties) LIKE '%emergency%' THEN 1 ELSE 0 END) as emergency_medicine,
  SUM(CASE WHEN LOWER(specialties) LIKE '%gynecology%' THEN 1 ELSE 0 END) as obstetrics,
  -- Flag medical deserts (regions with <2 critical specialties)
  CASE 
    WHEN SUM(CASE WHEN LOWER(specialties) LIKE '%cardiology%' THEN 1 ELSE 0 END) < 2 THEN 'DESERT'
    WHEN SUM(CASE WHEN LOWER(specialties) LIKE '%neurology%' THEN 1 ELSE 0 END) < 2 THEN 'LIMITED'
    ELSE 'ADEQUATE'
  END as coverage_status
FROM facilities_ghana
WHERE address_stateorregion IS NOT NULL
GROUP BY address_stateorregion
ORDER BY total_facilities DESC;

-- ============================================================================
-- QUERY 3: Capability Gaps (Validation)
-- ============================================================================
-- Capability Gaps - Show facilities claiming specialty without required equipment
SELECT 
  name,
  address_city,
  specialties,
  equipment,
  'Cardiology without ECG' as gap_type
FROM facilities_ghana
WHERE LOWER(specialties) LIKE '%cardiology%'
  AND (LOWER(equipment) NOT LIKE '%ecg%' OR equipment IS NULL)

UNION ALL

SELECT 
  name,
  address_city,
  specialties,
  equipment,
  'Surgery without OR' as gap_type
FROM facilities_ghana
WHERE LOWER(specialties) LIKE '%surgery%'
  AND (LOWER(equipment) NOT LIKE '%or%' OR equipment IS NULL)

UNION ALL

SELECT 
  name,
  address_city,
  specialties,
  equipment,
  'Neurology without CT/MRI' as gap_type
FROM facilities_ghana
WHERE LOWER(specialties) LIKE '%neurology%'
  AND (LOWER(equipment) NOT LIKE '%ct%' AND LOWER(equipment) NOT LIKE '%mri%' OR equipment IS NULL)

ORDER BY gap_type, address_city;

-- ============================================================================
-- QUERY 4: Geographic Distribution (Map Visualization)
-- ============================================================================
SELECT 
  name,
  address_city,
  address_stateorregion,
  latitude,
  longitude,
  specialties,
  capacity,
  numberdoctors,
  -- Color code by specialty for map
  CASE 
    WHEN LOWER(specialties) LIKE '%cardiology%' THEN 'red'
    WHEN LOWER(specialties) LIKE '%neurology%' THEN 'blue'
    WHEN LOWER(specialties) LIKE '%emergency%' THEN 'orange'
    ELSE 'gray'
  END as marker_color
FROM facilities_ghana
WHERE latitude IS NOT NULL 
  AND longitude IS NOT NULL
  AND specialties IS NOT NULL;

-- ============================================================================
-- QUERY 5: Emergency Routing - Accra Cardiac Facilities
-- ============================================================================
SELECT 
  name,
  address_city,
  specialties,
  equipment,
  phone_numbers,
  capacity,
  numberdoctors,
  -- Calculate readiness score
  (CASE WHEN LOWER(specialties) LIKE '%cardiology%' THEN 40 ELSE 0 END +
   CASE WHEN LOWER(specialties) LIKE '%emergency%' THEN 30 ELSE 0 END +
   CASE WHEN LOWER(equipment) LIKE '%ecg%' THEN 15 ELSE 0 END +
   CASE WHEN LOWER(equipment) LIKE '%ct%' THEN 15 ELSE 0 END) as readiness_score
FROM facilities_ghana
WHERE address_city = 'Accra'
  AND LOWER(specialties) LIKE '%cardiology%'
ORDER BY readiness_score DESC, capacity DESC
LIMIT 10;

-- ============================================================================
-- QUERY 6: Facility Capacity Analysis (Bar Chart)
-- ============================================================================
SELECT 
  address_stateorregion as region,
  SUM(capacity) as total_beds,
  SUM(numberdoctors) as total_doctors,
  COUNT(*) as facility_count,
  ROUND(SUM(capacity) / COUNT(*), 1) as avg_beds_per_facility,
  ROUND(SUM(numberdoctors) / COUNT(*), 1) as avg_doctors_per_facility
FROM facilities_ghana
WHERE capacity IS NOT NULL 
  AND numberdoctors IS NOT NULL
  AND address_stateorregion IS NOT NULL
GROUP BY address_stateorregion
ORDER BY total_beds DESC;

-- ============================================================================
-- QUERY 7: Top Cities by Healthcare Infrastructure
-- ============================================================================
SELECT 
  address_city as city,
  COUNT(*) as facilities,
  COUNT(DISTINCT CASE WHEN specialties IS NOT NULL THEN specialties END) as unique_specialties,
  SUM(capacity) as total_capacity,
  SUM(numberdoctors) as total_doctors
FROM facilities_ghana
WHERE address_city IS NOT NULL
GROUP BY address_city
ORDER BY facilities DESC
LIMIT 15;

-- ============================================================================
-- QUERY 8: Equipment Availability (Stacked Bar)
-- ============================================================================
SELECT 
  address_stateorregion as region,
  SUM(CASE WHEN LOWER(equipment) LIKE '%ecg%' THEN 1 ELSE 0 END) as ecg_count,
  SUM(CASE WHEN LOWER(equipment) LIKE '%ct%' THEN 1 ELSE 0 END) as ct_scanner_count,
  SUM(CASE WHEN LOWER(equipment) LIKE '%mri%' THEN 1 ELSE 0 END) as mri_count,
  SUM(CASE WHEN LOWER(equipment) LIKE '%ultrasound%' THEN 1 ELSE 0 END) as ultrasound_count,
  SUM(CASE WHEN LOWER(equipment) LIKE '%x-ray%' OR LOWER(equipment) LIKE '%xray%' THEN 1 ELSE 0 END) as xray_count
FROM facilities_ghana
WHERE address_stateorregion IS NOT NULL
GROUP BY address_stateorregion
ORDER BY ecg_count DESC;

-- ============================================================================
-- QUERY 9: Challenge Answer - Must Have Queries
-- ============================================================================
-- Q1.1: How many hospitals have cardiology?
SELECT 
  'Cardiology Facilities' as metric,
  COUNT(*) as count
FROM facilities_ghana
WHERE LOWER(specialties) LIKE '%cardiology%'

UNION ALL

-- Q1.2: Facilities in Accra with surgery
SELECT 
  'Accra Surgery Facilities' as metric,
  COUNT(*) as count
FROM facilities_ghana
WHERE address_city = 'Accra' 
  AND LOWER(procedure) LIKE '%surgery%'

UNION ALL

-- Medical deserts
SELECT 
  'Regions with <2 Cardiology (Deserts)' as metric,
  COUNT(*) as count
FROM (
  SELECT address_stateorregion
  FROM facilities_ghana
  WHERE LOWER(specialties) LIKE '%cardiology%'
  GROUP BY address_stateorregion
  HAVING COUNT(*) < 2
)

UNION ALL

-- Capability gaps
SELECT 
  'Cardiology without ECG' as metric,
  COUNT(*) as count
FROM facilities_ghana
WHERE LOWER(specialties) LIKE '%cardiology%'
  AND (LOWER(equipment) NOT LIKE '%ecg%' OR equipment IS NULL);

-- ============================================================================
-- QUERY 10: Emergency Response Time Simulation
-- ============================================================================
SELECT 
  address_city as city,
  COUNT(*) as emergency_facilities,
  SUM(CASE WHEN LOWER(specialties) LIKE '%cardiology%' THEN 1 ELSE 0 END) as cardiac_ready,
  SUM(CASE WHEN LOWER(specialties) LIKE '%neurology%' THEN 1 ELSE 0 END) as stroke_ready,
  SUM(CASE WHEN LOWER(specialties) LIKE '%trauma%' OR LOWER(specialties) LIKE '%emergency%' THEN 1 ELSE 0 END) as trauma_ready,
  -- Estimate response capability
  CASE 
    WHEN COUNT(*) >= 5 THEN 'EXCELLENT'
    WHEN COUNT(*) >= 3 THEN 'GOOD'
    WHEN COUNT(*) >= 1 THEN 'LIMITED'
    ELSE 'CRITICAL'
  END as response_capability
FROM facilities_ghana
WHERE LOWER(specialties) LIKE '%emergency%'
  AND address_city IS NOT NULL
GROUP BY address_city
ORDER BY emergency_facilities DESC;
