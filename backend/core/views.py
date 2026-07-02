"""
Core Views - API and Page Views
================================
"""

import io
import pandas as pd
from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.db.models import Sum
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .models import Prediction, Dataset, MLModel
from .serializers import (
    UserSerializer, UserCreateSerializer, UserUpdateSerializer,
    ChangePasswordSerializer, PredictionSerializer, DashboardStatsSerializer,
    DatasetSerializer, MLModelSerializer
)
try:
    from .ml_service_huggingface import ml_service
except ImportError:
    try:
        from .ml_service_multiclass import ml_service
    except ImportError:
        from .ml_service import ml_service

from .file_analyzer import analyze_file_content

User = get_user_model()

# Global system settings
SYSTEM_SETTINGS = {
    'threshold': 0.5
}



# ============== Page Views ==============

def index_view(request):
    """Landing page."""
    return render(request, 'index.html')


def login_view(request):
    """Login page."""
    return render(request, 'login.html')


def register_view(request):
    """Register page."""
    return render(request, 'register.html')


def dashboard_view(request):
    """Dashboard page."""
    return render(request, 'dashboard.html')


def analyze_view(request):
    """Analyze page."""
    return render(request, 'analyze.html')


def history_view(request):
    """History page."""
    return render(request, 'history.html')


def settings_view(request):
    """Settings page."""
    return render(request, 'settings.html')


# ============== Auth API ==============

