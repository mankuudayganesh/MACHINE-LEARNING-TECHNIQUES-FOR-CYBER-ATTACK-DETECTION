"""
Django Management Command: setup_admin
======================================
Run this command to create admin user and populate sample data.
Usage: python manage.py setup_admin
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from core.models import Dataset, MLModel

User = get_user_model()


class Command(BaseCommand):
    help = 'Creates an admin user and populates sample datasets and ML models'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('CyberShield Admin Setup'))
        self.stdout.write(self.style.SUCCESS('='*50 + '\n'))

        self.create_admin_user()
        self.populate_datasets()
        self.populate_models()
        self.create_sample_users()

        self.stdout.write(self.style.SUCCESS('\n' + '='*50))
        self.stdout.write(self.style.SUCCESS('✓ Setup completed successfully!'))
        self.stdout.write(self.style.SUCCESS('='*50))
        self.stdout.write(self.style.WARNING('\nAdmin Login Information:'))
        self.stdout.write('  URL: http://localhost:8000/admin/login/')
        self.stdout.write('  Email: admin@cybershield.ai')
        self.stdout.write('  Password: Admin@123456')
        self.stdout.write('\nDashboard: http://localhost:8000/admin/dashboard/')
        self.stdout.write(self.style.ERROR('\n⚠️  Please change the admin password immediately after first login!\n'))

    def create_admin_user(self):
        """Create a default admin user."""
        self.stdout.write('\n=== Creating Admin User ===')

        if User.objects.filter(email='admin@cybershield.ai').exists():
            self.stdout.write(self.style.WARNING('Admin user already exists!'))
            return

        admin = User.objects.create_superuser(
            email='admin@cybershield.ai',
            username='admin',
            password='Admin@123456',
            full_name='System Administrator'
        )
        self.stdout.write(self.style.SUCCESS('✓ Admin user created successfully!'))
        self.stdout.write('  Email: admin@cybershield.ai')
        self.stdout.write('  Password: Admin@123456')

    def populate_datasets(self):
        """Populate sample datasets."""
        self.stdout.write('\n=== Creating Sample Datasets ===')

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
            self.stdout.write(self.style.SUCCESS(f'✓ {data["name"]} - {status}'))

    def populate_models(self):
        """Populate sample ML models."""
        self.stdout.write('\n=== Creating Sample ML Models ===')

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
            self.stdout.write(self.style.SUCCESS(f'✓ {data["name"]} - {status}'))

    def create_sample_users(self):
        """Create sample regular users for testing."""
        self.stdout.write('\n=== Creating Sample Users ===')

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
                self.stdout.write(self.style.SUCCESS(f'✓ Created user: {user_data["email"]}'))
            else:
                self.stdout.write(self.style.WARNING(f'✓ User already exists: {user_data["email"]}'))
