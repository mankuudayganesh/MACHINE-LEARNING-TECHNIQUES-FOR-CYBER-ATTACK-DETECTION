# System Architecture & User Management Flow

## Complete System Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                          CyberShield AI System                           │
└──────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                           FRONTEND LAYER                                │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  PUBLIC PAGES              USER PAGES             ADMIN PAGES          │
│  ├─ Landing (/)            ├─ Dashboard/        ├─ Admin Login        │
│  ├─ Login/login/           ├─ Analyze/          ├─ Admin Dashboard    │
│  └─ Register/register/     ├─ History/          ├─ User Management    │
│                            └─ Settings/         └─ All History        │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                           API LAYER (REST)                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  AUTH           │  USERS              │  ADMIN              │ PREDICTIONS
│  ├─ Register    │  ├─ Get Me          │  ├─ Admin Login     │ ├─ Analyze
│  ├─ Login       │  ├─ Update Profile  │  ├─ Check Access    │ ├─ History
│  ├─ Refresh     │  └─ Change Password │  ├─ List Users      │ ├─ Stats
│  └─ Admin Login │                     │  ├─ Update User     │ └─ Details
│                 │                     │  ├─ Delete User     │
│                 │                     │  ├─ User History    │
│                 │                     │  ├─ Datasets        │
│                 │                     │  └─ Models          │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                       BUSINESS LOGIC LAYER                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  USER MANAGEMENT              │  ADMIN MANAGEMENT                      │
│  ├─ Create User               │  ├─ Verify Admin (is_staff)           │
│  ├─ Update User               │  ├─ Update User Status                │
│  ├─ Deactivate Account        │  ├─ Delete User & Data                │
│  ├─ Query Own Predictions     │  ├─ Query All Predictions             │
│  └─ Filter History by User    │  ├─ Query All Users                   │
│                               │  ├─ Manage Datasets                   │
│                               │  └─ Manage ML Models                  │
│                                                                         │
│  ML SERVICE                   │  AUTHENTICATION                        │
│  ├─ Load Model                │  ├─ JWT Token Generation              │
│  ├─ Process CSV               │  ├─ Token Validation                  │
│  ├─ Run Prediction            │  ├─ Password Hashing                  │
│  └─ Save Results              │  └─ Permission Checking               │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────┐
│                        DATA LAYER (Database)                            │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  USER TABLE              │  PREDICTION TABLE                           │
│  ├─ id (PK)              │  ├─ id (PK)                                │
│  ├─ email (unique)       │  ├─ user_id (FK) ──┐                      │
│  ├─ username (unique)    │  ├─ filename       │                      │
│  ├─ full_name            │  ├─ total_samples  │                      │
│  ├─ password_hash        │  ├─ attacks_det    │                      │
│  ├─ is_active            │  ├─ normal_count   │                      │
│  ├─ is_verified          │  ├─ results_json   │                      │
│  ├─ is_staff (ADMIN)     │  └─ created_at     │                      │
│  └─ created_at           │                    │                      │
│                          │                    │                      │
│  DATASET TABLE           │  MLMODEL TABLE     │                      │
│  ├─ id (PK)              │  ├─ id (PK)        │                      │
│  ├─ name                 │  ├─ name           │                      │
│  ├─ description          │  ├─ model_type     │                      │
│  ├─ file_path            │  ├─ accuracy       │                      │
│  ├─ samples_count        │  ├─ precision      │                      │
│  ├─ features_count       │  ├─ recall         │                      │
│  ├─ is_active            │  ├─ f1_score       │                      │
│  └─ created_at           │  ├─ status         │                      │
│                          │  ├─ is_default     │                      │
│                          │  └─ created_at     │                      │
│                                               │                      │
│                                        ┌──────┘                      │
│                                        │                            │
│                                     1:N Relationship                │
│                                     (One User has Many Predictions) │
│                                                                     │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## User Registration & Signup Flow

```
┌─────────────────────┐
│   User Opens       │
│ /register/ Page    │
└──────────┬──────────┘
           │
           ↓
┌─────────────────────────────────┐
│   User Fills Form               │
│ ├─ Email                        │
│ ├─ Username                     │
│ ├─ Password (8+ chars)          │
│ ├─ Full Name                    │
│ └─ [Sign Up Button]             │
└──────────┬──────────────────────┘
           │
           ↓
┌─────────────────────────────────┐
│  POST /api/auth/register/       │
│  - Validate inputs              │
│  - Check email uniqueness       │
│  - Check username uniqueness    │
│  - Hash password                │
└──────────┬──────────────────────┘
           │
           ↓
┌─────────────────────────────────┐
│  Create User in Database        │
│ ├─ id: auto                     │
│ ├─ email: from form             │
│ ├─ username: from form          │
│ ├─ password_hash: encrypted     │
│ ├─ is_staff: FALSE (regular)    │
│ ├─ is_active: TRUE              │
│ ├─ is_verified: FALSE           │
│ └─ created_at: timestamp        │
└──────────┬──────────────────────┘
           │
           ↓
┌──────────────────────────────────┐
│  Generate JWT Token             │
│ ├─ access_token (15 min)        │
│ ├─ refresh_token (7 days)       │
│ └─ token_type: "bearer"         │
└──────────┬───────────────────────┘
           │
           ↓
┌──────────────────────────────────┐
│  Store Token in localStorage    │
│ ├─ access_token                 │
│ ├─ refresh_token                │
│ └─ redirect to /dashboard/      │
└──────────┬───────────────────────┘
           │
           ↓
    USER LOGS IN ✓
    (Can access /dashboard/)
```

