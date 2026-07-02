# CyberShield AI: Machine Learning Techniques for Cyber Attack Detection

CyberShield AI is an intelligent, full-stack network intrusion detection system (NIDS) designed to identify, categorize, and log cyber security threats. Utilizing advanced Machine Learning algorithms, it analyzes network flow data from the UNSW-NB15 dataset to classify traffic as benign or malicious (categorized into DoS, Exploits, Generic, and Reconnaissance). It also includes a static pattern threat scanner for non-CSV files (binaries, code, and logs).

---

## 🚀 Key Features

*   **Multi-Class ML Classification**: Trained on the UNSW-NB15 dataset, detecting 5 classes: `Normal`, `DoS`, `Exploits`, `Generic`, and `Reconnaissance` using a hybrid Random Forest & HistGradientBoosting model.
*   **Static Threat Analysis**: Built-in regex engine to scan text, code, and binary files for signatures of SQL Injection, XSS, Remote Code Execution (RCE), reverse shells, and backdoor tools.
*   **User Dashboard**: Clean interface for users to upload logs, view real-time analyses, and download detailed security reports.
*   **Admin Management Suite**:
    *   **Dashboard**: System statistics (total users, active models, detection rates).
    *   **User Management**: Enable/disable users, search, and review user-specific scan histories.
    *   **Model Configuration**: Toggle and review available machine learning models and metrics.
*   **Security & JWT Auth**: Secure authentication utilizing JWT tokens (`rest_framework_simplejwt`), password hashing (`bcrypt`), and role-based permissions (`is_staff` check).

---

## 🛠️ Tech Stack

### Backend & API Framework
*   **Django (4.2.9)**: Core web and database framework.
*   **Django REST Framework (3.14.0)**: REST API structure.
*   **SimpleJWT (5.3.1)**: JSON Web Token authentication.
*   **MySQL & MySQLdb**: Secure, persistent storage for datasets, users, and logs.

### Machine Learning & Data Science
*   **Scikit-Learn (1.4.0)**: Random Forest, HistGradientBoosting, ColumnTransformers, and pipeline architectures.
*   **Pandas (2.1.4) & NumPy (1.26.3)**: Data loading, manipulation, and cleaning.
*   **Joblib**: Model persistence and caching.

### Security & Scanning
*   **Bcrypt & Cryptography**: User security and password hashing.
*   **Regex-based Scanning**: Hardened static signature pattern analysis for scripts/binaries.

### Frontend
*   **HTML5 & CSS3 (Vanilla)**: Modern visual design system with dark mode aesthetics.
*   **Vanilla JavaScript**: Async API interaction and dynamic DOM updates.

---

## 📂 Project Directory Structure

```text
ml-cyberdetection-main/
│
├── data/
│   └── unsw-nb15/                    # UNSW-NB15 dataset directory (CSVs & features list)
│
├── results/
│   ├── models/
│   │   └── hybrid_model_multiclass.pkl  # Trained ML model joblib artifact
│   └── results_multiclass.json        # Evaluation metrics for model
│
├── src/                              # ML pipeline source code
│   ├── data/
│   │   ├── loader.py                 # Data loading utilities
│   │   └── preprocessor.py           # Preprocessing & encoding pipelines
│   ├── detection/
│   │   └── detector.py               # Threat detection logic
│   ├── evaluation/
│   │   └── metrics.py                # Model evaluation scripts
│   ├── features/
│   │   ├── extractor.py              # Feature extraction utility
│   │   └── selector.py               # Feature selection utility
│   ├── models/
│   │   ├── bayesian_network.py       # Bayesian Network classifier
│   │   ├── hybrid_model.py           # Hybrid RF + HistGB classifier
│   │   └── naive_bayes.py            # Naive Bayes classifier
│   └── visualization/
│       └── plots.py                  # ROC curves, confusion matrix plotting
│
├── backend/                          # Django Backend Application
│   ├── core/                         # Core Django application containing views, models, APIs
│   │   ├── migrations/               # Database migration files
│   │   ├── management/commands/      # Custom django-admin commands (e.g. setup_admin)
│   │   ├── admin.py                  # Django Admin site configurations
│   │   ├── models.py                 # Django database models (User, Prediction, Dataset, MLModel)
│   │   ├── serializers.py            # REST Framework serializers (JWT Auth, user & prediction data)
│   │   ├── views.py                  # API endpoints and HTML template renderers
│   │   ├── file_analyzer.py          # Static regex scanner for non-CSV logs/binaries
│   │   ├── ml_service_multiclass.py  # Model loader and inference engine
│   │   └── urls.py                   # App-specific URL routes
│   │
│   ├── cybershield/                  # Project configuration directory
│   │   ├── settings.py               # Settings (MySQL config, JWT token details, ML paths)
│   │   └── urls.py                   # Base routing URLs
│   │
│   ├── templates/                    # HTML template views (base.html, dashboard.html, etc.)
│   ├── static/                       # Static assets (CSS styles, JS interaction scripts)
│   └── requirements.txt              # Backend framework & library dependencies
│
├── admin_setup.py                    # Seeding script to create admin, users, datasets, models
├── train_model_multiclass.py         # Multi-class model training script
└── README.md                         # Project documentation
```

---

## ⚙️ Running Commands & Installation

Follow these steps to set up and run the system locally:

### 1. Prerequisite Setup
*   Ensure **Python 3.10+** and **MySQL** are installed and running on your local machine.

### 2. Set Up Virtual Environment & Dependencies
Clone the repository, navigate to the `backend` folder, set up a virtual environment, and install dependencies:
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 3. Database Configurations (`.env`)
Create a `.env` file in the `backend/` directory or rely on the default settings. The default configuration uses the following:
```env
DB_NAME=cybershield_db
DB_USER=root
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=3306
SECRET_KEY=django-insecure-dev-key
DEBUG=True
```
*Note: Django will attempt to auto-create the database `cybershield_db` if it does not exist.*

### 4. Apply Database Migrations
Create the tables in your database:
```bash
python backend/manage.py migrate
```

### 5. Seed Data & Set Up Administrator
Run the custom setup script to register default datasets, models, sample users, and create the admin user:
```bash
python admin_setup.py
```
This sets up:
*   **Admin Login**: `admin@cybershield.ai` / `Admin@123456`
*   **Sample Users**: `user1@gmail.com`, `user2@gmail.com` / Password: `User@123456`

### 6. Train the Machine Learning Model (Optional)
If you wish to retrain the multi-class model using the UNSW-NB15 CSV files:
```bash
python train_model_multiclass.py
```
This saves the trained classifier as `hybrid_model_multiclass.pkl` in `results/models/`.

### 7. Run the Web Server
Launch the development server:
```bash
python backend/manage.py runserver
```
The application will be accessible at:
*   **Landing Page**: `http://localhost:8000/`
*   **User Dashboard**: `http://localhost:8000/dashboard/`
*   **Admin Dashboard**: `http://localhost:8000/admin/login/`
