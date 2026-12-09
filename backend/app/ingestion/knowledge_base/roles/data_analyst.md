# Data Analyst Interview Preparation — Role: Data Analyst
# Source: PrepPilot AI curated knowledge base

## Core Data Analysis Skills

Data Analysis: Process of inspecting, cleaning, transforming, and modeling data to discover useful information.

### SQL for Data Analysis
Key SQL techniques for analysts:
- Aggregate functions: COUNT(), SUM(), AVG(), MAX(), MIN() with GROUP BY.
- Window functions: ROW_NUMBER(), RANK(), SUM() OVER (PARTITION BY), LAG(), LEAD() for trend analysis.
- CTEs (WITH clause): Break complex queries into readable steps.
- Subqueries: Nested queries for filtering or derived tables.
- JOINs: Combine data from multiple tables. Know when to use INNER vs LEFT vs FULL OUTER.
- Date functions: DATEDIFF(), DATE_TRUNC(), EXTRACT(), date formatting.

Sample question: "Find the top 3 products by revenue for each month over the past year."
Approach: Use window functions — ROW_NUMBER() OVER (PARTITION BY month ORDER BY revenue DESC).

### Python for Data Analysis
Key libraries:
- Pandas: Load data (read_csv, read_sql), clean (dropna, fillna, replace), transform (groupby, merge, pivot_table), analyze.
- NumPy: Numerical operations. Vectorized computations on arrays.
- Matplotlib/Seaborn: Static visualizations.
- Plotly: Interactive visualizations.
- Scikit-learn: Predictive modeling (regression, classification, clustering).

Data cleaning best practices:
- Identify and handle missing values (impute, drop, flag).
- Remove or investigate duplicates.
- Standardize formats (dates, strings, categories).
- Handle outliers (IQR method, Z-score, domain knowledge).
- Validate data types.

## Statistics for Data Analysts

Descriptive statistics: Mean (sensitive to outliers), Median (robust to outliers), Mode, Standard Deviation, Variance, Range, Percentiles.

Distributions:
- Normal distribution: Bell curve. Characterized by mean and standard deviation. 68-95-99.7 rule.
- Skewed distributions: Right-skewed (long tail right, mean > median), Left-skewed (mean < median).

Hypothesis testing:
- Null hypothesis (H0): No effect or relationship. Alternative hypothesis (H1): There is an effect.
- p-value: Probability of observing results at least as extreme as observed, given H0 is true.
- Significance level (alpha): Threshold (typically 0.05). If p < alpha, reject H0.
- t-test: Compare means of two groups.
- ANOVA: Compare means of three or more groups.
- Chi-squared test: Test independence of categorical variables.
- A/B testing: Controlled experiment. Split users randomly; measure if change produces significant improvement.

Correlation vs Causation: Correlation shows two variables move together; it does NOT prove one causes the other.
Pearson correlation coefficient (r): Measures linear relationship strength. -1 to +1.

## Data Visualization Best Practices

Choose the right chart for your data:
- Bar chart: Comparing categories.
- Line chart: Trends over time.
- Scatter plot: Relationship between two continuous variables.
- Histogram: Distribution of a single continuous variable.
- Box plot: Distribution, quartiles, outliers.
- Heatmap: Correlation matrix or pivot tables.
- Pie chart: Use sparingly; difficult to read proportions accurately.

Design principles: Maximize data-ink ratio, avoid chartjunk, use consistent colors, label axes clearly, include source.

## Business Intelligence Tools

Excel/Google Sheets: Pivot tables, VLOOKUP/INDEX-MATCH, conditional formatting, charts.
Power BI: Microsoft BI tool. DAX (Data Analysis Expressions) for calculated columns/measures. DirectQuery vs Import mode.
Tableau: Drag-and-drop visualization. VizQL language. Connects to many data sources.
Looker: LookML (data modeling language). Semantic layer over SQL databases.
Apache Superset: Open-source BI tool.

## Data Analyst Interview Questions

Common technical questions:
1. "What is the difference between RANK() and DENSE_RANK()?"
   RANK(): Leaves gaps after ties (1, 1, 3, 4). DENSE_RANK(): No gaps (1, 1, 2, 3).

2. "How would you identify and handle outliers in a dataset?"
   Statistical: Z-score (|z| > 3), IQR method (below Q1 - 1.5*IQR or above Q3 + 1.5*IQR). Business context: validate with domain experts before removing.

3. "Explain the difference between mean and median. When would you use each?"
   Mean: Average; sensitive to outliers. Use for symmetric distributions. Median: Middle value; robust. Use for skewed data (income, house prices).

4. "What is data normalization?"
   Scaling numerical features to a standard range. Min-Max: [0,1]. Z-score (standardization): mean 0, std 1. Needed for distance-based algorithms.