---

## Admin Viewing New Users

```
┌──────────────────────────────┐
│   Admin Logs In              │
│ http://localhost:8000/       │
│ admin/login/                 │
└────────────┬─────────────────┘
             │
             ↓
┌──────────────────────────────┐
│ POST /api/admin/login/       │
│ - Verify admin@cyber...      │
│ - Check is_staff = TRUE      │
│ - Generate token             │
└────────────┬─────────────────┘
             │
             ↓
┌──────────────────────────────┐
│ Redirect to                  │
│ /admin/dashboard/            │
└────────────┬─────────────────┘
             │
             ↓
┌──────────────────────────────┐
│ Admin Navigates to           │
│ /admin/users/                │
│ (Click "User Management")    │
└────────────┬─────────────────┘
             │
             ↓
┌──────────────────────────────┐
│ GET /api/admin/users/        │
│ Header:                      │
│ Authorization: Bearer TOKEN  │
│                              │
│ Backend:                     │
│ ├─ Check is_staff = TRUE    │
│ ├─ Query User.objects.all() │
│ └─ Return all users         │
└────────────┬─────────────────┘
             │
             ↓
┌──────────────────────────────┐
│ Display User List            │
│ ┌──────────────────────────┐ │
│ │ Email      │ Username │ ││ │
│ ├──────────────────────────┤ │
│ │ admin@...  │ admin    │ ││ │
│ ├──────────────────────────┤ │
│ │ user1@...  │ user1    │ ││ │
│ ├──────────────────────────┤ │
│ │ testuser@..│ testuser │ ││ │
│ └──────────────────────────┘ │
│             │                │
│      [Eye] [Pencil]          │
└────────────┬─────────────────┘
             │
    ✓ New users appear here
```

---

## Admin Managing User

```
┌─────────────────────────────┐
│  Admin Clicks Eye Icon      │
│  (View User Details)        │
└────────────┬────────────────┘
             │
             ↓
┌─────────────────────────────┐
│ GET /api/admin/users/5/     │
│ - Load user info            │
│ - Query predictions         │
└────────────┬────────────────┘
             │
             ↓
┌─────────────────────────────┐
│ Modal Opens Showing:        │
│ ├─ Email                    │
│ ├─ Username                 │
│ ├─ Full Name                │
│ ├─ Status (Active/Inactive) │
│ ├─ Verified (Yes/No)        │
│ ├─ Join Date                │
│ ├─ Recent Predictions (5)   │
│ └─ [Delete User] Button     │
└────────────┬────────────────┘
             │
      ┌──────┴──────┐
      │             │
      ↓             ↓
   [Delete]      [Close]
      │
      ↓
┌──────────────────────────┐
│ Confirm Delete Popup     │
│ "Delete this user?"      │
│ [Cancel] [Confirm]       │
└────────────┬─────────────┘
             │
             ↓
┌──────────────────────────┐
│ DELETE /api/admin/       │
│ users/5/                 │
│                          │
│ Backend:                 │
│ ├─ Check is_staff       │
│ ├─ Find user (id=5)     │
│ ├─ Delete user record   │
│ ├─ Cascade delete:      │
│ │  ├─ All predictions   │
│ │  └─ All related data  │
│ └─ Return success msg   │
└────────────┬─────────────┘
             │
             ↓
    USER DELETED ✓
    (Removed from system)
```

---

## User Making Prediction & Admin Viewing

```
┌────────────────────────────┐
│ User (testuser) Logs In    │
│ /Login page                │
└────────────┬───────────────┘
             │
             ↓
┌────────────────────────────┐
│ Goes to /dashboard/        │
│ Gets user's statistics     │
└────────────┬───────────────┘
             │
             ↓
┌────────────────────────────┐
│ Uploads network_data.csv   │
│ /api/predictions/analyze/  │
│                            │
│ Backend:                   │
│ ├─ Read CSV file          │
│ ├─ Run ML model           │
│ ├─ Get results            │
│ └─ Save Prediction        │
│    ├─ user_id = 5         │
│    ├─ filename = "net..." │
│    ├─ total_samples=1000  │
│    ├─ attacks_det = 45    │
│    └─ created_at = now    │
└────────────┬───────────────┘
             │
             ↓
┌────────────────────────────┐
│ User Views in /history/    │
│ (Only sees own predictions)│
│ - network_data.csv        │
│   Samples: 1000           │
│   Attacks: 45             │
│   Normal: 955             │
└────────────────────────────┘

                              ADMIN VIEW
                              │
                              ↓
                    ┌──────────────────────┐
                    │ Admin Goes to        │
                    │ /admin/history/      │
                    │                      │
                    │ Loads ALL predictions│
                    │ from all users       │
                    └──────────┬───────────┘
                               │
                               ↓
                    ┌──────────────────────┐
                    │ TABLE SHOWS:         │
                    ├──────────────────────┤
                    │ File   │ User │ ... │
                    ├──────────────────────┤
                    │ net... │test..│ ... │
                    │ model..│user1 │ ... │
                    │ data.. │user2 │ ... │
                    └──────────┬───────────┘
                               │
                               ↓
                    ┌──────────────────────┐
                    │ Admin can:           │
                    │ ✓ View details      │
                    │ ✓ See user email    │
                    │ ✓ View all results  │
                    │ ✓ Delete record     │
                    └──────────────────────┘
```

