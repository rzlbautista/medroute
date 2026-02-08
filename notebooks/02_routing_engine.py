# 02_routing_engine
# MAGIC ## Step 1: Install Dependencies

# COMMAND ----------

%pip install openai geopy
%pip install openai==1.0.0

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

# MAGIC ## Step 2: Set Up OpenAI API (SECURE METHOD)

# COMMAND ----------

import openai

# Set your OpenAI API key
# Option 1: Set as environment variable: export OPENAI_API_KEY="your-key-here"
# Option 2: Uncomment and add your key below (DO NOT commit to GitHub)
# openai.api_key = "your-openai-api-key-here"

import os
openai.api_key = os.getenv("OPENAI_API_KEY", "your-openai-api-key-here")

print("✅ OpenAI API key loaded")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3: Create Emergency Extraction Function

# COMMAND ----------

import json
from openai import OpenAI

def extract_emergency_info_gpt4(voice_transcript):
    """
    Extract structured emergency information using GPT-4.
    
    Args:
        voice_transcript: Raw text from voice input
        
    Returns:
        dict: Structured emergency information
    """
    
    client = OpenAI(api_key=openai.api_key)
    
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": """You are a medical emergency dispatcher AI. Extract structured information from emergency calls.

Output JSON format:
{
  "age": int or null,
  "gender": "male" | "female" | "unknown",
  "symptoms": [list of symptoms],
  "condition": "brief medical condition description",
  "severity": "critical" | "urgent" | "moderate",
  "location": "city name in Ghana",
  "required_specialties": [list of medical specialties needed],
  "required_equipment": [list of medical equipment needed]
}

Medical specialty mapping:
- Chest pain, heart attack → ["cardiology", "emergencyMedicine"]
- Stroke, seizure → ["neurology", "emergencyMedicine"]
- Pregnancy complications → ["gynecologyAndObstetrics", "emergencyMedicine"]
- Broken bones, trauma → ["orthopedicSurgery", "emergencyMedicine"]
- Eye problems → ["ophthalmology"]
- General illness → ["internalMedicine", "emergencyMedicine"]

Equipment mapping:
- Chest pain → ["ECG", "CT scanner", "cardiac monitor"]
- Stroke → ["CT scanner", "MRI"]
- Trauma → ["X-ray", "OR"]
- Pregnancy → ["ultrasound", "OR"]

