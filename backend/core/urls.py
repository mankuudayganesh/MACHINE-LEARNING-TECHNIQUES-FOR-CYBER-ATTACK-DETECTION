"""
Core URLs
==========
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    # Page routes
    path('', views.index_view, name='index'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('analyze/', views.analyze_view, name='analyze'),
    path('history/', views.history_view, name='history'),
    path('settings/', views.settings_view, name='settings'),
    
    # Admin routes
    path('admin/login/', views.admin_login_view, name='admin_login'),
    path('admin/dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin/users/', views.admin_users_view, name='admin_users'),
    path('admin/history/', views.admin_history_view, name='admin_history'),
    
    # Auth API
    path('api/auth/register/', views.RegisterView.as_view(), name='api_register'),
    path('api/auth/login/', views.LoginView.as_view(), name='api_login'),
    path('api/auth/refresh/', TokenRefreshView.as_view(), name='api_token_refresh'),
    
    # Admin Auth API
    path('api/admin/login/', views.AdminLoginView.as_view(), name='api_admin_login'),
    path('api/admin/check/', views.AdminCheckView.as_view(), name='api_admin_check'),
    
    # User API
    path('api/users/me/', views.UserMeView.as_view(), name='api_user_me'),
    path('api/users/me/change-password/', views.ChangePasswordView.as_view(), name='api_change_password'),
    
    # Admin User Management API
    path('api/admin/users/', views.AdminUsersListView.as_view(), name='api_admin_users'),
    path('api/admin/users/<int:user_id>/', views.AdminUserManageView.as_view(), name='api_admin_manage_user'),
    path('api/admin/users/<int:user_id>/history/', views.AdminUserHistoryView.as_view(), name='api_admin_user_history'),
    
    # Predictions API
    path('api/predictions/analyze/', views.AnalyzeView.as_view(), name='api_analyze'),
    path('api/predictions/history/', views.PredictionHistoryView.as_view(), name='api_history'),
    path('api/predictions/stats/', views.DashboardStatsView.as_view(), name='api_stats'),
    path('api/predictions/<int:pk>/', views.PredictionDetailView.as_view(), name='api_prediction_detail'),
    
    # Admin Dashboard API
    path('api/admin/stats/', views.AdminDashboardStatsView.as_view(), name='api_admin_stats'),
    path('api/admin/datasets/', views.AdminDatasetsView.as_view(), name='api_admin_datasets'),
    path('api/admin/models/', views.AdminModelsView.as_view(), name='api_admin_models'),
    path('api/admin/settings/', views.AdminSettingsView.as_view(), name='api_admin_settings'),
]