class RegisterView(generics.CreateAPIView):
    """User registration endpoint."""
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = UserCreateSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        # Generate tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': UserSerializer(user).data,
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer'
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    """User login endpoint."""
    permission_classes = [AllowAny]
    
    def post(self, request):
        email = request.data.get('username') or request.data.get('email')
        password = request.data.get('password')
        
        if not email or not password:
            return Response(
                {'detail': 'Email and password are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'Invalid email or password'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.check_password(password):
            return Response(
                {'detail': 'Invalid email or password'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_active:
            return Response(
                {'detail': 'Account is deactivated'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Generate tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': UserSerializer(user).data,
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer'
        })


# ============== User API ==============

class UserMeView(APIView):
    """Get/Update current user."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    def put(self, request):
        serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data)
    
    def delete(self, request):
        user = request.user
        user.is_active = False
        user.save()
        return Response({'message': 'Account deleted successfully'})


class ChangePasswordView(APIView):
    """Change password endpoint."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save()
        
        return Response({'message': 'Password changed successfully'})


# ============== Predictions API ==============

class AnalyzeView(APIView):
    """Analyze uploaded CSV or static code/binary file."""
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        file = request.FILES.get('file')
        
        if not file:
            return Response(
                {'detail': 'No file uploaded'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            filename = file.name.lower()
            
            # Universal file compatibility check
            if not filename.endswith('.csv'):
                # Analyze as code/binary file using the static analyzer
                file_content = file.read()
                results = analyze_file_content(file.name, file_content)
            else:
                # Read CSV
                content = file.read().decode('utf-8')
                df = pd.read_csv(io.StringIO(content))

                # Normalize column headers to detect optional labels
                def _norm(c):
                    return str(c).replace('\ufeff', '').strip().lower().replace(' ', '_').replace('-', '_')
                df.columns = [_norm(c) for c in df.columns]

                # Extract optional ground-truth labels to echo back in response
                labels = None
                gt_col = 'label' if 'label' in df.columns else ('class' if 'class' in df.columns else None)
                if gt_col:
                    def _lbl(v):
                        s = str(v).strip().lower()
                        if s in {'1', 'attack', 'attacks', 'anomaly', 'malicious'}:
                            return 'attack'
                        if s in {'0', 'normal', 'benign'}:
                            return 'normal'
                        return str(v)
                    labels = df[gt_col].apply(_lbl).astype(str).tolist()

                # Configure threshold dynamically
                if hasattr(ml_service, '_threshold'):
                    ml_service._threshold = SYSTEM_SETTINGS.get('threshold', 0.5)
                
                # Check model override (if admin changed settings, configure model accordingly)
                active_model = MLModel.objects.filter(is_default=True).first()
                if active_model and hasattr(ml_service, '_use_transformer'):
                    ml_service._use_transformer = (active_model.model_type == 'huggingface')

                # Run ML prediction
                results = ml_service.predict(df)

                # Attach labels if present
                if labels is not None:
                    try:
                        # Ensure same length
                        if len(labels) == results.get('total_records', 0):
                            results['labels'] = labels
                    except Exception:
                        pass

            # Save to database
            prediction = Prediction.objects.create(
                user=request.user,
                filename=file.name,
                total_samples=results['total_records'],
                attacks_detected=results['attack_count'],
                normal_count=results['normal_count'],
                results_json=results
            )

            return Response(results)
        
        except Exception as e:
            return Response(
                {'detail': f'Analysis failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PredictionHistoryView(generics.ListAPIView):
    """Get prediction history for current user."""
    permission_classes = [IsAuthenticated]
    serializer_class = PredictionSerializer
    
    def get_queryset(self):
        return Prediction.objects.filter(user=self.request.user)


class PredictionDetailView(generics.RetrieveDestroyAPIView):
    """Get or delete a specific prediction."""
    permission_classes = [IsAuthenticated]
    serializer_class = PredictionSerializer
    
    def get_queryset(self):
        return Prediction.objects.filter(user=self.request.user)


class DashboardStatsView(APIView):
    """Get dashboard statistics."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        predictions = Prediction.objects.filter(user=request.user)
        
        total_analyses = predictions.count()
        stats = predictions.aggregate(
            total_attacks=Sum('attacks_detected'),
            total_normal=Sum('normal_count'),
            total_records=Sum('total_samples')
        )
        
        return Response({
            'total_analyses': total_analyses,
            'total_attacks': stats['total_attacks'] or 0,
            'total_normal': stats['total_normal'] or 0,
            'total_records': stats['total_records'] or 0
        })


# ============== Admin Views ==============

def admin_login_view(request):
    """Admin login page."""
    return render(request, 'admin/login.html')


def admin_dashboard_view(request):
    """Admin dashboard page."""
    return render(request, 'admin/dashboard.html')


def admin_users_view(request):
    """Admin user management page."""
    return render(request, 'admin/users.html')


def admin_history_view(request):
    """Admin history view page."""
    return render(request, 'admin/history.html')


# ============== Admin API ==============

class AdminLoginView(APIView):
    """Admin login endpoint."""
    permission_classes = [AllowAny]
    
    def post(self, request):
        email = request.data.get('username') or request.data.get('email')
        password = request.data.get('password')
        
        if not email or not password:
            return Response(
                {'detail': 'Email and password are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {'detail': 'Admin not found'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_staff:
            return Response(
                {'detail': 'This account does not have admin privileges'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if not user.check_password(password):
            return Response(
                {'detail': 'Invalid email or password'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_active:
            return Response(
                {'detail': 'Account is deactivated'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Generate tokens
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'user': UserSerializer(user).data,
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer'
        })


class AdminCheckView(APIView):
    """Check if user is admin."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        return Response({
            'is_admin': request.user.is_staff,
            'user': UserSerializer(request.user).data
        })


class AdminUsersListView(generics.ListAPIView):
    """Get all users for admin."""
    permission_classes = [IsAuthenticated]
    serializer_class = UserSerializer
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return User.objects.all().order_by('-created_at')
        return User.objects.none()


class AdminUserManageView(APIView):
    """Manage user (activate/deactivate)."""
    permission_classes = [IsAuthenticated]
    
    def patch(self, request, user_id):
        if not request.user.is_staff:
            return Response(
                {'detail': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Update user status
        if 'is_active' in request.data:
            user.is_active = request.data['is_active']
        if 'is_verified' in request.data:
            user.is_verified = request.data['is_verified']
        
        user.save()
        return Response(UserSerializer(user).data)
    
    def delete(self, request, user_id):
        if not request.user.is_staff:
            return Response(
                {'detail': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        user.delete()
        return Response({'message': 'User deleted successfully'})


class AdminUserHistoryView(APIView):
    """Get prediction history for a specific user."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, user_id):
        if not request.user.is_staff:
            return Response(
                {'detail': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {'detail': 'User not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        predictions = Prediction.objects.filter(user=user)
        return Response({
            'user': UserSerializer(user).data,
            'predictions': PredictionSerializer(predictions, many=True).data,
            'total_predictions': predictions.count()
        })


class AdminDashboardStatsView(APIView):
    """Get admin dashboard statistics."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not request.user.is_staff:
            return Response(
                {'detail': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        users = User.objects.count()
        predictions = Prediction.objects.all()
        datasets = Dataset.objects.filter(is_active=True).count()
        models = MLModel.objects.filter(status='active').count()
        
        total_analyses = predictions.count()
        stats = predictions.aggregate(
            total_attacks=Sum('attacks_detected'),
            total_normal=Sum('normal_count'),
            total_records=Sum('total_samples')
        )
        
        return Response({
            'total_users': users,
            'total_analyses': total_analyses,
            'total_attacks': stats['total_attacks'] or 0,
            'total_normal': stats['total_normal'] or 0,
            'total_records': stats['total_records'] or 0,
            'active_datasets': datasets,
            'active_models': models
        })


class AdminDatasetsView(generics.ListCreateAPIView):
    """Get all datasets for admin."""
    permission_classes = [IsAuthenticated]
    serializer_class = DatasetSerializer
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return Dataset.objects.all().order_by('-created_at')
        return Dataset.objects.none()


class AdminModelsView(generics.ListCreateAPIView):
    """Get all ML models for admin."""
    permission_classes = [IsAuthenticated]
    serializer_class = MLModelSerializer
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return MLModel.objects.all().order_by('-created_at')
        return MLModel.objects.none()


class AdminSettingsView(APIView):
    """Get or update admin dashboard system settings."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not request.user.is_staff:
            return Response({'detail': 'Admin privileges required'}, status=status.HTTP_403_FORBIDDEN)
        
        active_model = MLModel.objects.filter(is_default=True).first()
        return Response({
            'active_model': active_model.model_type if active_model else 'huggingface',
            'threshold': SYSTEM_SETTINGS.get('threshold', 0.5)
        })
        
    def post(self, request):
        if not request.user.is_staff:
            return Response({'detail': 'Admin privileges required'}, status=status.HTTP_403_FORBIDDEN)
        
        model_type = request.data.get('active_model')
        threshold = request.data.get('threshold')
        
        if model_type:
            # Set is_default=False for all
            MLModel.objects.update(is_default=False)
            # Set is_default=True for model_type
            MLModel.objects.filter(model_type=model_type).update(is_default=True)
            
            # Configure ml_service
            if hasattr(ml_service, '_use_transformer'):
                ml_service._use_transformer = (model_type == 'huggingface')
            
        if threshold is not None:
            try:
                val = float(threshold)
                SYSTEM_SETTINGS['threshold'] = val
                if hasattr(ml_service, '_threshold'):
                    ml_service._threshold = val
            except ValueError:
                return Response({'detail': 'Invalid threshold value'}, status=status.HTTP_400_BAD_REQUEST)
                
        return Response({'status': 'success'})

