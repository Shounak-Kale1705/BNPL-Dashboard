# Presenting BNPL Insight Lab in an interview

## 60–90 second project explanation

"I built BNPL Insight Lab, an end-to-end analytics project using around 50,000 Buy Now, Pay Later transaction records. The business goal was to understand repayment behaviour across providers, customer segments and purchase categories.

I started with data quality checks. I found duplicate records, missing age and income values, inconsistent text formatting and some implausible purchase amounts. I documented the cleaning rules instead of blindly removing every statistical outlier, because high-value travel and electronics purchases can be genuine.

Then I performed exploratory analysis and hypothesis testing. I compared repayment outcomes across providers, analysed category-level transaction volume and spend, and studied the relationship between credit-score bands and repayment status. I used chi-square tests and Cramer's V so I could discuss both statistical significance and association strength.

I also trained a baseline multiclass Logistic Regression model to predict paid-on-time, late and defaulted outcomes. I evaluated it using macro F1 and per-class precision and recall, because the target classes are imbalanced. The baseline is not production-ready, which is an important limitation.

Finally, I created a Streamlit dashboard with interactive filters, KPIs, a 3D customer risk landscape and a 3D relationship network connecting providers, purchase categories and repayment outcomes."

## Explain the 3D visuals simply

### 1. Customer Risk Landscape
- One dot represents one transaction.
- X axis = customer age.
- Y axis = annual income.
- Z axis = credit score.
- Colour = repayment outcome.
- Marker size = purchase amount.
- The chart is sampled to keep browser interaction responsive.

### 2. Relationship Network
- Nodes represent BNPL providers, purchase categories and repayment outcomes.
- Edges connect provider to category and category to outcome.
- A stronger/heavier connection means more transactions in that pairing.
- It visualises co-occurrence and transaction volume, not cause and effect.

## Questions an interviewer may ask

**Why did you use the median to fill missing age and income?**  
The median is less affected by extreme values than the mean. I used it as a simple baseline imputation strategy and would compare alternatives in a production analysis.

**Why not remove all IQR outliers?**  
Purchase amount is right-skewed. A high purchase can be valid, particularly for travel or electronics. I investigated extreme values and removed implausible repeated 55,000 entries rather than deleting every high-value transaction.

**Why use a chi-square test for provider and repayment status?**  
Both variables are categorical. The chi-square test checks whether their distributions are independent. Cramer's V helps describe the strength of association.

**Why use macro F1 instead of accuracy alone?**  
The classes are imbalanced. Accuracy can look acceptable while the model performs poorly on the smaller default and late-payment classes. Macro F1 gives each class equal weight.

**Is this model ready for lending decisions?**  
No. It is a learning baseline. It needs stronger validation, calibration, fairness analysis, monitoring, leakage checks, and evaluation on time-based holdout data before any real-world use.

**What would you improve next?**  
Use a time-based train/test split if transaction dates become available, compare tree-based models, tune class thresholds, inspect false positives and false negatives, add model explainability, and track performance drift.

## Be honest about the model result
On this dataset the baseline achieved approximately 0.553 accuracy and 0.392 macro F1. Default recall was about 0.58 but default precision was about 0.16. Explain this trade-off clearly. Do not claim "high accuracy" or present this model as a credit approval engine.
