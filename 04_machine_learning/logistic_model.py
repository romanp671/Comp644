import pandas as pd
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

df = pd.read_csv(
    "crashes_2026_cleaned.csv",
    low_memory=False
)

print("\n==============================")
print("LOGISTIC REGRESSION")
print("==============================")

print("Dataset size:", df.shape)

features = [
    "Time Of Day",
    "LightingDescription",
    "Collision Type Description",
    "Day Of Week",
    "Weather 1"
]

target = "Injury or Fatal"


model_df = df[features + [target]].copy()

for column in features:

    model_df[column] = (
        model_df[column]
        .fillna("UNKNOWN")
        .astype(str)
        .str.strip()
    )

    model_df.loc[
        model_df[column] == "",
        column
    ] = "UNKNOWN"


model_df[target] = pd.to_numeric(
    model_df[target],
    errors="coerce"
)

model_df = model_df.dropna(subset=[target])

model_df[target] = model_df[target].astype(int)


print("\nRows used for modeling:")
print(len(model_df))

print("\nTarget counts:")
print(model_df[target].value_counts())

X = model_df[features]

y = model_df[target]


X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)


print("\nTraining records:")
print(len(X_train))

print("\nTesting records:")
print(len(X_test))


preprocessor = ColumnTransformer(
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

model = Pipeline(
    steps=[
        (
            "preprocessor",
            preprocessor
        ),
        (
            "logistic_regression",
            LogisticRegression(
                max_iter=1000
            )
        )
    ]
)

print("\nTraining model...")

model.fit(
    X_train,
    y_train
)

print("Training complete.")

predictions = model.predict(
    X_test
)

accuracy = accuracy_score(
    y_test,
    predictions
)

precision = precision_score(
    y_test,
    predictions,
    zero_division=0
)

recall = recall_score(
    y_test,
    predictions,
    zero_division=0
)

f1 = f1_score(
    y_test,
    predictions,
    zero_division=0
)


print("\n==============================")
print("MODEL RESULTS")
print("==============================")

print(f"Accuracy:  {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall:    {recall:.4f}")
print(f"F1 Score:  {f1:.4f}")


print("\nClassification Report:")
print(
    classification_report(
        y_test,
        predictions,
        target_names=[
            "No Injury",
            "Injury/Fatal"
        ],
        zero_division=0
    )
)

cm = confusion_matrix(
    y_test,
    predictions
)

print("\nConfusion Matrix:")
print(cm)


plt.figure(
    figsize=(6, 5)
)

plt.imshow(cm)

plt.title(
    "Logistic Regression Confusion Matrix"
)

plt.xlabel(
    "Predicted Outcome"
)

plt.ylabel(
    "Actual Outcome"
)

plt.xticks(
    [0, 1],
    [
        "No Injury",
        "Injury/Fatal"
    ]
)

plt.yticks(
    [0, 1],
    [
        "No Injury",
        "Injury/Fatal"
    ]
)


# Put numbers inside boxes
for i in range(2):
    for j in range(2):

        plt.text(
            j,
            i,
            cm[i, j],
            ha="center",
            va="center"
        )


plt.tight_layout()

plt.savefig(
    "logistic_confusion_matrix.png",
    dpi=300
)

plt.show()

encoder = (
    model
    .named_steps["preprocessor"]
    .named_transformers_["categorical"]
)

feature_names = encoder.get_feature_names_out(
    features
)

coefficients = (
    model
    .named_steps["logistic_regression"]
    .coef_[0]
)


coefficient_df = pd.DataFrame(
    {
        "Feature": feature_names,
        "Coefficient": coefficients
    }
)


coefficient_df["Absolute Coefficient"] = (
    coefficient_df["Coefficient"].abs()
)


top_features = (
    coefficient_df
    .sort_values(
        "Absolute Coefficient",
        ascending=False
    )
    .head(15)
)


print("\n==============================")
print("TOP MODEL COEFFICIENTS")
print("==============================")

print(
    top_features[
        [
            "Feature",
            "Coefficient"
        ]
    ].to_string(
        index=False
    )
)


coefficient_df.to_csv(
    "logistic_regression_coefficients.csv",
    index=False
)


print("\n==============================")
print("FINISHED")
print("==============================")

print("Created:")
print("1. logistic_confusion_matrix.png")
print("2. logistic_regression_coefficients.csv")