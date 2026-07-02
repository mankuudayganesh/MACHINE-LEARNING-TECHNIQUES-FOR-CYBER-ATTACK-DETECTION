# User Management System - Complete Guide

## Overview

The CyberShield system has a complete user management flow:
1. **User Registration** → Users sign up via `/register/`
2. **User Appears in Admin Panel** → Immediately visible in admin user management
3. **Admin Controls** → Can view, edit, and delete users
4. **History Filtering** → Each user sees only their own history, admins see all

---

## User Registration & Signup Flow

### 1. User Registration Page
**URL**: `http://localhost:8000/register/`

Users can register with:
- Email
- Username
- Password (min 8 characters)
- Full Name

### 2. Registration API
**Endpoint**: `POST /api/auth/register/`

```json
{
    "email": "newuser@example.com",
    "username": "newuser",
    "password": "SecurePass123",
    "confirm_password": "SecurePass123",
    "full_name": "John Doe"
}
```

**Response**:
```json
{
    "user": {
        "id": 5,
        "email": "newuser@example.com",
        "username": "newuser",
        "full_name": "John Doe",
        "is_active": true,
        "is_verified": false,
        "created_at": "2026-02-18T10:30:00Z"
    },
    "access_token": "eyJhbGc...",
    "refresh_token": "eyJhbGc...",
    "token_type": "bearer"
}
```

---

## Admin User Management

### Admin User List Page
**URL**: `http://localhost:8000/admin/users/`

**Features**:
- ✅ View all registered users
- ✅ Search by email or username
- ✅ Filter by active/inactive status
- ✅ View user details and prediction history
- ✅ Edit user status (activate/deactivate/verify)
- ✅ Delete user accounts

### Admin User Management APIs

#### 1. Get All Users
```
GET /api/admin/users/
Header: Authorization: Bearer {admin_token}
```

**Response**:
```json
[
    {
        "id": 1,
        "email": "admin@cybershield.ai",
        "username": "admin",
        "full_name": "System Administrator",
        "is_active": true,
        "is_verified": true,
        "created_at": "2026-02-18T10:00:00Z"
    },
    {
        "id": 5,
        "email": "newuser@example.com",
        "username": "newuser",
        "full_name": "John Doe",
        "is_active": true,
        "is_verified": false,
        "created_at": "2026-02-18T10:30:00Z"
    }
]
```

#### 2. View User Details & History
```
GET /api/admin/users/{user_id}/history/
Header: Authorization: Bearer {admin_token}
```

**Response**:
```json
{
    "user": {
        "id": 5,
        "email": "newuser@example.com",
        "username": "newuser",
        "full_name": "John Doe",
        "is_active": true,
        "is_verified": false,
        "created_at": "2026-02-18T10:30:00Z"
    },
    "predictions": [
        {
            "id": 42,
            "filename": "network_traffic.csv",
            "total_samples": 1000,
            "attacks_detected": 45,
            "normal_count": 955,
            "created_at": "2026-02-18T11:00:00Z"
        }
    ],
    "total_predictions": 1
}
```

#### 3. Update User Status (Activate/Deactivate/Verify)
```
PATCH /api/admin/users/{user_id}/
Header: Authorization: Bearer {admin_token}
Content-Type: application/json

{
    "is_active": false,
    "is_verified": true
}
```

**Response**:
```json
{
    "id": 5,
    "email": "newuser@example.com",
    "username": "newuser",
    "full_name": "John Doe",
    "is_active": false,
    "is_verified": true,
    "created_at": "2026-02-18T10:30:00Z"
}
```

#### 4. Delete User
```
DELETE /api/admin/users/{user_id}/
Header: Authorization: Bearer {admin_token}
```

**Response**:
```json
{
    "message": "User deleted successfully"
}
```

---

## User History Pages

### User's Own History
**URL**: `http://localhost:8000/history/`

**What users see**:
- Only their own predictions
- Filtered by: `Prediction.objects.filter(user=request.user)`
- Can view, download, and delete their own records

**API**: `GET /api/predictions/history/`
- Returns only predictions for logged-in user

### Admin's System-Wide History
**URL**: `http://localhost:8000/admin/history/`

**What admins see**:
- All predictions from all users
- User email shown with each prediction
- Advanced filtering and sorting options
- Can delete any record

**API**: `GET /api/admin/users/{user_id}/history/`
- Returns all predictions for specified user

---

## Complete User Lifecycle

### Step 1: User Registration
```mermaid
User → Registration Page → Enter Details → Submit → Account Created
                                                          ↓
                                                    Stored in Database
```

### Step 2: Admin Sees New User
```mermaid
New User Created → Database Updated → Admin Visits /admin/users/
                                            ↓
                                      New User Visible in List
```

### Step 3: User Makes Predictions
```mermaid
User Logs In → Dashboard → Upload File → Analyze → Prediction Saved
                                                      ↓
                                              Creates Prediction Record
                                              Links to User ID
```

### Step 4: Admin Views User Activity
```mermaid
Admin → /admin/users/ → Click User Eye Icon → View Details Modal
                              ↓
                        Shows User Info + Last 5 Predictions
```

