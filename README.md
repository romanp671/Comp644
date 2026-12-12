California Traffic Collision Analysis

COMP 644 – Final Project
Roman Pama
California State University, Northridge

Project Overview

For this project, I analyzed traffic collision data from California to look for patterns related to injuries and fatalities. I wanted to see how different conditions, such as weather, lighting, road conditions, and collision types, were related to crash outcomes.

I used Python, Apache Spark, and machine learning to process the data and analyze the results. I also tested streaming methods using Spark Structured Streaming and Apache Kafka.

Dataset

I used California Crash Reporting System (CCRS) collision and party data from 2024, 2025, and 2026.

The dataset includes six CSV files:

crashes_2024.csv

crashes_2025.csv

crashes_2026.csv

parties_2024.csv

parties_2025.csv

parties_2026.csv

The combined raw files contain approximately 1.008 GiB of data, with:

1,086,337 crash records

2,120,639 party records

Over 3.2 million total source rows

The 2026 data was used for the main injury and fatality prediction analysis. The other years were included for additional analysis and larger-scale processing.

The original large CSV files are not uploaded to GitHub because of their size. They need to be obtained from the original CCRS data source and placed in the project folder to reproduce the analysis.

Tools Used

Python

Pandas and NumPy

Apache Spark and PySpark

Spark SQL

Spark Structured Streaming

Apache Kafka

Spark MLlib

scikit-learn

Matplotlib

Parquet

Docker and WSL2

Project Structure

The project is divided into five main parts.

1. Data Ingestion and Storage

I loaded the CSV files using PySpark and prepared the data for processing.

I cleaned column names, checked missing values, and combined the crash and party information.

I also saved the processed data in Parquet format.

2. Distributed Processing

I used Apache Spark to analyze the collision records.

This included grouping collisions by year, comparing collision types, and joining the different datasets.

The final batch processing test confirmed that 1,086,337 crash records were preserved after the join and Parquet read-back.

Spark was run locally rather than on a multi-computer cluster.

3. Structured Streaming

I tested two streaming approaches using historical collision records.

Spark Structured Streaming

Processed 1,000 historical collision events.

Used JSON files to simulate incoming records.

Checked that the events were processed correctly.

Apache Kafka

Used a producer and consumer to replay collision records.

Processed 1,000 events in four batches.

Verified that all 1,000 events were received during the test.

These were separate experiments. Kafka was not directly connected to Spark, and the data was not a live traffic feed.

4. Machine Learning

I used machine learning to classify whether a recorded collision involved an injury or fatality.

I first tested Logistic Regression and Decision Tree models using scikit-learn.

For the final Spark experiment, I used Spark MLlib Logistic Regression with collision type, weather, road condition, and lighting information.

Missing injury outcomes were excluded from the final supervised model.

Final Spark MLlib Results

Metric

Result

Accuracy

63.02%

Precision

63.51%

Recall

68.01%

F1 Score

65.68%

ROC-AUC

0.6797

The model correctly identified 15,192 injury or fatality cases but missed 7,147.

These results show that the model found some useful patterns, but its predictions are not accurate enough for real-world safety decisions without further improvements.

5. Visualization and Reporting

I created charts and a dashboard to show the results.

The visualizations include:

Collision types

Collision patterns across different years

Missing injury and fatality outcomes

Machine learning performance

Streaming processing results

The project also includes saved result tables and summary reports.

Main Findings

Some of the main findings from the analysis were:

Rear-end collisions were the most common collision type in the 2026 data.

Rear-end collisions accounted for about 30% of reported crashes across the three years.

Sideswipe collisions accounted for approximately 22–23%.

Some records had missing injury or fatality information, especially in 2026.

The Spark MLlib model achieved 68.01% recall for injury and fatality classification.

These results show relationships in the reported data. They do not prove that a particular condition causes a collision or injury.

Challenges

I encountered several challenges during the project.

One challenge was combining the crash and party datasets without creating duplicate collision records. I addressed this by grouping party records before joining them with the crash data.

Another challenge was missing information, especially the injury and fatality outcomes. I treated unknown outcomes separately instead of assuming they meant no injuries.

I also had problems exporting Parquet files on Windows. I used Ubuntu through WSL2 to complete and verify the final Spark processing.

How to Run the Project

The project uses Python and Apache Spark. Some parts also require Java, WSL2, Docker, and Kafka.

The main Python scripts are organized in the project folders:

01_ingestion_storage/

02_distributed_processing/

03_structured_streaming/

04_machine_learning/

05_visualization_reporting/

Before running the analysis, the original collision and party CSV files need to be available in the expected project directory.

Python dependencies can be installed using:

pip install -r requirements.txt

The batch processing and machine learning scripts can then be run using the appropriate Python and Spark environment.

The Kafka experiment requires a running Kafka broker.

The main dashboard can be opened using:

05_visualization_reporting/dashboard.html

Limitations and Future Improvements

There are some limitations to this project.

The 2026 records contain missing information, and the dataset does not include every possible factor involved in a crash.

The machine learning results also show that some injury and fatality cases are missed.

Spark was tested in local mode, and the streaming experiments used historical data instead of real-time traffic information.

If I continued this project, I would try improving the machine learning models, adding more useful features, testing on a multi-node Spark cluster, and connecting Kafka directly to Spark.

Conclusion

This project helped me understand how different Big Data tools can work together to process and analyze a large dataset.

I learned more about data cleaning, joining large datasets, Spark processing, streaming, machine learning, and checking the results.

One of the biggest things I learned was that processing the data correctly and checking for missing information are just as important as building the models.

References

California Crash Reporting System (CCRS) – California collision and party datasets, 2024–2026.

Apache Spark Documentation

Apache Kafka Documentation

scikit-learn Documentation

Pandas Documentation

Matplotlib Documentation
