# Quick Reference Card - User Management

## 🚀 Quick Start (5 minutes)

### 1. Start Server
```powershell
python manage.py runserver
```

### 2. Test Accounts
```
Admin:
  Email: admin@cybershield.ai
  Pass: Admin@123456
  
Users:
  user1@example.com / User@123456
  user2@example.com / User@123456
```

### 3. Access Points
```
Landing:    http://localhost:8000/
Register:   http://localhost:8000/register/
User Login: http://localhost:8000/login/
Admin Login: http://localhost:8000/admin/login/
```

---

## 📋 User Management Tasks

### Register New User
```
1. Go to /register/
2. Fill: Email, Username, Password, Full Name
3. Submit
✓ User created & logged in
```

### Admin Manages Users
```
1. Login as admin: /admin/login/
2. Click "User Management"
3. See all users in list
4. Actions:
   • Eye icon → View details
   • Pencil icon → Edit status
   • Delete button → Remove user
```

### View User History
```
User:   /history/ → Own predictions only
Admin:  /admin/history/ → All predictions from all users
```

---

## 🔑 Key Endpoints

| Method | Path | Purpose | Auth |
|--------|------|---------|------|
| POST | `/api/auth/register/` | Register | No |
| POST | `/api/auth/login/` | User login | No |
| POST | `/api/admin/login/` | Admin login | No |
| GET | `/api/admin/check/` | Verify admin | Yes |
| GET | `/api/admin/users/` | List all users | Admin |
| PATCH | `/api/admin/users/{id}/` | Update user | Admin |
| DELETE | `/api/admin/users/{id}/` | Delete user | Admin |
| GET | `/api/admin/users/{id}/history/` | User's predictions | Admin |
| GET | `/api/predictions/history/` | My predictions | User |

---

## 🗄️ Database Models

**User**
- email, username, full_name
- is_active, is_verified, is_staff
- created_at, updated_at

**Prediction** (belongs to User)
- filename, total_samples
- attacks_detected, normal_count
- created_at

**Dataset**
- name, description, file_path
- samples_count, features_count, is_active

**MLModel**
- name, model_type, description
- accuracy, precision, recall, f1_score
- status (training/active/inactive)

---

## 🔐 Security Features

✅ JWT Token Authentication
✅ Password Hashing (bcrypt)
✅ Admin Access Control (is_staff flag)
✅ User Data Isolation
✅ Token Refresh Mechanism
✅ Account Deactivation

---

## 📊 Data Flow Summary

```
Signup → User Created → Admin Can See → Admin Can Delete
  ↓                                           ↓
  └─ User Makes Prediction → Stored with user_id
                                ↓
                    User History = Own only
                    Admin History = All
```

---

## ✅ Features Implemented

### User Management
- [x] Register/Signup
- [x] Login/Logout
- [x] Profile management
- [x] Password change
- [x] Account deactivation

### Admin Features
- [x] Separate admin login
- [x] View all users
- [x] Search users
- [x] Filter by status
- [x] Edit user status
- [x] Delete users
- [x] View user history
- [x] View all predictions
- [x] Manage datasets
- [x] Manage ML models

### History & Analytics
- [x] User-specific history
- [x] Admin system-wide view
- [x] Prediction details
- [x] Statistics
- [x] Filtering & sorting
- [x] Date-based queries

---

## 🧪 Quick Test

### Test 1: User Registration
```bash
curl -X POST http://localhost:8000/api/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "Test@12345",
    "confirm_password": "Test@12345",
    "full_name": "Test User"
  }'
```
Expected: User created, tokens returned

### Test 2: Admin List Users
```bash
curl -X GET http://localhost:8000/api/admin/users/ \
  -H "Authorization: Bearer ADMIN_TOKEN"
```
Expected: All users in JSON array