---

## Data Isolation

```
SAME PREDICTION RECORD
(In database: Prediction ID #42)

┌──────────────────────────┬──────────────────────┐
│    USER VIEW             │    ADMIN VIEW        │
├──────────────────────────┼──────────────────────┤
│ /history/                │ /admin/history/      │
│                          │                      │
│ Shows:                   │ Shows:               │
│ ├─ File: analysis.csv   │ ├─ File: analysis.csv
│ ├─ Samples: 1000        │ ├─ User: testuser... │
│ ├─ Attacks: 45          │ ├─ Samples: 1000     │
│ └─ Date: Feb 18, 2026   │ ├─ Attacks: 45       │
│                          │ └─ Date: Feb 18,... │
│ Filter Query:            │                      │
│ Prediction.objects      │ Filter Query:        │
│  .filter(               │ Prediction.objects  │
│   user=request.user     │  .all()             │
│  )                      │                      │
└──────────────────────────┴──────────────────────┘

        SAME DATA, DIFFERENT VIEWS
```

---

## Access Control Matrix

```
┌────────────────────────────────────────────────────┐
│ USER        │ PUBLIC | USER | ADMIN | DATABASE     │
├────────────────────────────────────────────────────┤
│ Login       │   ✓    │  ✗  │  ✗   │ Not checked  │
├────────────────────────────────────────────────────┤
│ Register    │   ✓    │  ✗  │  ✗   │ Not checked  │
├────────────────────────────────────────────────────┤
│ Dashboard   │   ✗    │  ✓  │  ✓   │ JWT required │
├────────────────────────────────────────────────────┤
│ /history/   │   ✗    │  ✓  │  ✗   │ Filtered by user
├────────────────────────────────────────────────────┤
│ /admin/login│   ✓    │  ✗  │  ✗   │ Not checked  │
├────────────────────────────────────────────────────┤
│ /admin/     │   ✗    │  ✗  │  ✓   │ is_staff=True
│ dashboard   │        │     │      │ required     │
├────────────────────────────────────────────────────┤
│ /admin/     │   ✗    │  ✗  │  ✓   │ is_staff=True
│ users/      │        │     │      │ required     │
├────────────────────────────────────────────────────┤
│ /admin/     │   ✗    │  ✗  │  ✓   │ all predictions
│ history/    │        │     │      │ visible      │
├────────────────────────────────────────────────────┤
│ /settings/  │   ✗    │  ✓  │  ✓   │ JWT required │
└────────────────────────────────────────────────────┘
```

---

## Token Flow

```
┌──────────────────────────────────────────────────┐
│ USER LOGIN FLOW                                  │
├──────────────────────────────────────────────────┤
│                                                  │
│ POST /api/auth/login/                           │
│ {email, password}                               │
│         ↓                                        │
│ Verify credentials                              │
│         ↓                                        │
│ Generate Tokens:                                │
│ ├─ access_token (15 min expiry)                │
│ ├─ refresh_token (7 days expiry)               │
│ └─ Return to frontend                           │
│         ↓                                        │
│ Frontend stores in localStorage:                │
│ ├─ localStorage.setItem('access_token', ...)  │
│ └─ localStorage.setItem('refresh_token', ...)│
│         ↓                                        │
│ Use access_token for API calls:                 │
│ Header: Authorization: Bearer {token}          │
│         ↓                                        │
│ When token expires:                             │
│ POST /api/auth/refresh/                         │
│ {refresh_token}                                 │
│         ↓                                        │
│ Get new access_token                            │
│                                                  │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│ ADMIN LOGIN FLOW (Same + Admin Verification)    │
├──────────────────────────────────────────────────┤
│                                                  │
│ POST /api/admin/login/                          │
│ {email, password}                               │
│         ↓                                        │
│ Verify credentials                              │
│         ↓                                        │
│ Check is_staff = TRUE                           │
│         ↓ (if false, return 403 Forbidden)      │
│ Generate Admin Tokens                           │
│         ↓                                        │
│ Store token + set localStorage.isAdmin = true  │
│         ↓                                        │
│ Can access /admin/* pages                       │
│                                                  │
└──────────────────────────────────────────────────┘
```

---

## Summary

✅ **Complete User Management System**:
- Users register → immediately visible to admin
- Admin can view, edit, and delete users
- History automatically isolated by user
- All access controlled by JWT tokens and is_staff flag
- Data properly stored in relational database
- Frontend and backend securely separated

**The system is production-ready for user management!**
