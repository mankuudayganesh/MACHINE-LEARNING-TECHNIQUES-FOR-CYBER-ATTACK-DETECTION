# CyberShield Admin System - Quick Start Guide

## Setup Instructions

### 1. Apply Database Migrations
Run the following command to apply the new migrations for Dataset and MLModel:
```bash
python manage.py migrate
```

### 2. Create Admin User & Sample Data
Run the admin setup script to create an admin account and populate sample datasets/models:
```bash
python admin_setup.py
```

This will create:
- **Admin Account**: admin@cybershield.ai / Admin@123456
- **Sample Datasets**: UNSW-NB15, NSL-KDD, KDD99, CICIDS2018
- **ML Models**: 6 different classifiers with metrics
- **Test Users**: 3 sample user accounts for testing

### 3. Access Admin Dashboard
Navigate to: `http://localhost:8000/admin/login/`

Login with:
- **Email**: admin@cybershield.ai
- **Password**: Admin@123456

## Admin Features

### Dashboard (`/admin/dashboard/`)
- **System Statistics**: Total users, attacks detected, datasets, models
- **System Overview**: Total analyses, samples analyzed, normal traffic, detection rate
- **Active Models**: View all ML models with their accuracy metrics
- **Dataset Management**: View and add datasets
- **Add Dataset Modal**: Input form to register new datasets

### User Management (`/admin/users/`)
- **View All Users**: Complete user list with email, username, status
- **Search & Filter**: Search by email/username, filter by active/inactive
- **User Details**: View user profile and their prediction history
- **Edit User Status**: Activate/deactivate accounts, verify email
- **Delete Users**: Remove user accounts (with confirmation)

### History (`/admin/history/`)
- **All Predictions**: View analysis records from all users
- **Advanced Filtering**: Filter by filename, user email
- **Sorting Options**: Sort by date, attacks, samples analyzed
- **Record Details**: View detailed analysis results
- **Delete Records**: Remove specific analysis records

## API Endpoints

### Admin Authentication
- `POST /api/admin/login/` - Admin login
- `GET /api/admin/check/` - Verify admin access

### Admin Dashboard
- `GET /api/admin/stats/` - Get system statistics
- `GET /api/admin/datasets/` - List all datasets
- `POST /api/admin/datasets/` - Add new dataset
- `GET /api/admin/models/` - List all ML models

### User Management
- `GET /api/admin/users/` - List all users
- `PATCH /api/admin/users/<id>/` - Update user status
- `DELETE /api/admin/users/<id>/` - Delete user
- `GET /api/admin/users/<id>/history/` - Get user's prediction history

## User History Display

### Regular User Dashboard
The user's history page (`/history/`) displays only their own predictions:
- Filtered by: `Prediction.objects.filter(user=request.user)`
- Shows only analyses performed by logged-in user
- Includes file upload history and detection results

### Admin History View
The admin history page (`/admin/history/`) displays predictions from all users:
- Aggregates all predictions from entire system
- Shows user email with each prediction
- Allows filtering and analysis of system-wide patterns

## Database Models

### New Models Added:
1. **Dataset** - Tracks available training/test datasets
   - Fields: name, description, file_path, samples_count, features_count, is_active

2. **MLModel** - Tracks ML models and their metrics
   - Fields: name, model_type, description, accuracy, precision, recall, f1_score, status, is_default

## Authentication Flow

1. Users login at `/login/` → redirects to `/dashboard/`
2. Admins login at `/admin/login/` → redirects to `/admin/dashboard/`
3. Both use JWT tokens for API authentication
4. Admin endpoints check `is_staff` flag for authorization

## Security Notes

⚠️ **Important**: 
- Change the default admin password immediately after first login!
- Tokens are stored in localStorage - suitable for demo/development
- For production, implement secure token storage and HTTPS
- Implement CSRF protection for state-changing operations
- Add rate limiting for login attempts
- Implement audit logging for admin actions

## File Structure

```
templates/admin/
├── login.html          # Admin login page
├── dashboard.html      # Admin dashboard
├── users.html          # User management
└── history.html        # All system history

core/
├── models.py          # Added: Dataset, MLModel
├── views.py           # Added: Admin views & APIs
├── urls.py            # Added: Admin routes
├── serializers.py     # Added: DatasetSerializer, MLModelSerializer
├── admin.py           # Updated: Added new model registrations

static/css/
└── admin.css          # Admin-specific styles
```

## Testing Account Details

Use these accounts to test different user roles:

### Admin Account
- Email: `admin@cybershield.ai`
- Password: `Admin@123456`
- Role: System Administrator

### Sample Users
- Email: `user1@example.com` | Password: `User@123456`
- Email: `user2@example.com` | Password: `User@123456`
- Email: `analyst@example.com` | Password: `User@123456`

## Troubleshooting

**Issue**: Admin login page won't load
- Solution: Ensure migrations are applied: `python manage.py migrate`

**Issue**: API returns 403 Forbidden
- Solution: Check that user has `is_staff=True` flag

**Issue**: History not showing user data
- Solution: Verify user has made predictions before checking history

**Issue**: CSS not loading for admin pages
- Solution: Run `python manage.py collectstatic` in production

## Next Steps

1. Customize the admin CSS colors in `static/css/admin.css`
2. Add more ML models through Django admin: `http://localhost:8000/admin/`
3. Upload actual datasets to populate the dataset management
4. Implement email notifications for admin alerts
5. Add logging and audit trails for admin actions
