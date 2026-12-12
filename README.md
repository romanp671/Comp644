# Customer Retention Prediction in E-Commerce

COMP 641 Final Project

## About the project

For this project, I looked at customer churn in an e-commerce dataset. I wanted to see which customer characteristics were related to leaving and whether machine learning could help predict churn.

I used Python to clean the data, make charts, train several models, and compare the results. I also used K-Means clustering to look at different customer groups.

## Dataset

I used the **E Commerce Dataset.xlsx** file, on the **E Comm** sheet. The original dataset has 5,630 rows. After removing 556 repeated records based on the same features and churn outcome, I used 5,074 rows for modeling. These repeated rows are not necessarily duplicate customers.

Dataset source: [Kaggle — E-Commerce Customer Churn](https://www.kaggle.com/datasets/ankitverma2010/ecommerce-customer-churn-analysis-and-prediction)

The target column is `Churn`, where `0` means the customer stayed and `1` means the customer left.

## What I did

- Checked the data for missing values and repeated records.
- Explored churn, tenure, complaints, satisfaction, and other customer information.
- Trained Logistic Regression, KNN, and Random Forest models.
- Compared the models with an always-stay baseline and a Linear Regression benchmark.
- Evaluated accuracy, precision, recall, F1 score, and ROC AUC.
- Used K-Means to explore customer segments.

## Results

These results are from a 75/25 training and testing split (`random_state=42`).

| Model | Accuracy | Recall | F1 score |
| Logistic Regression | 88.42% | 47.14% | 57.39% |
| KNN | 87.55% | 30.95% | 45.14% |
| Random Forest | 93.93% | 67.14% | 78.55% |

Random Forest performed best in this comparison. Its recall was still lower than its accuracy, so it missed some customers who actually churned. The results apply to this dataset and test split; more testing would be needed before using the model in a real business.

## How to run it

Open the project folder in VS Code. Make sure the Excel file is in `data/E Commerce Dataset.xlsx`, then run:

```powershell
py -m pip install -r requirements.txt
py run_analysis.py
py linear_regression_benchmark.py
py make_final_charts.py
py make_chart_options.py
py verify_results.py
```

The scripts save the charts in `results/figures` and the tables in `results/tables`.

## Main files

- `run_analysis.py` — data cleaning, analysis, model training, and evaluation
- `linear_regression_benchmark.py` — comparison with the benchmark models
- `make_final_charts.py` and `make_chart_options.py` — additional charts
- `verify_results.py` — checks that the main results were generated
- `results/` — saved figures and tables

This project uses Python, Pandas, NumPy, scikit-learn, Matplotlib, and openpyxl.
