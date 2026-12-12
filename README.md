# California Traffic Collision Analysis

**COMP 644 – Final Project**  
**Roman Pama**  
California State University, Northridge

## Project Overview

For this project, I analyzed California traffic collision data to look for patterns related to injuries and fatalities. The main goal was to understand how factors such as **weather, lighting, road conditions, and collision types** are related to crash outcomes.

I used **Apache Spark, PySpark, Spark SQL, and machine learning** to process and analyze collision records from 2024 through 2026.

## Project Implementation

The project was divided into five main components:

- **Data Ingestion and Storage:** Loaded and prepared the collision and party records. The final Spark pipeline processed approximately **1.008 GiB of raw data**.
- **Distributed Processing:** Used PySpark and Spark SQL to combine records, perform aggregations, and analyze collision patterns. The final processing stage preserved **1,086,337 crash records**.
- **Structured Streaming:** Tested historical collision event processing using Spark Structured Streaming and Apache Kafka. Both experiments successfully validated **1,000 events each**.
- **Machine Learning:** Developed Logistic Regression and Decision Tree models using scikit-learn, followed by a Logistic Regression model using **Spark MLlib**.
- **Visualization and Reporting:** Created charts, result tables, and a dashboard to present the findings.

Spark and Kafka streaming were tested separately using historical records rather than a live data source.

## Machine Learning Results

The machine learning portion focused on predicting whether a recorded collision involved an injury or fatality.

The final **Spark MLlib Logistic Regression** model produced the following results:

| Evaluation Metric | Result |
|---|---|
| **Accuracy** | 63.02% |
| **Precision** | 63.51% |
| **Recall** | 68.01% |
| **F1 Score** | 65.68% |
| **ROC-AUC** | 0.6797 |

The model correctly identified **15,192 injury or fatality cases**, although it still missed 7,147 cases.

These results showed that the model could identify some patterns associated with injury outcomes, but there is still room for improvement.

## Key Findings

Some of the main findings from the analysis were:

- **Rear-end collisions** were the most common collision type, accounting for approximately 30% of reported crashes across the three years.
- **Sideswipe collisions** accounted for approximately 22–23% of reported crashes.
- Some collision records contained missing or unknown injury information, especially in 2026.
- Missing information affected how the data could be analyzed and used for machine learning.
- The final Spark MLlib model achieved **68.01% recall** for injury and fatality classification.

## Challenges and Limitations

One of the main challenges was combining the crash and party records without creating duplicate collisions. I addressed this by aggregating the party records before joining them with the crash data.

Another challenge was handling missing injury information. I kept unknown outcomes separate instead of treating them as collisions without injuries.

I also encountered Spark configuration issues on Windows and used **Ubuntu through WSL2** to complete the final processing.

The project was tested using local Spark execution, and the streaming experiments used historical collision records rather than live traffic data.

## Conclusion

Overall, this project helped me understand how **Big Data processing, streaming, and machine learning** can be used together to analyze traffic collision information.

I was able to process over one million crash records, identify patterns in the data, and evaluate a machine learning model using Spark MLlib.

One of the biggest things I learned was the importance of **data cleaning, handling missing values, and validating results** before interpreting the analysis.

With more time, I would improve the model's predictions, test additional features, and explore connecting Kafka directly to Spark for real-time processing.
