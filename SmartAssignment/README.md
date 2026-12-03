# SmartAssign – ML-Based Student Assignment Tracker & Deadline Risk Predictor

SmartAssign is a Machine Learning-powered student assignment tracking system designed to predict the likelihood of late assignment submissions. It combines assignment management with predictive analytics to help students understand their submission patterns and manage deadlines more effectively.

The system uses student academic, behavioral, and assignment-related information to estimate whether an assignment is likely to be submitted on time or late.

## Key Features

- **Assignment Tracking:** Manage and monitor student assignments and deadlines.
- **ML-Based Prediction:** Predict the likelihood of late assignment submission.
- **Probability Scores:** Generate prediction probabilities using a trained Logistic Regression model.
- **Risk Diagnosis:** Provide insights based on assignment conditions and student study patterns.
- **Database Integration:** Store assignment information using SQLite.
- **Interactive Dashboard:** Access project functionality through a web-based frontend.
- **Study Insights:** Use assignment-related information to understand workload and submission challenges.

## Machine Learning

The project uses a supervised machine learning approach with a binary classification target:

- `0` – On-time submission
- `1` – Late submission

### Dataset

- 3,000 records
- 15 original features
- 0 missing values
- 0 duplicate records
- Target variable: `late_submission`

### Models Explored

- Logistic Regression
- Random Forest
- Support Vector Machine (SVM)
- Gradient Boosting

Logistic Regression was selected as the final deployed model.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Programming |
| Pandas & NumPy | Data Processing |
| Scikit-learn | Machine Learning |
| Flask | Backend |
| SQLite | Database |
| Joblib | Model Serialization |
| HTML | Frontend Structure |
| CSS | Styling |
| JavaScript | Frontend Functionality |
| Jupyter Notebook | Model Development |

## Project Structure

```text
SmartAssign/
│
├── Backend/
│   ├── __init__.py
│   ├── app.py
│   ├── database.py
│   ├── predictor.py
│   └── requirements.txt
│
├── dataset/
│   ├── smartassign_data_dictionary.csv
│   └── smartassign_synthetic_dataset_3000.csv
│
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
│
├── models/
│   └── best_logistic_regression.pkl
│
├── notebooks/
│   └── SmartAssign-Copy1.ipynb
│
├── .gitignore
└── README.md
```

## Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/piyush-dataai/SmartAssign.git
cd SmartAssign
```

### 2. Create a virtual environment

```bash
py -m venv .venv
```

### 3. Activate the environment

Windows:

```powershell
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
py -m pip install -r Backend/requirements.txt
```

### 5. Run the Flask application

```bash
py -m flask --app Backend.app run --debug
```

### 6. Open the application

Visit:

```text
http://127.0.0.1:5000
```

## Project Objective

The main objective of SmartAssign is to demonstrate how machine learning can be integrated into a practical student assignment management system. By combining predictive analytics and assignment tracking, the project aims to help students make more informed decisions about their academic workload.

## Future Improvements

- Advanced personalized study recommendations.
- Improved prediction models.
- Cloud database integration.
- User authentication.
- Deployment for public access.

## Author

**Piyush**

Machine Learning | Data Science | Python

GitHub: https://github.com/piyush-dataai

---

*SmartAssign is an educational machine learning project developed to demonstrate the practical application of predictive analytics in academic assignment management.*