### Test 3: Delete User
```bash
curl -X DELETE http://localhost:8000/api/admin/users/5/ \
  -H "Authorization: Bearer ADMIN_TOKEN"
```
Expected: Success message

---

## 📁 Key Files

| Component | File |
|-----------|------|
| Models | `core/models.py` |
| Views/APIs | `core/views.py` |
| URLs | `core/urls.py` |
| Serializers | `core/serializers.py` |
| User Register | `templates/register.html` |
| User Login | `templates/login.html` |
| Admin Login | `templates/admin/login.html` |
| Admin Dashboard | `templates/admin/dashboard.html` |
| User Management | `templates/admin/users.html` |
| All History | `templates/admin/history.html` |
| Admin CSS | `static/css/admin.css` |

---

## 🎯 Common Tasks

### Create Admin Account
```bash
python manage.py createsuperuser
# OR
python manage.py setup_admin
```

### View Users in Database
```bash
python manage.py shell
>>> from core.models import User
>>> User.objects.all()
```

### View Predictions
```bash
python manage.py shell
>>> from core.models import Prediction
>>> Prediction.objects.filter(user_id=5)
```

### Reset Database
```bash
python manage.py migrate zero  # If needed
python manage.py migrate
python manage.py setup_admin
```

---

## 🚨 Troubleshooting

| Issue | Solution |
|-------|----------|
| Cannot login as admin | Verify admin exists: `python manage.py setup_admin` |
| User not in admin list | Refresh page, check database |
| History empty | User must have made predictions first |
| Cannot delete user | Verify admin token, check user exists |
| API returns 403 | Check admin has is_staff=True |
| Token expired | Use refresh endpoint to get new token |

---

## 📚 Documentation Files

- `ADMIN_SETUP.md` - Setup instructions
- `USER_MANAGEMENT_GUIDE.md` - Complete user management guide
- `TESTING_USER_MANAGEMENT.md` - Testing workflows
- `IMPLEMENTATION_SUMMARY.md` - What's implemented
- `ARCHITECTURE_DIAGRAM.md` - System architecture
- This file - Quick reference

---

## 🎓 Learning Path

1. **Understand Flow**: Read ARCHITECTURE_DIAGRAM.md
2. **Setup System**: Follow ADMIN_SETUP.md
3. **Test Features**: Use TESTING_USER_MANAGEMENT.md
4. **Deep Dive**: Study IMPLEMENTATION_SUMMARY.md
5. **Reference**: Use this quick card

---

## 🔗 URLs Cheat Sheet

### Public
- `/` - Landing page
- `/login/` - User login
- `/register/` - User signup

### User (Authenticated)
- `/dashboard/` - Main dashboard
- `/analyze/` - Upload & analyze
- `/history/` - Own predictions
- `/settings/` - User settings

### Admin (Admin Only)
- `/admin/login/` - Admin login
- `/admin/dashboard/` - Admin dashboard
- `/admin/users/` - User management
- `/admin/history/` - All predictions

---

## ✨ Next: What to Build

1. **Email Notifications** - Alert on signup
2. **User Roles** - Multiple role types
3. **Audit Logging** - Track admin actions
4. **Advanced Analytics** - System reports
5. **Export Features** - CSV/PDF export
6. **Two-Factor Auth** - Extra security

---

## 💡 Tips & Tricks

### Test User Isolation
1. Login as user1
2. Note prediction ID
3. Logout, login as user2
4. Try accessing user1's data
5. Should see error/denial

### Reset Everything
```bash
python manage.py migrate zero
python manage.py migrate  
python manage.py setup_admin
```

### Check Token
```javascript
// Browser console
localStorage.getItem('access_token')
```

### View Server Logs
```bash
# Terminal where server runs - see all requests
```

---

## 📞 Support

For detailed info:
- Models: See `core/models.py`
- APIs: See `core/views.py`
- Routes: See `core/urls.py`
- Frontend: See `templates/`

**Everything is documented! Ready to use.** ✅