Ghana cities: Accra, Kumasi, Tema, Tamale, Cape Coast, Sekondi-Takoradi
"""
                },
                {
                    "role": "user",
                    "content": voice_transcript
                }
            ],
            response_format={"type": "json_object"},
            temperature=0.3  # Lower temperature for consistent medical extraction
        )
        
        result = json.loads(response.choices[0].message.content)
        
        # Add metadata
        result['raw_transcript'] = voice_transcript
        result['extraction_method'] = 'gpt-4'
        
        return result
        
    except Exception as e:
        print(f"❌ OpenAI API Error: {e}")
        # Fallback to rule-based extraction
        return extract_emergency_info_fallback(voice_transcript)

# COMMAND ----------

def extract_emergency_info_fallback(voice_transcript):
    """
    Fallback rule-based extraction if OpenAI fails.
    Fast and reliable for common cases.
    """
    import re
    
    text = voice_transcript.lower()
    
    # Extract age
    age_match = re.search(r'(\d+)[-\s]year', text)
    age = int(age_match.group(1)) if age_match else None
    
    # Extract gender
    gender = "male" if "male" in text else "female" if "female" in text or "woman" in text else "unknown"
    
    # Extract location
    cities = ["accra", "kumasi", "tema", "tamale", "cape coast", "sekondi", "takoradi"]
    location = "Accra"  # default
    for city in cities:
        if city in text:
            location = city.title()
            break
    
    # Map symptoms to specialties
    specialties = ["internalMedicine", "emergencyMedicine"]  # default
    equipment = ["basic monitoring"]
    
    if any(word in text for word in ["chest pain", "heart", "cardiac", "heart attack"]):
        specialties = ["cardiology", "emergencyMedicine"]
        equipment = ["ECG", "CT scanner", "cardiac monitor"]
    elif any(word in text for word in ["stroke", "seizure", "neurolog"]):
        specialties = ["neurology", "emergencyMedicine"]
        equipment = ["CT scanner", "MRI"]
    elif any(word in text for word in ["pregnant", "pregnancy", "bleeding", "delivery"]):
        specialties = ["gynecologyAndObstetrics", "emergencyMedicine"]
        equipment = ["ultrasound", "OR"]
    elif any(word in text for word in ["broken", "fracture", "bone", "arm", "leg"]):
        specialties = ["orthopedicSurgery", "emergencyMedicine"]
        equipment = ["X-ray", "OR"]
    elif any(word in text for word in ["eye", "vision", "blind"]):
        specialties = ["ophthalmology"]
        equipment = ["ophthalmoscope"]
    
    return {
        "age": age,
        "gender": gender,
        "symptoms": [voice_transcript],
        "condition": "Emergency requiring immediate attention",
        "severity": "urgent",
        "location": location,
        "required_specialties": specialties,
        "required_equipment": equipment,
        "raw_transcript": voice_transcript,
        "extraction_method": "rule-based-fallback"
    }

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4: Test Extraction

# COMMAND ----------

# Test cases
test_cases = [
    "57-year-old male, severe chest pain, Accra region",
    "Pregnant woman, 28 years old, heavy bleeding, Kumasi",
    "Child with broken arm, 8 years old, Tema",
    "Elderly man, stroke symptoms, left side weakness, Tamale",
    "Young woman, severe headache and fever, Cape Coast"
]

print("🧪 Testing Emergency Extraction\n")
print("="*70)

for i, test in enumerate(test_cases, 1):
    print(f"\n📞 TEST {i}: {test}")
    print("-"*70)
    
    result = extract_emergency_info_gpt4(test)
    
    print(f"✅ Extracted:")
    print(f"   Age: {result.get('age')}")
    print(f"   Gender: {result.get('gender')}")
    print(f"   Condition: {result.get('condition')}")
    print(f"   Severity: {result.get('severity')}")
    print(f"   Location: {result.get('location')}")
    print(f"   Specialties: {', '.join(result.get('required_specialties', []))}")
    print(f"   Equipment: {', '.join(result.get('required_equipment', []))}")
    print(f"   Method: {result.get('extraction_method')}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 5: Compare GPT-4 vs Rule-Based

# COMMAND ----------

# Compare both methods
test_input = "57-year-old male, severe chest pain radiating to left arm, Accra"

print("🔬 COMPARISON TEST")
print("="*70)
print(f"Input: {test_input}\n")

# GPT-4 extraction
gpt4_result = extract_emergency_info_gpt4(test_input)
print("🤖 GPT-4 Extraction:")
print(json.dumps(gpt4_result, indent=2))

print("\n" + "-"*70 + "\n")

# Rule-based extraction
rule_result = extract_emergency_info_fallback(test_input)
print("📏 Rule-Based Extraction:")
print(json.dumps(rule_result, indent=2))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 6: Save as Reusable Function

# COMMAND ----------

# Register function for use in other notebooks
spark.conf.set("medroute.extraction.method", "gpt4")

# Save to Delta table for tracking
extraction_results = []
for test in test_cases:
    result = extract_emergency_info_gpt4(test)
    extraction_results.append(result)

# Convert to DataFrame
import pandas as pd
results_df = pd.DataFrame(extraction_results)
spark_df = spark.createDataFrame(results_df)

# Save to Delta
spark_df.write.format("delta").mode("overwrite").saveAsTable("emergency_extractions_test")

print("✅ Saved extraction results to: emergency_extractions_test")

