
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    ConfusionMatrixDisplay
)

# ==================================================
# 1. FILE SETUP
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "crashes_2026_cleaned.csv"
OUTPUT_DIR = BASE_DIR / "model_results"
OUTPUT_DIR.mkdir(exist_ok=True)

RANDOM_STATE = 42

if not DATA_FILE.exists():
    raise FileNotFoundError(
        f"Cannot find {DATA_FILE.name}\n"
        "Put the cleaned CSV in the same folder as this script."
    )

print("\n========== LOADING DATA ==========")

df = pd.read_csv(DATA_FILE, low_memory=False)
df.columns = df.columns.str.strip()

print("Rows:", len(df))
print("Columns:", len(df.columns))
print("\nAvailable columns:")
print(df.columns.tolist())

# ==================================================
# 2. CHECK AND PREPARE TARGET
# ==================================================

print("\n========== TARGET VARIABLE ==========")

if "Injury or Fatal" in df.columns:
    # Use the target created by the earlier analysis.
    target = pd.to_numeric(
        df["Injury or Fatal"], errors="coerce"
    )

elif {"NumberInjured", "NumberKilled"}.issubset(df.columns):
    # Reconstruct the target from injury and fatality counts.
    injured = pd.to_numeric(
        df["NumberInjured"], errors="coerce"
    )
    killed = pd.to_numeric(
        df["NumberKilled"], errors="coerce"
    )

    valid = injured.notna() & killed.notna()
    target = pd.Series(np.nan, index=df.index)

    target.loc[valid] = (
        (injured.loc[valid] > 0) |
        (killed.loc[valid] > 0)
    ).astype(int)

else:
    raise ValueError(
        "No valid target found. Check for 'Injury or Fatal' "
        "or both 'NumberInjured' and 'NumberKilled'."
    )

valid_rows = target.isin([0, 1])
df = df.loc[valid_rows].copy()
y = target.loc[valid_rows].astype(int)

if y.nunique() != 2:
    raise ValueError("Target must contain both classes: 0 and 1.")

print("0 = No Injury")
print("1 = Injury or Fatal")
print(y.value_counts().sort_index())

# ==================================================
# 3. SELECT PREDICTOR FEATURES
# ==================================================

# These describe conditions, not the outcome itself.
# Only columns that actually exist will be selected.

candidate_features = [
    "Day Of Week",
    "Time Of Day",
    "Weather 1",
    "Road Condition 1",
    "LightingDescription",
    "Collision Type Description",
    "IsFreeway"
]

features = [
    col for col in candidate_features
    if col in df.columns
]

if not features:
    raise ValueError(
        "No expected feature columns found. "
        "Review the printed column list."
    )

X = df[features].copy()

# Normalize values so columns can be encoded consistently.
for col in features:
    X[col] = X[col].astype("string")
    X[col] = X[col].str.strip()
    X[col] = X[col].replace("", pd.NA)
    X[col] = X[col].fillna("Missing").astype(str)

print("\n========== FEATURES ==========")
print(features)

print("\nMissing values in the original feature columns:")
print(df[features].isna().sum())

print("\n========== IMPORTANT ==========")
print("Outcome columns are NOT included as predictors.")
print("NumberInjured and NumberKilled are excluded.")
print("This prevents direct target leakage.")

# ==================================================
# 4. TRAIN / TEST SPLIT
# ==================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=RANDOM_STATE,
    stratify=y
)

print("\n========== DATA SPLIT ==========")
print("Training rows:", len(X_train))
print("Testing rows:", len(X_test))

# ==================================================
# 5. CREATE PREPROCESSOR
# ==================================================

def make_preprocessor():
    return ColumnTransformer(
        transformers=[
            (
                "categorical",
                OneHotEncoder(
                    handle_unknown="ignore"
                ),
                features
            )
        ]
    )

# ==================================================
# 6. DEFINE TWO MODELS
# ==================================================

models = {
    "Logistic Regression": Pipeline([
        ("preprocessor", make_preprocessor()),
        ("classifier", LogisticRegression(
            max_iter=1000,
            random_state=RANDOM_STATE
        ))
    ]),

    "Decision Tree": Pipeline([
        ("preprocessor", make_preprocessor()),
        ("classifier", DecisionTreeClassifier(
            max_depth=8,
            min_samples_leaf=50,
            random_state=RANDOM_STATE
        ))
    ])
}

# ==================================================
# 7. TRAIN AND EVALUATE
# ==================================================

