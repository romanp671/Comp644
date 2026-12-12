import pandas as pd
import matplotlib.pyplot as plt


# -------------------------------------------------
# 1. LOAD THE DATASET
# -------------------------------------------------

df = pd.read_csv("crashes_2026.csv", low_memory=False)

# Clean extra spaces and tabs from column names
df.columns = df.columns.str.strip()

print("\n==============================")
print("DATASET SUMMARY")
print("==============================")

print("Dataset size:", df.shape)
print("Number of rows:", len(df))
print("Number of columns:", len(df.columns))


# -------------------------------------------------
# 2. PREPARE CRASH OUTCOME
# -------------------------------------------------

# Make sure injury and fatality columns are numeric
df["NumberInjured"] = pd.to_numeric(
    df["NumberInjured"],
    errors="coerce"
).fillna(0)

df["NumberKilled"] = pd.to_numeric(
    df["NumberKilled"],
    errors="coerce"
).fillna(0)


def classify_outcome(row):
    if row["NumberKilled"] > 0:
        return "Fatal"
    elif row["NumberInjured"] > 0:
        return "Injury"
    else:
        return "No Injury"


df["Crash Outcome"] = df.apply(classify_outcome, axis=1)


print("\n==============================")
print("CRASH OUTCOME COUNTS")
print("==============================")

print(df["Crash Outcome"].value_counts())


# -------------------------------------------------
# 3. CHECK MISSING VALUES
# -------------------------------------------------

important_cols = [
    "Crash Date Time",
    "Day Of Week",
    "Weather 1",
    "Road Condition 1",
    "LightingDescription",
    "Collision Type Description",
    "NumberInjured",
    "NumberKilled"
]

print("\n==============================")
print("MISSING VALUES")
print("==============================")

print(df[important_cols].isnull().sum())


# -------------------------------------------------
# 4. GRAPH 1 - CRASH OUTCOME DISTRIBUTION
# -------------------------------------------------

outcome_counts = df["Crash Outcome"].value_counts()

plt.figure(figsize=(8, 5))

outcome_counts.plot(kind="bar")

plt.title("2026 California Crash Outcomes")
plt.xlabel("Crash Outcome")
plt.ylabel("Number of Crashes")

plt.xticks(rotation=0)

plt.tight_layout()

# Save graph
plt.savefig(
    "crash_outcome_distribution.png",
    dpi=300
)

plt.show()


# -------------------------------------------------
# 5. CREATE TIME OF DAY VARIABLE
# -------------------------------------------------

df["Crash Date Time"] = pd.to_datetime(
    df["Crash Date Time"],
    errors="coerce"
)

df["Hour"] = df["Crash Date Time"].dt.hour


def time_period(hour):
    if pd.isna(hour):
        return "Unknown"
    elif 5 <= hour < 12:
        return "Morning"
    elif 12 <= hour < 17:
        return "Afternoon"
    elif 17 <= hour < 21:
        return "Evening"
    else:
        return "Late Night"


df["Time Of Day"] = df["Hour"].apply(time_period)


print("\n==============================")
print("TIME OF DAY COUNTS")
print("==============================")

print(df["Time Of Day"].value_counts())


# -------------------------------------------------
# 6. CREATE BINARY OUTCOME FOR MODELING
# -------------------------------------------------

# 0 = No injury
# 1 = Injury or fatal

df["Injury or Fatal"] = (
    (df["NumberInjured"] > 0)
    |
    (df["NumberKilled"] > 0)
).astype(int)


print("\n==============================")
print("BINARY OUTCOME COUNTS")
print("==============================")

print(df["Injury or Fatal"].value_counts())


# -------------------------------------------------
# 7. GRAPH 2 - INJURY/FATAL RATE BY TIME OF DAY
# -------------------------------------------------

time_rates = (
    df.groupby("Time Of Day")["Injury or Fatal"]
    .mean()
    .mul(100)
)

print("\n==============================")
print("INJURY/FATAL RATE BY TIME OF DAY")
print("==============================")

print(time_rates)


plt.figure(figsize=(8, 5))

time_rates.plot(kind="bar")

plt.title("Injury or Fatal Crash Rate by Time of Day")
plt.xlabel("Time of Day")
plt.ylabel("Percentage of Crashes")

plt.xticks(rotation=0)

plt.tight_layout()

# Save graph
plt.savefig(
    "crash_rate_by_time.png",
    dpi=300
)

plt.show()


# -------------------------------------------------
# 8. INSPECT VARIABLES FOR FUTURE MODELING
# -------------------------------------------------

check_cols = [
    "Weather 1",
    "Road Condition 1",
    "LightingDescription",
    "Collision Type Description",
    "Day Of Week",
    "IsFreeway",
    "HitRun"
]


print("\n==============================")
print("VARIABLE VALUE COUNTS")
print("==============================")


for col in check_cols:

    print("\n------------------------------")
    print(col)
    print("------------------------------")

    print(
        df[col]
        .value_counts(dropna=False)
        .head(20)
    )


# -------------------------------------------------
# 9. SAVE A SMALLER CLEANED VERSION
# -------------------------------------------------

selected_cols = [
    "Collision Id",
    "Crash Date Time",
    "Day Of Week",
    "Weather 1",
    "Road Condition 1",
    "LightingDescription",
    "Collision Type Description",
    "IsFreeway",
    "HitRun",
    "NumberInjured",
    "NumberKilled",
    "Crash Outcome",
    "Injury or Fatal",
    "Hour",
    "Time Of Day",
    "Latitude",
    "Longitude"
]

clean_df = df[selected_cols].copy()

clean_df.to_csv(
    "crashes_2026_cleaned.csv",
    index=False
)


print("\n==============================")
print("FINISHED")
print("==============================")

print("Created:")
print("1. crash_outcome_distribution.png")
print("2. crash_rate_by_time.png")
print("3. crashes_2026_cleaned.csv")

# -------------------------------------------------
# 10. GRAPH 3 - INJURY/FATAL RATE BY LIGHTING
# -------------------------------------------------

lighting_rates = (
    df.dropna(subset=["LightingDescription"])
    .groupby("LightingDescription")["Injury or Fatal"]
    .mean()
    .mul(100)
    .sort_values(ascending=False)
)

print("\n==============================")
print("INJURY/FATAL RATE BY LIGHTING")
print("==============================")

print(lighting_rates)

plt.figure(figsize=(10, 6))

lighting_rates.plot(kind="bar")

plt.title("Injury or Fatal Crash Rate by Lighting Condition")
plt.xlabel("Lighting Condition")
plt.ylabel("Percentage of Crashes")

plt.xticks(rotation=35, ha="right")

plt.tight_layout()

plt.savefig(
    "crash_rate_by_lighting.png",
    dpi=300
)

plt.show()

# -------------------------------------------------
# GRAPH 3 - INJURY/FATAL RATE BY LIGHTING
# -------------------------------------------------

lighting_rates = (
    df.dropna(subset=["LightingDescription"])
    .groupby("LightingDescription")["Injury or Fatal"]
    .mean()
    .mul(100)
    .sort_values(ascending=False)
)

print("\n==============================")
print("INJURY/FATAL RATE BY LIGHTING")
print("==============================")

print(lighting_rates)

plt.figure(figsize=(10, 6))
lighting_rates.plot(kind="bar")

plt.title("Injury or Fatal Crash Rate by Lighting Condition")
plt.xlabel("Lighting Condition")
plt.ylabel("Percentage of Crashes")

plt.xticks(rotation=35, ha="right")
plt.tight_layout()

plt.savefig("crash_rate_by_lighting.png", dpi=300)
plt.show()