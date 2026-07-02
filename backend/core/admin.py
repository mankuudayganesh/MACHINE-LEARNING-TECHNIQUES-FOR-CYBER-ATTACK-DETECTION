from django.contrib import admin
from django.contrib.auth import get_user_model
from .models import Prediction, Dataset, MLModel

User = get_user_model()


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['email', 'username', 'full_name', 'is_active', 'is_verified', 'created_at']
    list_filter = ['is_active', 'is_verified', 'is_staff']
    search_fields = ['email', 'username', 'full_name']
    ordering = ['-created_at']


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ['filename', 'user', 'total_samples', 'attacks_detected', 'normal_count', 'created_at']
    list_filter = ['created_at']
    search_fields = ['filename', 'user__email']
    ordering = ['-created_at']


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):
    list_display = ['name', 'samples_count', 'features_count', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['-created_at']


@admin.register(MLModel)
class MLModelAdmin(admin.ModelAdmin):
    list_display = ['name', 'model_type', 'accuracy', 'status', 'is_default', 'created_at']
    list_filter = ['model_type', 'status', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['-created_at']
