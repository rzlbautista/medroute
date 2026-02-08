# Databricks notebook source
# MAGIC %md
# MAGIC # 📊 MEDROUTE AI - Data Visualizations
# MAGIC 
# MAGIC Quick visualizations for demo presentation

# COMMAND ----------
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pyspark.sql.functions import col, lower, count, when

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 6)

# Load data
facilities_df = spark.table("facilities_ghana")
facilities_pd = facilities_df.toPandas()

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1. Specialty Distribution

# COMMAND ----------
# Count facilities by specialty
specialties = {
    'Cardiology': facilities_df.filter(lower(col("specialties")).contains("cardiology")).count(),
    'Neurology': facilities_df.filter(lower(col("specialties")).contains("neurology")).count(),
    'Emergency': facilities_df.filter(lower(col("specialties")).contains("emergency")).count(),
    'Obstetrics': facilities_df.filter(lower(col("specialties")).contains("gynecology")).count(),
    'Orthopedics': facilities_df.filter(lower(col("specialties")).contains("orthopedic")).count(),
    'Internal Med': facilities_df.filter(lower(col("specialties")).contains("internal")).count()
}

# Create bar chart
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(specialties.keys(), specialties.values(), color='#1f77b4', alpha=0.8)
ax.set_xlabel('Specialty', fontsize=12, fontweight='bold')
ax.set_ylabel('Number of Facilities', fontsize=12, fontweight='bold')
ax.set_title('Healthcare Facilities by Specialty - Ghana', fontsize=14, fontweight='bold')
ax.grid(axis='y', alpha=0.3)

# Add value labels on bars
for bar in bars:
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height,
            f'{int(height)}',
            ha='center', va='bottom', fontweight='bold')

plt.tight_layout()
plt.show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2. Medical Deserts by Region

# COMMAND ----------
# Analyze by region
region_analysis = facilities_df.groupBy("address_stateorregion").agg(
    count("*").alias("total"),
    count(when(lower(col("specialties")).contains("cardiology"), 1)).alias("cardiology"),
    count(when(lower(col("specialties")).contains("neurology"), 1)).alias("neurology"),
    count(when(lower(col("specialties")).contains("emergency"), 1)).alias("emergency")
).toPandas()

# Sort by total facilities
region_analysis = region_analysis.sort_values('total', ascending=True).head(15)

# Create horizontal bar chart
fig, ax = plt.subplots(figsize=(12, 8))

x = range(len(region_analysis))
width = 0.25

bars1 = ax.barh([i - width for i in x], region_analysis['cardiology'], width, label='Cardiology', color='#ff7f0e')
bars2 = ax.barh(x, region_analysis['neurology'], width, label='Neurology', color='#2ca02c')
bars3 = ax.barh([i + width for i in x], region_analysis['emergency'], width, label='Emergency', color='#d62728')

ax.set_yticks(x)
ax.set_yticklabels(region_analysis['address_stateorregion'])
ax.set_xlabel('Number of Facilities', fontsize=12, fontweight='bold')
ax.set_title('Critical Specialties by Region (Bottom 15 Regions)', fontsize=14, fontweight='bold')
ax.legend()
ax.grid(axis='x', alpha=0.3)

plt.tight_layout()
plt.show()

# Identify deserts
deserts = region_analysis[region_analysis['cardiology'] < 2]
print(f"\n🚨 MEDICAL DESERTS DETECTED: {len(deserts)} regions with <2 cardiology facilities")

# COMMAND ----------
# MAGIC %md
# MAGIC ## 3. Capability Gaps

# COMMAND ----------
# Calculate capability gaps
gaps = {
    'Cardiology\nwithout ECG': facilities_df.filter(
        lower(col("specialties")).contains("cardiology") &
        (~lower(col("equipment")).contains("ecg") | col("equipment").isNull())
    ).count(),
    'Surgery\nwithout OR': facilities_df.filter(
        lower(col("specialties")).contains("surgery") &
        (~lower(col("equipment")).contains("or") | col("equipment").isNull())
    ).count(),
    'Neurology\nwithout CT/MRI': facilities_df.filter(
        lower(col("specialties")).contains("neurology") &
        (~lower(col("equipment")).contains("ct") & ~lower(col("equipment")).contains("mri") | col("equipment").isNull())
    ).count()
}

# Create bar chart
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(gaps.keys(), gaps.values(), color='#d62728', alpha=0.8)
ax.set_ylabel('Number of Facilities', fontsize=12, fontweight='bold')
ax.set_title('Capability Gaps - Facilities Missing Required Equipment', fontsize=14, fontweight='bold')
ax.grid(axis='y', alpha=0.3)

# Add value labels
for bar in bars:
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height,
            f'{int(height)}',
            ha='center', va='bottom', fontweight='bold', fontsize=12)

plt.tight_layout()
plt.show()

print(f"\n⚠️ Total capability gaps detected: {sum(gaps.values())}")

# COMMAND ----------
# MAGIC %md
# MAGIC ## 4. Regional Healthcare Capacity

# COMMAND ----------
# Top 10 regions by total facilities
top_regions = facilities_df.groupBy("address_stateorregion").agg(
    count("*").alias("facilities")
).orderBy(col("facilities").desc()).limit(10).toPandas()

# Create bar chart
fig, ax = plt.subplots(figsize=(12, 6))
bars = ax.bar(top_regions['address_stateorregion'], top_regions['facilities'], 
              color='#2ca02c', alpha=0.8)
