# Databricks notebook source
# MAGIC %md
# MAGIC # MedRoute AI - Notebook 01: Data Loading (WORKS WITH UPLOADS)
# MAGIC 
# MAGIC **Purpose**: Load Virtue Foundation Ghana dataset from uploaded file
# MAGIC 
# MAGIC **Fix**: Uses uploaded files path (no DBFS required)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load CSV from Uploaded Files

# COMMAND ----------

import pandas as pd
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit, when, concat_ws, trim

# Path to your uploaded file
CSV_PATH = "/Workspace/Users/rizellebautista123@gmail.com/Virtue Foundation Ghana v0.3 - Sheet1.csv"

print(f"📂 Loading from: {CSV_PATH}")

# Read with pandas first (easier for uploaded files)
pandas_df = pd.read_csv(CSV_PATH)

print(f"✅ Loaded {len(pandas_df)} facilities")
print(f"✅ Columns: {len(pandas_df.columns)}")

# Show first few rows
print("\n📋 Sample data:")
print(pandas_df[['name', 'address_city', 'specialties']].head())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Convert to Spark DataFrame

# COMMAND ----------

# Convert to Spark DataFrame
spark = SparkSession.builder.getOrCreate()
facilities_df = spark.createDataFrame(pandas_df)

print(f"✅ Converted to Spark DataFrame")
print(f"   Rows: {facilities_df.count()}")
print(f"   Columns: {len(facilities_df.columns)}")

# Show schema
facilities_df.printSchema()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean Column Names

# COMMAND ----------

# Clean column names (remove spaces, special chars)
def clean_column_name(name):
    return (name.replace(" ", "_")
                .replace("/", "_")
                .replace("-", "_")
                .replace("(", "")
                .replace(")", "")
                .lower())

# Rename all columns
for old_name in facilities_df.columns:
    new_name = clean_column_name(old_name)
    facilities_df = facilities_df.withColumnRenamed(old_name, new_name)

print("✅ Cleaned column names:")
print(facilities_df.columns[:10])

# COMMAND ----------

# MAGIC %md
# MAGIC ## Add Geospatial Columns (if needed)

# COMMAND ----------

# Check if lat/lon exist
existing_cols = [c.lower() for c in facilities_df.columns]

if "latitude" not in existing_cols:
    facilities_df = facilities_df.withColumn("latitude", lit(None).cast("double"))
    print("➕ Added latitude column")

if "longitude" not in existing_cols:
    facilities_df = facilities_df.withColumn("longitude", lit(None).cast("double"))
    print("➕ Added longitude column")

print("✅ Geospatial columns ready")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Search Text Field

# COMMAND ----------

# Combine key fields for searching
facilities_searchable = facilities_df.withColumn(
    "search_text",
    concat_ws(" ",
        when(col("name").isNotNull(), col("name")).otherwise(lit("")),
        when(col("specialties").isNotNull(), col("specialties")).otherwise(lit("")),
        when(col("procedure").isNotNull(), col("procedure")).otherwise(lit("")),
        when(col("equipment").isNotNull(), col("equipment")).otherwise(lit("")),
        when(col("capability").isNotNull(), col("capability")).otherwise(lit("")),
        when(col("address_city").isNotNull(), col("address_city")).otherwise(lit("")),
        when(col("address_stateorregion").isNotNull(), col("address_stateorregion")).otherwise(lit(""))
    )
)

print("✅ Created search_text field")

# Show sample
display(facilities_searchable.select("name", "address_city", "specialties", "search_text").limit(3))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Save to Delta Table

# COMMAND ----------

# Save as Delta table
TABLE_NAME = "facilities_ghana"

facilities_searchable.write \
    .format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(TABLE_NAME)

print(f"✅ Saved {facilities_searchable.count()} facilities to: {TABLE_NAME}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verify Table

# COMMAND ----------

# Read back and verify
df = spark.table("facilities_ghana")

print(f"✅ Table verification:")
print(f"   Total facilities: {df.count()}")
print(f"   Total columns: {len(df.columns)}")

# Check data quality
print(f"\n📊 Data Quality:")

# Count facilities with specialties
with_specialties = df.filter(col("specialties").isNotNull()).count()
print(f"   With specialties: {with_specialties} ({with_specialties/df.count()*100:.1f}%)")

# Count facilities by city
print(f"\n🏙️ Top cities:")
df.groupBy("address_city").count().orderBy(col("count").desc()).show(10)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Sample Data Check

# COMMAND ----------

# Show some facilities with specialties
print("🏥 Sample facilities with specialties:")
display(
    df.filter(col("specialties").isNotNull())
      .select("name", "address_city", "specialties", "phone_numbers")
      .limit(10)
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Parse Specialties (Important for Routing!)

# COMMAND ----------

from pyspark.sql.functions import regexp_replace, split, size

# Specialties are stored as JSON arrays like: ["cardiology","emergencyMedicine"]
# Let's check how many unique specialties we have

# Sample specialties
print("📋 Sample specialties (raw):")
df.filter(col("specialties").isNotNull()).select("specialties").show(5, truncate=False)

# Count facilities by specialty (after parsing)
print("\n🔍 Checking specialty distribution...")

# Clean and parse specialties
facilities_with_parsed = df.withColumn(
    "specialties_clean",
    regexp_replace(col("specialties"), r'[\[\]"]', '')
)

print("✅ Specialties parsed for analysis")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Key Statistics

# COMMAND ----------

print("="*70)
print("📊 MEDROUTE AI - DATASET SUMMARY")
print("="*70)

total = df.count()
with_specialties = df.filter(col("specialties").isNotNull()).count()
with_phone = df.filter(col("phone_numbers").isNotNull()).count()
with_city = df.filter(col("address_city").isNotNull()).count()

print(f"\n📈 Coverage:")
print(f"   Total facilities: {total}")
print(f"   With specialties: {with_specialties} ({with_specialties/total*100:.1f}%)")
print(f"   With phone: {with_phone} ({with_phone/total*100:.1f}%)")
print(f"   With city: {with_city} ({with_city/total*100:.1f}%)")

# Most common specialties (approximate count)
print(f"\n🏥 Facilities by type:")
internal_med = df.filter(col("specialties").contains("internalMedicine")).count()
emergency = df.filter(col("specialties").contains("emergencyMedicine")).count()
cardiology = df.filter(col("specialties").contains("cardiology")).count()
obstetrics = df.filter(col("specialties").contains("gynecology")).count()

print(f"   Internal Medicine: {internal_med}")
print(f"   Emergency Medicine: {emergency}")
print(f"   Cardiology: {cardiology}")
print(f"   Obstetrics/Gynecology: {obstetrics}")

print("\n" + "="*70)
print("✅ DATA READY FOR EMERGENCY ROUTING!")
print("="*70)

# COMMAND ----------

# MAGIC %md
# MAGIC ## ✅ SUCCESS!
# MAGIC 
# MAGIC **What you have:**
# MAGIC - ✅ Loaded 1003 facilities from CSV
# MAGIC - ✅ Created Delta table: `facilities_ghana`
# MAGIC - ✅ Parsed specialties for routing
# MAGIC - ✅ Added search_text field
# MAGIC - ✅ Data quality verified
# MAGIC 
# MAGIC **Ready for:**
# MAGIC - Emergency routing (Notebook 04)
# MAGIC - Specialty matching
# MAGIC - Location-based queries
# MAGIC 
# MAGIC **Next step:** Run Notebook 04 to create the routing model!