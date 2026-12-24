# Nicotine Withdrawal & Craving Dynamics Monitor

A full-stack recovery tracking and machine-learning web application built with **Flask**, **scikit-learn**, **Chart.js**, and custom **Data Structures & Algorithms**. Powered by the *30-Day Nicotine Craving & Anxiety Dynamics Dataset*, the system provides plain-language relapse risk outlooks, next-day craving forecasts, behavioral pattern matching, and longitudinal progress analytics.

## Key Features
- **Interactive Craving & Relapse Check:** Evaluates daily craving intensity, anxiety, sleep quality, and coping strategies using a trained Random Forest Classifier, Random Forest Regressor (next-day forecast), and K-Means behavioral clustering.
- **Direct Recovery Calendar & Quick-Log Modal:** Click any calendar date to log, edit, or delete daily records with instant streak and relapse metrics.
- **Longitudinal Progress Analytics:** Visualizes personal craving and anxiety trajectories against 30-day population benchmarks alongside sleep quality distributions.
- **Custom DSA Engine:** Implements a FIFO Processing Queue, Singly Linked List with Linear Search, LIFO Undo Stack, Decision Trees for physiological recovery phases, and Merge Sort ($O(n \log n)$) for top trigger/coping rankings.

## Tech Stack
- **Backend:** Python, Flask, scikit-learn, pandas, NumPy, Joblib
- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Chart.js
- **Data Structures & Algorithms:** Custom Queue, Singly Linked List, Stack, Decision Tree, and Merge Sort

## Project Structure
```text
nicotine-recovery-ml/
├── css/
│   └── style.css
├── html/
│   ├── dashboard.html
│   ├── daily_log.html
│   ├── insights.html
│   └── progress.html
├── js/
│   ├── frontend_connector.js
│   ├── dashboard.js
│   ├── daily_log.js
│   ├── insights.js
│   └── progress.js
├── server/
│   ├── data/
│   │   └── Nicotine_Craving_Anxiety_Dynamics_30Days.csv
│   ├── app.py
│   ├── structures.py
│   ├── train_model.py
│   └── craving_model.joblib
├── .gitignore
├── README.md
└── requirements.txt