### Step 5: Admin Can Manage User
```mermaid
Admin Options:
├── Edit Status → Activate/Deactivate/Verify
├── View History → See all predictions
└── Delete User → Permanently remove account
```

---

## User Status Management

### User Fields in Admin Panel

| Field | Options | Description |
|-------|---------|-------------|
| **is_active** | true/false | Account enabled/disabled |
| **is_verified** | true/false | Email verified/unverified |
| **is_staff** | false (users) | Admin flag (false for regular users) |
| **is_superuser** | false (users) | Superuser flag (false for regular users) |

### Admin Actions

**Activate/Deactivate User**
- Deactivate: User cannot login
- Reactivate: User can login again

**Verify/Unverify Email**
- Unverified: User hasn't confirmed email yet
- Verified: Email confirmed

**Delete User**
- Removes user and all associated data
- Irreversible action (with confirmation)

---

## Practical Examples

### Scenario 1: New User Signup

1. **User registers** at `/register/` with email: `alice@company.com`
2. **Admin checks** `/admin/users/` → sees "alice@company.com" in list
3. **Admin clicks eye icon** → sees Alice's details:
   - Created: 2026-02-18
   - Status: Active
   - Verified: No
   - Predictions: 0
4. **Admin verifies** → flags email as verified
5. **Alice logs in** → uses `/dashboard/` and `/analyze/`

### Scenario 2: Managing User Activity

1. **Alice uploads** network_traffic.csv → analysis runs
2. **Prediction saved** → linked to Alice's account
3. **Admin checks** `/admin/history/` → sees Alice's analysis
   - Filename: network_traffic.csv
   - Samples: 1000
   - Attacks: 45
   - User: alice@company.com
4. **Admin can view** → click eye icon to see full details
5. **Admin can delete** → if needed

### Scenario 3: Deactivating a User

1. **Admin navigates** to `/admin/users/`
2. **Finds user** → alice@company.com
3. **Clicks pencil icon** → opens edit modal
4. **Unchecks "Active"** → saves changes
5. **Alice cannot login** → account deactivated
6. **History still visible** → admin can view past predictions
7. **Admin can reactivate** → by checking Active again

### Scenario 4: Deleting a User

1. **Admin opens** user details modal
2. **Clicks "Delete User"** button
3. **Confirms deletion** → with warning message
4. **User removed** → account and associated data deleted
5. **Alice tries to login** → "Invalid email or password"

---

## Admin Control Panel

### User Management Interface

**Column 1: User Info**
- Email
- Username
- Full Name

**Column 2: Status**
- Active/Inactive badge (green/red)
- Verified/Unverified icon

**Column 3: Join Date**
- User creation date

**Column 4: Actions**
- 👁️ View Details (opens modal)
- ✏️ Edit Status (opens edit form)

### User Details Modal Shows:
- Full user information
- Last 5 predictions with details
  - Filename
  - Attacks detected
  - Normal count
  - Analysis date
- Delete button (with confirmation)

---

## Security Features

### Admin Access Control
- Only `is_staff=true` users can access admin pages
- Endpoints check `is_staff` flag before returning data
- JWT tokens validated for all API calls

### User Data Isolation
- Regular users see only their own predictions
- Users cannot access other users' data
- Admin has system-wide visibility

### User Status Controls
- Deactivation prevents login
- Deletion is irreversible
- All changes logged in database

---

## Database Model Relations

```
User (Custom)
├── id (PK)
├── email (unique)
├── username (unique)
├── full_name
├── is_active
├── is_verified
├── is_staff (admin flag)
├── created_at
└── predictions (FK) ↓

Prediction
├── id (PK)
├── user_id (FK → User)
├── filename
├── total_samples
├── attacks_detected
├── normal_count
├── results_json
└── created_at
```

---

## Testing the System

### Test Case 1: User Registration
```bash
POST /api/auth/register/
{
    "email": "testuser@example.com",
    "username": "testuser",
    "password": "TestPass123",
    "confirm_password": "TestPass123",
    "full_name": "Test User"
}
```
✓ User created
✓ Visible in admin panel
✓ Can login

### Test Case 2: Admin Management
```bash
# Login as admin
POST /api/admin/login/
{
    "email": "admin@cybershield.ai",
    "password": "Admin@123456"
}

# View all users
GET /api/admin/users/

# Edit user status
PATCH /api/admin/users/6/
{
    "is_active": false
}

# Delete user
DELETE /api/admin/users/6/
```

### Test Case 3: History Isolation
```bash
# User sees only their predictions
GET /api/predictions/history/
→ Returns 3 records (user's own)

# Admin sees specific user's predictions
GET /api/admin/users/6/history/
→ Returns 3 records (for user 6)

# Admin sees all predictions
GET /admin/history/ (page)
→ Displays all predictions from all users
```

---

## Summary

✅ **User Registration**: Users can signup via `/register/`
✅ **Admin Visibility**: New users appear immediately in `/admin/users/`
✅ **User Management**: Admins can view, edit, and delete users
✅ **History Filtering**: User history filtered by user; admin history shows all
✅ **Access Control**: Only `is_staff` users can access admin pages
✅ **Data Isolation**: Users see only their own data; admins see all

All functionality is fully implemented and ready to use!