ax.set_xlabel('Region', fontsize=12, fontweight='bold')
ax.set_ylabel('Number of Facilities', fontsize=12, fontweight='bold')
ax.set_title('Top 10 Regions by Healthcare Facilities', fontsize=14, fontweight='bold')
ax.grid(axis='y', alpha=0.3)
plt.xticks(rotation=45, ha='right')

# Add value labels
for bar in bars:
    height = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2., height,
            f'{int(height)}',
            ha='center', va='bottom', fontweight='bold')

plt.tight_layout()
plt.show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## 5. Emergency Response Capability

# COMMAND ----------
# Analyze emergency response capability by city
emergency_cities = facilities_df.filter(
    lower(col("specialties")).contains("emergency")
).groupBy("address_city").agg(
    count("*").alias("emergency_facilities"),
    count(when(lower(col("specialties")).contains("cardiology"), 1)).alias("cardiac_ready"),
    count(when(lower(col("specialties")).contains("neurology"), 1)).alias("stroke_ready")
).orderBy(col("emergency_facilities").desc()).limit(10).toPandas()

# Create grouped bar chart
fig, ax = plt.subplots(figsize=(12, 6))

x = range(len(emergency_cities))
width = 0.25

bars1 = ax.bar([i - width for i in x], emergency_cities['emergency_facilities'], 
               width, label='Total Emergency', color='#1f77b4')
bars2 = ax.bar(x, emergency_cities['cardiac_ready'], 
               width, label='Cardiac Ready', color='#ff7f0e')
bars3 = ax.bar([i + width for i in x], emergency_cities['stroke_ready'], 
               width, label='Stroke Ready', color='#2ca02c')

ax.set_xticks(x)
ax.set_xticklabels(emergency_cities['address_city'], rotation=45, ha='right')
ax.set_ylabel('Number of Facilities', fontsize=12, fontweight='bold')
ax.set_title('Emergency Response Capability by City (Top 10)', fontsize=14, fontweight='bold')
ax.legend()
ax.grid(axis='y', alpha=0.3)

plt.tight_layout()
plt.show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## 6. Summary Dashboard

# COMMAND ----------
# Create summary statistics
total_facilities = facilities_df.count()
with_specialties = facilities_df.filter(col("specialties").isNotNull()).count()
regions = facilities_df.select("address_stateorregion").distinct().count()
cities = facilities_df.select("address_city").distinct().count()

cardiology_count = facilities_df.filter(lower(col("specialties")).contains("cardiology")).count()
neurology_count = facilities_df.filter(lower(col("specialties")).contains("neurology")).count()
emergency_count = facilities_df.filter(lower(col("specialties")).contains("emergency")).count()

# Create summary figure
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(14, 10))

# 1. Overall coverage
coverage_data = [with_specialties, total_facilities - with_specialties]
colors = ['#2ca02c', '#d62728']
ax1.pie(coverage_data, labels=['With Specialties', 'Without Specialties'], 
        autopct='%1.1f%%', colors=colors, startangle=90)
ax1.set_title('Specialty Coverage', fontsize=12, fontweight='bold')

# 2. Geographic distribution
geo_data = [regions, cities, total_facilities]
ax2.bar(['Regions', 'Cities', 'Facilities'], geo_data, color=['#1f77b4', '#ff7f0e', '#2ca02c'])
ax2.set_title('Geographic Distribution', fontsize=12, fontweight='bold')
ax2.set_ylabel('Count', fontweight='bold')
for i, v in enumerate(geo_data):
    ax2.text(i, v, str(v), ha='center', va='bottom', fontweight='bold')

# 3. Critical specialties
specialty_data = [cardiology_count, neurology_count, emergency_count]
ax3.barh(['Cardiology', 'Neurology', 'Emergency'], specialty_data, 
         color=['#ff7f0e', '#2ca02c', '#d62728'])
ax3.set_title('Critical Specialties', fontsize=12, fontweight='bold')
ax3.set_xlabel('Number of Facilities', fontweight='bold')
for i, v in enumerate(specialty_data):
    ax3.text(v, i, f' {v}', va='center', fontweight='bold')

# 4. Key metrics
metrics_text = f"""
MEDROUTE AI - GHANA HEALTHCARE

Total Facilities: {total_facilities}
Regions Covered: {regions}
Cities Covered: {cities}

Critical Specialties:
  • Cardiology: {cardiology_count}
  • Neurology: {neurology_count}
  • Emergency: {emergency_count}

Medical Deserts: {len(deserts)} regions
Capability Gaps: {sum(gaps.values())} facilities

Status: PRODUCTION READY ✅
"""
ax4.text(0.1, 0.5, metrics_text, fontsize=11, family='monospace',
         verticalalignment='center', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))
ax4.axis('off')

plt.suptitle('MEDROUTE AI - Healthcare Infrastructure Summary', 
             fontsize=16, fontweight='bold', y=0.98)
plt.tight_layout()
plt.show()

# COMMAND ----------
# MAGIC %md
# MAGIC ## ✅ Visualizations Complete
# MAGIC 
# MAGIC **Charts Created:**
# MAGIC 1. ✅ Specialty Distribution
# MAGIC 2. ✅ Medical Deserts by Region
# MAGIC 3. ✅ Capability Gaps
# MAGIC 4. ✅ Regional Healthcare Capacity
# MAGIC 5. ✅ Emergency Response Capability
# MAGIC 6. ✅ Summary Dashboard
# MAGIC 
# MAGIC **Use these for:**
# MAGIC - Demo presentation slides
# MAGIC - Challenge submission
# MAGIC - Stakeholder reports
# MAGIC - Social media posts
# MAGIC 
# MAGIC **Export:** Right-click any chart → Save Image
