"""
Core Serializers
=================
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from .models import Prediction, Dataset, MLModel

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    
    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'full_name', 'is_active', 'is_verified', 'created_at']
        read_only_fields = ['id', 'is_active', 'is_verified', 'created_at']


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    
    password = serializers.CharField(write_only=True, min_length=8, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['email', 'username', 'password', 'confirm_password', 'full_name']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match'})
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('confirm_password')
        return User.objects.create_user(**validated_data)


class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile."""
    
    class Meta:
        model = User
        fields = ['email', 'full_name']


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for password change."""
    
    current_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, min_length=8, validators=[validate_password])
    
    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect')
        return value


class PredictionSerializer(serializers.ModelSerializer):
    """Serializer for Prediction model."""
    
    class Meta:
        model = Prediction
        fields = ['id', 'filename', 'total_samples', 'attacks_detected', 'normal_count', 'results_json', 'created_at']
        read_only_fields = ['id', 'created_at']


class DashboardStatsSerializer(serializers.Serializer):
    """Serializer for dashboard statistics."""
    
    total_analyses = serializers.IntegerField()
    total_attacks = serializers.IntegerField()
    total_normal = serializers.IntegerField()
    total_records = serializers.IntegerField()


class DatasetSerializer(serializers.ModelSerializer):
    """Serializer for Dataset model."""
    
    class Meta:
        model = Dataset
        fields = ['id', 'name', 'description', 'samples_count', 'features_count', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class MLModelSerializer(serializers.ModelSerializer):
    """Serializer for MLModel model."""
    
    class Meta:
        model = MLModel
        fields = ['id', 'name', 'model_type', 'description', 'accuracy', 'precision', 'recall', 'f1_score', 'status', 'is_default', 'created_at']
        read_only_fields = ['id', 'created_at']
