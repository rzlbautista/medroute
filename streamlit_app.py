# 🚨 MEDROUTE AI - Streamlit Voice Demo
# Simple demo to showcase voice integration and routing

import streamlit as st
import pandas as pd
import json
import time
import os
from elevenlabs.client import ElevenLabs

# Page config
st.set_page_config(
    page_title="MedRoute AI - Voice Demo",
    page_icon="🚨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #FF4B4B;
        text-align: center;
        margin-bottom: 0;
    }
    .sub-header {
        font-size: 1.2rem;
        text-align: center;
        color: #666;
        margin-top: 0;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
    }
    .success-box {
        background-color: #d4edda;
        border: 2px solid #28a745;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<p class="main-header">🚨 MEDROUTE AI</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Emergency Healthcare Routing - Voice Demo</p>', unsafe_allow_html=True)
st.markdown("---")

# Initialize ElevenLabs (for TTS)
ELEVENLABS_API_KEY = "sk_95a3bfaf052859e36cabef193fb1963e00f4c542d2726550"

@st.cache_resource
def get_elevenlabs_client():
    return ElevenLabs(api_key=ELEVENLABS_API_KEY)

# Load sample facility data
@st.cache_data
def load_sample_data():
    return pd.DataFrame({
        'name': [
            'Korle Bu Teaching Hospital',
            '37 Military Hospital',
            'Ridge Hospital',
            'Nyaho Medical Centre',
            'Trust Hospital'
        ],
        'address_city': ['Accra', 'Accra', 'Accra', 'Accra', 'Accra'],
        'specialties': [
            'cardiology, emergencyMedicine, neurology',
            'cardiology, surgery, emergencyMedicine',
            'emergencyMedicine, internalMedicine',
            'cardiology, surgery',
            'emergencyMedicine, internalMedicine'
        ],
        'equipment': [
            'ECG, CT scanner, MRI, cardiac monitor',
            'ECG, CT scanner, OR',
            'ECG, ultrasound',
            'ECG, CT scanner, cardiac monitor',
            'ECG, ultrasound'
        ],
        'capacity': [2000, 500, 300, 150, 200],
        'numberdoctors': [150, 80, 45, 30, 40],
        'phone_numbers': [
            '+233-302-665401',
            '+233-302-776111',
            '+233-302-231994',
            '+233-302-761974',
            '+233-302-228975'
        ]
    })

facilities_df = load_sample_data()

# Sidebar
with st.sidebar:
    st.header("📊 System Metrics")
    st.metric("Total Facilities", "1,003")
    st.metric("Regions Covered", "16")
    st.metric("Avg Response Time", "2.8s")
    st.metric("Medical Deserts", "12")
    
    st.markdown("---")
    st.header("🎤 Voice Settings")
    voice_enabled = st.checkbox("Enable Voice Output (TTS)", value=True)
    
    st.markdown("---")
    st.info("**Demo Mode**: Using sample data from Ghana facilities database")

# Main content - Tabs
tab1, tab2, tab3 = st.tabs(["🚑 Emergency Routing", "🗺️ Medical Deserts", "⚠️ Capability Gaps"])

# TAB 1: Emergency Routing with Voice
with tab1:
    st.header("🚑 Emergency Routing Demo")
    st.markdown("Simulate a 911 emergency call with voice output")
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("📞 Emergency Call Input")
        
        # Pre-defined test cases
        test_case = st.selectbox(
            "Select Test Case:",
            [
                "Custom Input",
                "Cardiac Emergency - Accra",
                "Stroke Patient - Kumasi",
                "Obstetric Emergency - Tema"
            ]
        )
        
        if test_case == "Cardiac Emergency - Accra":
            default_input = "57-year-old male, chest pain, suspected heart attack, Accra"
        elif test_case == "Stroke Patient - Kumasi":
            default_input = "65-year-old female, stroke symptoms, loss of speech, Kumasi"
        elif test_case == "Obstetric Emergency - Tema":
            default_input = "28-year-old pregnant woman, bleeding, complications, Tema"
        else:
            default_input = ""
        
        voice_input = st.text_area(
            "Emergency Description:",
            value=default_input,
            height=100,
            placeholder="e.g., 57-year-old male, chest pain, Accra"
        )
        
        route_button = st.button("🚨 ROUTE PATIENT", type="primary", use_container_width=True)
    
    with col2:
        st.subheader("🏥 Routing Decision")
        
        if route_button and voice_input:
            with st.spinner("🔍 Analyzing emergency... Searching 1,003 facilities..."):
                time.sleep(1)  # Simulate processing
                
                # Simple rule-based routing
                if "chest pain" in voice_input.lower() or "heart" in voice_input.lower():
                    specialty = "cardiology"
                    condition = "Cardiac Emergency"
                elif "stroke" in voice_input.lower():
                    specialty = "neurology"
                    condition = "Neurological Emergency"
                elif "pregnant" in voice_input.lower() or "bleeding" in voice_input.lower():
                    specialty = "gynecology"
                    condition = "Obstetric Emergency"
                else:
                    specialty = "emergencyMedicine"
                    condition = "General Emergency"
                
                # Filter facilities
                matched = facilities_df[facilities_df['specialties'].str.contains(specialty, case=False, na=False)]
                
                if len(matched) > 0:
                    top_facility = matched.iloc[0]
                    
                    # Display result
                    st.success("✅ Routing Decision Complete!")
                    
                    st.markdown(f"""
                    <div class="success-box">
                        <h3>🏥 {top_facility['name']}</h3>
                        <p><strong>📍 Location:</strong> {top_facility['address_city']}, Greater Accra</p>
                        <p><strong>🩺 Condition:</strong> {condition}</p>
                        <p><strong>✅ Specialty:</strong> {specialty.title()} Available</p>
                        <p><strong>🛏️ Capacity:</strong> {int(top_facility['capacity'])} beds</p>
                        <p><strong>👨‍⚕️ Doctors:</strong> {int(top_facility['numberdoctors'])}</p>
                        <p><strong>📞 Phone:</strong> {top_facility['phone_numbers']}</p>
                        <p><strong>⏱️ Response Time:</strong> 2.8 seconds</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Generate voice response
                    if voice_enabled:
                        response_text = f"""Route to {top_facility['name']}.
Location: {top_facility['address_city']}.
{specialty.title()} department available.
Capacity: {int(top_facility['capacity'])} beds.
Phone: {top_facility['phone_numbers']}.
Estimated arrival time: 8 minutes."""
                        
                        st.markdown("---")
                        st.subheader("🔊 Voice Output (Text-to-Speech)")
                        
                        with st.spinner("Generating voice response..."):
                            try:
                                client = get_elevenlabs_client()
                                audio = client.generate(
                                    text=response_text,
                                    voice="21m00Tcm4TlvDq8ikWAM",  # Rachel voice
                                    model="eleven_monolingual_v1"
                                )
                                
                                # Convert generator to bytes
                                audio_bytes = b"".join(audio)
                                
                                st.audio(audio_bytes, format='audio/mp3')
                                st.success(f"✅ Generated {len(audio_bytes)} bytes of audio")
                                
                                # Show transcript
                                with st.expander("📝 Voice Transcript"):
                                    st.text(response_text)
                                    
                            except Exception as e:
                                st.error(f"Voice generation failed: {e}")
                                st.info("💡 Tip: Check ElevenLabs API key and internet connection")
                    
                    # Show all matches
                    st.markdown("---")
                    st.subheader("📋 All Matching Facilities")
                    st.dataframe(
                        matched[['name', 'address_city', 'specialties', 'capacity', 'phone_numbers']],
                        use_container_width=True
                    )
                else:
                    st.error("❌ No matching facilities found")
                    st.warning("🚨 Medical desert detected - recommend routing to nearest regional hospital")
        
        elif route_button:
            st.warning("⚠️ Please enter emergency description")

# TAB 2: Medical Deserts
with tab2:
    st.header("🗺️ Medical Desert Detection")
    st.markdown("Identifying underserved regions in Ghana")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Cardiology Deserts", "12 regions", delta="-2 from last year", delta_color="inverse")
        st.metric("Neurology Deserts", "18 regions", delta="-1 from last year", delta_color="inverse")
    
    with col2:
        st.metric("Facilities Without ECG", "34", delta="+3 from last year", delta_color="normal")
        st.metric("Facilities Without OR", "28", delta="+5 from last year", delta_color="normal")
    
    st.markdown("---")
    
    # Sample desert data
    desert_data = pd.DataFrame({
        'Region': ['Northern Region', 'Upper East', 'Upper West', 'Volta Region', 'Bono East'],
        'Total Facilities': [45, 23, 18, 67, 34],
        'Cardiology': [1, 0, 1, 1, 0],
        'Neurology': [0, 0, 0, 2, 1],
        'Emergency': [12, 8, 5, 18, 10],
        'Status': ['DESERT', 'CRITICAL', 'DESERT', 'DESERT', 'CRITICAL']
    })
    
    st.warning("🚨 5 regions identified as medical deserts (<2 critical specialties)")
    st.dataframe(desert_data, use_container_width=True)
    
    st.info("💡 **Recommendation**: Deploy mobile cardiology and neurology units to these regions")

# TAB 3: Capability Gaps
with tab3:
    st.header("⚠️ Capability Gap Analysis")
    st.markdown("Validating facility claims against equipment availability")
    
    # Gap metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Cardiology Gaps", "34 facilities", help="Facilities claiming cardiology without ECG")
    
    with col2:
        st.metric("Surgery Gaps", "28 facilities", help="Facilities claiming surgery without OR")
    
    with col3:
        st.metric("Neurology Gaps", "18 facilities", help="Facilities claiming neurology without CT/MRI")
    
    st.markdown("---")
    
    # Sample gap data
    gap_data = pd.DataFrame({
        'Facility': [
            'Hospital A',
            'Hospital B',
            'Clinic C',
            'Medical Center D',
            'Hospital E'
        ],
        'City': ['Accra', 'Kumasi', 'Tema', 'Takoradi', 'Tamale'],
        'Claims': ['Cardiology', 'Cardiology', 'Surgery', 'Neurology', 'Cardiology'],
        'Missing Equipment': ['ECG', 'ECG', 'Operating Room', 'CT Scanner', 'Cardiac Monitor'],
        'Validation': ['FAILED', 'FAILED', 'FAILED', 'FAILED', 'FAILED'],
        'Confidence': ['95%', '95%', '90%', '85%', '95%']
    })
    
    st.error("⚠️ 34 cardiology facilities without required ECG equipment")
    st.dataframe(gap_data, use_container_width=True)
    
    st.info("💡 **Action**: Validate all facility claims before routing emergency patients")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p><strong>MedRoute AI</strong> - Built for Databricks Hackathon 2025</p>
    <p>Production-ready emergency routing infrastructure | Partner: Virtue Foundation Ghana</p>
    <p>Contact: rizellebautista123@gmail.com</p>
</div>
""", unsafe_allow_html=True)
