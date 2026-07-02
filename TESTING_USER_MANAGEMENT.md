# User Management - Quick Testing Guide

## Quick Start

### 1. Start the Server
```powershell
python manage.py runserver
```

### 2. Access the System
- **Landing Page**: http://localhost:8000/
- **User Register**: http://localhost:8000/register/
- **Admin Login**: http://localhost:8000/admin/login/

---

## Test Workflow

### Step 1: Register a New User
1. Go to http://localhost:8000/register/
2. Fill in the form:
   ```
   Email: testuser@example.com
   Username: testuser
   Password: TestPassword123
   Confirm Password: TestPassword123
   Full Name: Test User
   ```
3. Click "Sign Up"
4. ✓ User created and logged in

### Step 2: Login as Admin
1. Go to http://localhost:8000/admin/login/
2. Use admin credentials:
   ```
   Email: admin@cybershield.ai
   Password: Admin@123456
   ```
3. ✓ Redirected to /admin/dashboard/

### Step 3: View New User in Admin Panel
1. Click "User Management" in sidebar
2. URL: http://localhost:8000/admin/users/
3. ✓ See all users including "testuser@example.com"

### Step 4: View User Details
1. Click the **eye icon** next to user
2. Modal opens showing:
   - User email, username, full name
   - Account status (Active/Inactive)
   - Email verification status
   - Join date
   - Recent predictions (if any)

### Step 5: Edit User Status
1. Click the **pencil icon** next to user
2. Modal opens with options:
   - Toggle "Active" checkbox
   - Toggle "Email Verified" checkbox
3. Click "Save Changes"
4. ✓ User status updated

### Step 6: Make a Prediction as User
1. Logout from admin (top right dropdown)
2. Login as testuser:
   - Navigate to: http://localhost:8000/login/
   - Email: testuser@example.com
   - Password: TestPassword123
3. Go to Dashboard: http://localhost:8000/dashboard/
4. Click "Quick Analyze"
5. Upload a CSV file or use drag & drop
6. Click "Analyze Traffic"
7. ✓ Prediction saved

### Step 7: View Prediction in Admin History
1. Login as admin again
2. Go to http://localhost:8000/admin/history/
3. ✓ See prediction with:
   - File name
   - User email (testuser@example.com)
   - Samples analyzed
   - Attacks detected
   - Analysis date

### Step 8: View User's Prediction Details
1. In History page, click **eye icon** on prediction
2. Modal shows:
   - User and file information
   - Detailed detection results
   - Attack statistics

### Step 9: Delete User
1. Go to http://localhost:8000/admin/users/
2. Click **eye icon** to open user details
3. Click "Delete User" button
4. Confirm deletion in popup
5. ✓ User deleted from system

---

## API Testing with Curl

### 1. Register New User
```bash
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "apiuser@example.com",
    "username": "apiuser",
    "password": "ApiPass123",
    "confirm_password": "ApiPass123",
    "full_name": "API Test User"
  }'
```

### 2. Admin Login
```bash
curl -X POST http://localhost:8000/api/admin/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@cybershield.ai",
    "password": "Admin@123456"
  }'
```
Response includes `access_token` - use this in headers below.

### 3. Get All Users
```bash
curl -X GET http://localhost:8000/api/admin/users/ \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

### 4. Get User Details & History
```bash
curl -X GET http://localhost:8000/api/admin/users/5/history/ \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

### 5. Update User Status
```bash
curl -X PATCH http://localhost:8000/api/admin/users/5/ \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "is_active": false,
    "is_verified": true
  }'
```

### 6. Delete User
```bash
curl -X DELETE http://localhost:8000/api/admin/users/5/ \
  -H "Authorization: Bearer YOUR_ADMIN_TOKEN"
```

---

## Test Data

### Pre-created Admin User
```
Email: admin@cybershield.ai
Password: Admin@123456
Role: Administrator
```

### Pre-created Test Users
```
User 1:
  Email: user1@example.com
  Password: User@123456
  Name: John Doe

User 2:
  Email: user2@example.com
  Password: User@123456
  Name: Jane Smith

User 3:
  Email: analyst@example.com
  Password: User@123456
  Name: Security Analyst
```

---

## Features to Test

### ✅ User Management
- [ ] Register new user via web form
- [ ] View all users in admin panel
- [ ] Search users by email/username
- [ ] Filter by active/inactive status
- [ ] View user details and history
- [ ] Edit user status
- [ ] Delete user account

### ✅ History Isolation
- [ ] User sees only their own predictions
- [ ] Admin sees all predictions
- [ ] Filter predictions by user
- [ ] View prediction details
- [ ] Delete predictions

### ✅ Access Control
- [ ] Admin cannot access user pages
- [ ] User cannot access admin pages
- [ ] Deactivated user cannot login
- [ ] JWT tokens validated

### ✅ Dashboard Features
- [ ] User dashboard shows their stats
- [ ] Admin dashboard shows system stats
- [ ] User can upload and analyze files
- [ ] Admin can view all analyses

---

## Troubleshooting

### Issue: Cannot access admin panel
**Solution**: 
- Verify user has `is_staff=True`
- Check token is valid: `GET /api/admin/check/`
- Token stored in localStorage

### Issue: User not appearing in admin list
**Solution**:
- Refresh page (F5)
- Clear browser cache
- Verify user is created: `GET /api/admin/users/`

### Issue: Cannot delete user
**Solution**:
- Verify you're logged in as admin
- Check user exists
- Confirm deletion popup appears
- Check browser console for errors

### Issue: History not showing
**Solution**:
- User must have made predictions
- Admin must view `/admin/history/` for all users
- User views `/history/` for their own
- Make a test prediction first

---

## Browser DevTools Testing

### Check Stored Token
```javascript
// In browser console
localStorage.getItem('access_token')
localStorage.getItem('are_admin')
```

### Verify Admin Access
```javascript
// In browser console
fetch('/api/admin/check/', {
  headers: {
    'Authorization': `Bearer ${localStorage.getItem('access_token')}`
  }
})
.then(r => r.json())
.then(d => console.log(d))
```

### Get All Users
```javascript
// In browser console
fetch('/api/admin/users/', {
  headers: {
    'Authorization': `Bearer ${localStorage.getItem('access_token')}`
  }
})
.then(r => r.json())
.then(d => console.log(d))
```

---

## Database Verification

### Check users created
```bash
python manage.py shell
>>> from core.models import User
>>> User.objects.all().values('email', 'username', 'is_staff', 'is_active')
```

### Check predictions
```bash
python manage.py shell
>>> from core.models import Prediction
>>> Prediction.objects.all().values('filename', 'user__email', 'total_samples', 'attacks_detected')
```

### Check datasets
```bash
python manage.py shell
>>> from core.models import Dataset
>>> Dataset.objects.all().values('name', 'samples_count', 'is_active')
```

### Check models
```bash
python manage.py shell
>>> from core.models import MLModel
>>> MLModel.objects.all().values('name', 'accuracy', 'status')
```

---

## Summary

The complete user management system is ready to test:

1. ✅ Users can register and signup
2. ✅ New users appear in admin panel immediately
3. ✅ Admin can view, edit, and delete users
4. ✅ User history is isolated (users see own, admin sees all)
5. ✅ Access control prevents unauthorized access
6. ✅ Complete API for all operations

**Start testing now!**