results = []
trained_models = {}

for name, model in models.items():

    print(f"\n========== {name.upper()} ==========")

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)
    precision = precision_score(
        y_test, predictions, zero_division=0
    )
    recall = recall_score(
        y_test, predictions, zero_division=0
    )
    f1 = f1_score(
        y_test, predictions, zero_division=0
    )

    results.append({
        "Model": name,
        "Accuracy": accuracy,
        "Precision": precision,
        "Recall": recall,
        "F1 Score": f1
    })

    trained_models[name] = model

    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1 Score:  {f1:.4f}")

    report = classification_report(
        y_test,
        predictions,
        labels=[0, 1],
        target_names=["No Injury", "Injury/Fatal"],
        zero_division=0
    )

    print("\nClassification Report:")
    print(report)

    # Save text report
    safe_name = name.lower().replace(" ", "_")

    with open(
        OUTPUT_DIR / f"{safe_name}_report.txt",
        "w",
        encoding="utf-8"
    ) as f:
        f.write(report)

    # Save confusion matrix graph
    cm = confusion_matrix(
        y_test, predictions, labels=[0, 1]
    )

    fig, ax = plt.subplots(figsize=(7, 5))

    display = ConfusionMatrixDisplay(
        confusion_matrix=cm,
        display_labels=["No Injury", "Injury/Fatal"]
    )

    display.plot(
        ax=ax,
        cmap="Blues",
        values_format="d",
        colorbar=False
    )

    ax.set_title(f"{name} - Confusion Matrix")
    fig.tight_layout()

    fig.savefig(
        OUTPUT_DIR / f"{safe_name}_confusion_matrix.png",
        dpi=200
    )

    plt.close(fig)

# ==================================================
# 8. SAVE MODEL COMPARISON
# ==================================================

results_df = pd.DataFrame(results)

print("\n========== MODEL COMPARISON ==========")
print(results_df.round(4).to_string(index=False))

results_df.to_csv(
    OUTPUT_DIR / "model_comparison.csv",
    index=False
)

# ==================================================
# 9. MODEL COMPARISON GRAPH
# ==================================================

plot_data = results_df.set_index("Model")[
    ["Accuracy", "Precision", "Recall", "F1 Score"]
]

ax = plot_data.plot(
    kind="bar",
    figsize=(10, 6),
    rot=0
)

ax.set_title("Logistic Regression vs Decision Tree")
ax.set_ylabel("Score")
ax.set_ylim(0, 1)
ax.legend(loc="upper right")
ax.grid(axis="y", alpha=0.25)

plt.tight_layout()
plt.savefig(
    OUTPUT_DIR / "model_comparison_chart.png",
    dpi=200
)
plt.close()

# ==================================================
# 10. DECISION TREE FEATURE IMPORTANCE
# ==================================================

tree_pipeline = trained_models["Decision Tree"]

encoder = tree_pipeline.named_steps["preprocessor"]

encoded_names = encoder.get_feature_names_out()

tree = tree_pipeline.named_steps["classifier"]

importance = pd.DataFrame({
    "Feature": encoded_names,
    "Importance": tree.feature_importances_
})

importance = importance.sort_values(
    "Importance", ascending=False
)

importance.to_csv(
    OUTPUT_DIR / "decision_tree_feature_importance.csv",
    index=False
)

top_features = importance.head(12).iloc[::-1]

fig, ax = plt.subplots(figsize=(11, 7))

ax.barh(
    top_features["Feature"],
    top_features["Importance"]
)

ax.set_title("Top Decision Tree Features")
ax.set_xlabel("Feature Importance")

plt.tight_layout()
plt.savefig(
    OUTPUT_DIR / "decision_tree_feature_importance.png",
    dpi=200
)
plt.close()

# ==================================================
# 11. SUMMARY AND FINAL CHECK
# ==================================================

print("\n========== FINAL SUMMARY ==========")

best_recall = results_df.loc[
    results_df["Recall"].idxmax(), "Model"
]

best_f1 = results_df.loc[
    results_df["F1 Score"].idxmax(), "Model"
]

print("Best injury/fatal recall:", best_recall)
print("Best F1 score:", best_f1)

print("\nFiles saved in:")
print(OUTPUT_DIR)

for file in sorted(OUTPUT_DIR.iterdir()):
    print(" -", file.name)

print("\n========== FINISHED SUCCESSFULLY ==========")
