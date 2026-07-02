"""
Admin Setup Script
==================
Run this script to create an admin user and populate sample datasets and models.
Usage: python admin_setup.py
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cybershield.settings')
django.setup()

from django.contrib.auth import get_user_model
from core.models import Dataset, MLModel

User = get_user_model()


def create_admin_user():
    """Create a default admin user."""
    print("\n=== Creating Admin User ===")
    
    # Check if admin already exists
    if User.objects.filter(email='admin@cybershield.ai').exists():
        print("Admin user already exists!")
        return
    
    admin = User.objects.create_superuser(
        email='admin@cybershield.ai',
        username='admin',
        password='Admin@123456',
        full_name='System Administrator'
    )
    print(f"✓ Admin user created successfully!")
    print(f"  Email: admin@cybershield.ai")
    print(f"  Password: Admin@123456")
    print("  ⚠️  Please change the password after first login!")


def populate_datasets():
    """Populate sample datasets."""
    print("\n=== Creating Sample Datasets ===")
    
    datasets_data = [
        {
            'name': 'UNSW-NB15',
            'description': 'UNSW-NB15 is an intrusion detection dataset from the University of New South Wales.',
            'file_path': 'data/unsw-nb15/UNSW-NB15_1.csv',
            'samples_count': 82332,
            'features_count': 42
        },
        {
            'name': 'NSL-KDD',
            'description': 'The Network Security Laboratory (NSL) Knowledge Discovery in Databases dataset.',
            'file_path': 'data/nsl-kdd/',
            'samples_count': 125973,
            'features_count': 41
        },
        {
            'name': 'KDD99',
            'description': 'Classic network intrusion detection dataset.',
            'file_path': 'data/kdd99/',
            'samples_count': 494021,
            'features_count': 41
        },
        {
            'name': 'CICIDS2018',
            'description': 'Canadian Institute for Cybersecurity Intrusion Detection Dataset 2018.',
            'file_path': 'data/cicids2018/',
            'samples_count': 2671137,
            'features_count': 80
        },
    ]
    
    for data in datasets_data:
        dataset, created = Dataset.objects.get_or_create(
            name=data['name'],
            defaults=data
        )
        status = "Created" if created else "Already exists"
        print(f"✓ {data['name']} - {status}")


def populate_models():
    """Populate sample ML models."""
    print("\n=== Creating Sample ML Models ===")
    
    models_data = [
        {
            'name': 'Naive Bayes Classifier',
            'model_type': 'naive_bayes',
            'description': 'Traditional Naive Bayes classifier for attack detection.',
            'accuracy': 0.95,
            'precision': 0.93,
            'recall': 0.94,
            'f1_score': 0.935,
            'status': 'active',
            'is_default': False
        },
        {
            'name': 'Random Forest Ensemble',
            'model_type': 'random_forest',
            'description': 'Random Forest ensemble method with 100 trees.',
            'accuracy': 0.972,
            'precision': 0.965,
            'recall': 0.969,
            'f1_score': 0.967,
            'status': 'active',
            'is_default': True
        },
        {
            'name': 'Support Vector Machine',
            'model_type': 'svm',
            'description': 'SVM with RBF kernel for binary classification.',
            'accuracy': 0.948,
            'precision': 0.942,
            'recall': 0.951,
            'f1_score': 0.946,
            'status': 'active',
            'is_default': False
        },
        {
            'name': 'Neural Network',
            'model_type': 'neural_network',
            'description': 'Deep neural network with 3 hidden layers.',
            'accuracy': 0.985,
            'precision': 0.982,
            'recall': 0.987,
            'f1_score': 0.9845,
            'status': 'active',
            'is_default': False
        },
        {
            'name': 'Hybrid Model',
            'model_type': 'hybrid',
            'description': 'Ensemble combining multiple classifiers.',
            'accuracy': 0.992,
            'precision': 0.990,
            'recall': 0.991,
            'f1_score': 0.9905,
            'status': 'active',
            'is_default': False
        },
        {
            'name': 'Bayesian Network',
            'model_type': 'bayesian_network',
            'description': 'Probabilistic graphical model.',
            'accuracy': 0.968,
            'precision': 0.964,
            'recall': 0.971,
            'f1_score': 0.9675,
            'status': 'training',
            'is_default': False
        },
    ]
    
    for data in models_data:
        model, created = MLModel.objects.get_or_create(
            name=data['name'],
            defaults=data
        )
        status = "Created" if created else "Already exists"
        print(f"✓ {data['name']} - {status}")


def create_sample_users():
    """Create sample regular users for testing."""
    print("\n=== Creating Sample Users ===")
    
    sample_users = [
        {
            'email': 'user1@example.com',
            'username': 'user1',
            'password': 'User@123456',
            'full_name': 'John Doe'
        },
        {
            'email': 'user2@example.com',
            'username': 'user2',
            'password': 'User@123456',
            'full_name': 'Jane Smith'
        },
        {
            'email': 'analyst@example.com',
            'username': 'security_analyst',
            'password': 'User@123456',
            'full_name': 'Security Analyst'
        },
    ]
    
    for user_data in sample_users:
        if not User.objects.filter(email=user_data['email']).exists():
            User.objects.create_user(
                email=user_data['email'],
                username=user_data['username'],
                password=user_data['password'],
                full_name=user_data['full_name'],
                is_verified=True
            )
            print(f"✓ Created user: {user_data['email']}")
        else:
            print(f"✓ User already exists: {user_data['email']}")


def main():
    """Main setup function."""
    print("\n" + "="*50)
    print("CyberShield Admin Setup Script")
    print("="*50)
    
    try:
        create_admin_user()
        populate_datasets()
        populate_models()
        create_sample_users()
        
        print("\n" + "="*50)
        print("✓ Setup completed successfully!")
        print("="*50)
        print("\nAdmin Login Information:")
        print("  URL: http://localhost:8000/admin/login/")
        print("  Email: admin@cybershield.ai")
        print("  Password: Admin@123456")
        print("\nDashboard: http://localhost:8000/admin/dashboard/")
        print("\n⚠️  Please change the admin password immediately after first login!")
        
    except Exception as e:
        print(f"\n❌ Error during setup: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()
