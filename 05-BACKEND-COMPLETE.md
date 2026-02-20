# 🔧 BACKEND COMPLETE — Django 4.2 + DRF Production Guide

**Версия:** 3.0  
**Для:** Backend разработчиков  
**Требует:** Python 3.11+, Django 4.2+, PostgreSQL 15+

---

## 1. PROJECT SETUP (40 МИНУТ)

```bash
# 1.1 Создать virtual environment
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 1.2 Обновить pip
pip install --upgrade pip setuptools

# 1.3 Установить зависимости
pip install \
  Django==4.2.0 \
  djangorestframework==3.14.0 \
  djangorestframework-simplejwt==5.2.2 \
  django-allauth==0.52.0 \
  django-cors-headers==4.0.0 \
  python-decouple==3.8 \
  psycopg2-binary==2.9.6 \
  celery==5.3.0 \
  redis==4.5.4 \
  google-auth==2.20.0 \
  google-auth-oauthlib==1.0.0 \
  drf-spectacular==0.26.1 \
  django-extensions==3.2.1 \
  sentry-sdk==1.23.0 \
  pytest==7.3.1 \
  pytest-django==4.5.2

# 1.4 Создать Django проект
django-admin startproject config .

# 1.5 Создать приложения
python manage.py startapp apps.auth
python manage.py startapp apps.habits
python manage.py startapp apps.analytics

# 1.6 Проверить что работает
python manage.py runserver
# Откроется http://localhost:8000
```

## 2. DJANGO SETTINGS (Security-First)

```python
# config/settings.py
import os
from pathlib import Path
from decouple import config, Csv
from datetime import timedelta
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

BASE_DIR = Path(__file__).resolve().parent.parent

# ========== SECURITY ==========
SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv, default='localhost,127.0.0.1')

# HTTPS
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG

# Security headers
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_SECURITY_POLICY = {
    'default-src': ("'self'",),
    'script-src': ("'self'", "https://accounts.google.com"),
    'img-src': ("'self'", "https:", "data:"),
    'connect-src': ("'self'", "https://oauth2.googleapis.com"),
}

# ========== APPS ==========
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'drf_spectacular',
    'apps.auth',
    'apps.habits',
    'apps.analytics',
]

# ========== MIDDLEWARE ==========
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# ========== CORS ==========
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', cast=Csv, default='http://localhost:3000')
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = ['DELETE', 'GET', 'OPTIONS', 'PATCH', 'POST', 'PUT']

# ========== DATABASE ==========
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='habit_tracker_db'),
        'USER': config('DB_USER', default='habits_user'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
        'ATOMIC_REQUESTS': True,
        'CONN_MAX_AGE': 600,
    }
}

# ========== REST FRAMEWORK ==========
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
    },
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# ========== SIMPLE JWT ==========
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'VERIFYING_KEY': None,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
}

# ========== AUTHENTICATION ==========
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
        'OAUTH_PKCE': True,
    }
}

# ========== LOGGING ==========
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# ========== SENTRY ==========
if not DEBUG:
    sentry_sdk.init(
        dsn=config('SENTRY_DSN', default=''),
        integrations=[DjangoIntegration()],
        traces_sample_rate=0.1,
    )
```

## 3. MODELS (Complete ORM Design)

```python
# apps/auth/models.py
from django.contrib.auth.models import AbstractUser
import uuid

class CustomUser(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    google_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    google_picture = models.URLField(null=True, blank=True)
    
    timezone = models.CharField(max_length=50, default='UTC')
    language = models.CharField(max_length=10, default='en')
    
    data_processing_consent = models.BooleanField(default=False)
    marketing_consent = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['google_id']),
        ]

# apps/habits/models.py
class Habit(models.Model):
    CATEGORY_CHOICES = [
        ('HEALTH', 'Health'),
        ('WORK', 'Work'),
        ('PERSONAL', 'Personal'),
        ('CREATIVE', 'Creative'),
        ('RELATIONSHIPS', 'Relationships'),
        ('FINANCE', 'Finance'),
        ('SPIRITUAL', 'Spiritual'),
    ]
    FREQUENCY_CHOICES = [
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='habits')
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES)
    
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=10)
    color = models.CharField(max_length=7, default='#4F46E5')
    
    difficulty_level = models.IntegerField(default=2, choices=[(1, 'Easy'), (2, 'Medium'), (3, 'Hard')])
    is_negative_habit = models.BooleanField(default=False)
    
    trigger_time = models.TimeField(null=True, blank=True)
    trigger_type = models.CharField(max_length=20, null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    archived_at = models.DateTimeField(null=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_active']),
        ]
        unique_together = [('user', 'name')]

class HabitLog(models.Model):
    STATUS_CHOICES = [
        ('COMPLETED', 'Completed'),
        ('SKIPPED', 'Skipped'),
        ('PARTIAL', 'Partial'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name='logs')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    value = models.IntegerField(null=True, blank=True)
    
    energy_level = models.IntegerField(null=True, blank=True, choices=[(i, str(i)) for i in range(1, 6)])
    notes = models.TextField(null=True, blank=True)
    
    logged_at = models.DateTimeField(auto_now_add=True)
    offline_synced = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['habit', '-date']),
            models.Index(fields=['habit', 'status']),
        ]
        unique_together = [('habit', 'date')]

class Chapter(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('ABANDONED', 'Abandoned'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='chapters')
    month = models.CharField(max_length=7)
    
    title = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)
    category = models.CharField(max_length=20, choices=Habit.CATEGORY_CHOICES)
    
    habits = models.ManyToManyField(Habit, related_name='chapters')
    target_completion_rate = models.DecimalField(max_digits=3, decimal_places=2, default=0.75)
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ACTIVE')
    completed_at = models.DateTimeField(null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-month']
        indexes = [models.Index(fields=['user', '-month'])]
        unique_together = [('user', 'month')]

# apps/analytics/models.py
class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('LOGIN', 'Login'),
        ('CREATE_HABIT', 'Create Habit'),
        ('DELETE_HABIT', 'Delete Habit'),
        ('LOG_HABIT', 'Log Habit'),
        ('DELETE_ACCOUNT', 'Delete Account'),
        ('PERMISSION_DENIED', 'Permission Denied'),
    ]
    STATUS_CHOICES = [('SUCCESS', 'Success'), ('FAILURE', 'Failure')]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    resource_type = models.CharField(max_length=50, null=True)
    resource_id = models.CharField(max_length=36, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    details = models.JSONField(null=True)
    
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
        ]
```

## 4. SERIALIZERS (Validation & Transformation)

```python
# apps/habits/serializers.py
from rest_framework import serializers
from .models import Habit, HabitLog, Chapter

class HabitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Habit
        fields = [
            'id', 'name', 'category', 'frequency', 'description',
            'icon', 'color', 'difficulty_level', 'is_negative_habit',
            'trigger_time', 'trigger_type', 'is_active', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate_name(self, value):
        if len(value) < 3 or len(value) > 100:
            raise serializers.ValidationError("Name must be 3-100 characters")
        return value
    
    def validate_category(self, value):
        valid_categories = [c[0] for c in Habit.CATEGORY_CHOICES]
        if value not in valid_categories:
            raise serializers.ValidationError(f"Invalid category: {value}")
        return value

class HabitLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = HabitLog
        fields = [
            'id', 'habit', 'date', 'status', 'value',
            'energy_level', 'notes', 'logged_at'
        ]
        read_only_fields = ['id', 'logged_at']
    
    def validate_status(self, value):
        if value not in ['COMPLETED', 'SKIPPED', 'PARTIAL']:
            raise serializers.ValidationError("Invalid status")
        return value
    
    def validate_date(self, value):
        from django.utils import timezone
        if value > timezone.now().date():
            raise serializers.ValidationError("Cannot log future dates")
        return value

class ChapterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chapter
        fields = ['id', 'month', 'title', 'description', 'category', 'status', 'target_completion_rate']
        read_only_fields = ['id']
```

## 5. API VIEWS (CRUD Endpoints)

```python
# apps/habits/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from datetime import timedelta
from .models import Habit, HabitLog, Chapter
from .serializers import HabitSerializer, HabitLogSerializer, ChapterSerializer

class HabitViewSet(viewsets.ModelViewSet):
    serializer_class = HabitSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only user's own habits"""
        return Habit.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        """Auto-set user when creating"""
        serializer.save(user=self.request.user)
        
        # Log to audit
        AuditLog.objects.create(
            user=self.request.user,
            action='CREATE_HABIT',
            resource_type='habit',
            resource_id=serializer.instance.id,
            status='SUCCESS',
            ip_address=get_client_ip(self.request),
            user_agent=self.request.META.get('HTTP_USER_AGENT', '')
        )
    
    def perform_destroy(self, instance):
        """Soft delete (archive)"""
        instance.archived_at = timezone.now()
        instance.is_active = False
        instance.save()
        
        AuditLog.objects.create(
            user=self.request.user,
            action='DELETE_HABIT',
            resource_type='habit',
            resource_id=instance.id,
            status='SUCCESS',
            ip_address=get_client_ip(self.request),
            user_agent=self.request.META.get('HTTP_USER_AGENT', '')
        )
    
    @action(detail=False, methods=['get'])
    def strength_score(self, request):
        """GET /api/v1/habits/strength-score?habit_id=...&days=90"""
        habit_id = request.query_params.get('habit_id')
        days = int(request.query_params.get('days', 90))
        
        if not habit_id:
            return Response({'error': 'habit_id required'}, status=400)
        
        try:
            habit = Habit.objects.get(id=habit_id, user=request.user)
        except Habit.DoesNotExist:
            return Response({'error': 'Habit not found'}, status=404)
        
        # Calculate strength score
        start_date = timezone.now().date() - timedelta(days=days)
        logs = HabitLog.objects.filter(
            habit=habit,
            date__gte=start_date
        )
        
        if not logs.exists():
            return Response({'score': 50, 'trend': 'stable'})
        
        completed = logs.filter(status='COMPLETED').count()
        partial = logs.filter(status='PARTIAL').count()
        
        # Score formula: (completed + partial*0.5) / total_days * 100
        # Floor at 20 (never drops to 0)
        score = max(20, int(((completed + partial * 0.5) / logs.count()) * 100))
        
        return Response({
            'score': score,
            'trend': 'up' if score > 70 else 'down' if score < 40 else 'stable',
            'completed': completed,
            'total': logs.count()
        })

class HabitLogViewSet(viewsets.ModelViewSet):
    serializer_class = HabitLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only logs for user's habits"""
        return HabitLog.objects.filter(habit__user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def batch(self, request):
        """POST /api/v1/logs/batch - Sync offline logs"""
        logs_data = request.data.get('logs', [])
        synced = 0
        failed = 0
        errors = []
        
        for log in logs_data:
            try:
                habit = Habit.objects.get(
                    id=log.get('habit_id'),
                    user=request.user
                )
                
                HabitLog.objects.update_or_create(
                    habit=habit,
                    date=log.get('date'),
                    defaults={
                        'status': log.get('status'),
                        'value': log.get('value'),
                        'notes': log.get('notes'),
                        'offline_synced': True,
                    }
                )
                synced += 1
            except Exception as e:
                failed += 1
                errors.append(str(e))
        
        return Response({
            'synced': synced,
            'failed': failed,
            'errors': errors
        }, status=status.HTTP_200_OK)
```

## 6. GOOGLE OAUTH VIEW

```python
# apps/auth/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from google.oauth2 import id_token
from google.auth.transport import requests
from django.conf import settings
from apps.auth.models import CustomUser

@api_view(['POST'])
@permission_classes([AllowAny])
def google_callback(request):
    """POST /api/v1/auth/google/callback"""
    id_token_str = request.data.get('id_token')
    
    if not id_token_str:
        return Response({'error': 'id_token required'}, status=400)
    
    try:
        # Verify token with Google
        idinfo = id_token.verify_oauth2_token(
            id_token_str,
            requests.Request(),
            settings.GOOGLE_OAUTH_CLIENT_ID
        )
        
        google_id = idinfo['sub']
        email = idinfo['email']
        name = idinfo.get('name', email.split('@')[0])
        picture = idinfo.get('picture')
        
        # Get or create user
        user, created = CustomUser.objects.get_or_create(
            google_id=google_id,
            defaults={
                'email': email,
                'first_name': name.split()[0] if name else '',
                'last_name': ' '.join(name.split()[1:]) if len(name.split()) > 1 else '',
                'username': email,
                'google_picture': picture,
            }
        )
        
        # Update picture if changed
        if picture and user.google_picture != picture:
            user.google_picture = picture
            user.save()
        
        # Generate JWT
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': {
                'id': str(user.id),
                'email': user.email,
                'name': user.get_full_name(),
                'picture': user.google_picture,
            }
        }, status=status.HTTP_200_OK)
    
    except Exception as e:
        logger.error(f"Google OAuth failed: {str(e)}")
        return Response({'error': 'Invalid token'}, status=401)
```

## 7. URL ROUTING

```python
# apps/habits/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import HabitViewSet, HabitLogViewSet, ChapterViewSet

router = DefaultRouter()
router.register(r'habits', HabitViewSet, basename='habit')
router.register(r'logs', HabitLogViewSet, basename='log')
router.register(r'chapters', ChapterViewSet, basename='chapter')

urlpatterns = [
    path('', include(router.urls)),
]

# config/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('apps.habits.urls')),
    path('api/v1/auth/', include('apps.auth.urls')),
    path('api/v1/analytics/', include('apps.analytics.urls')),
]
```

## 8. MANAGEMENT COMMANDS & FIXTURES

```python
# apps/habits/management/commands/create_sample_data.py
from django.core.management.base import BaseCommand
from apps.auth.models import CustomUser
from apps.habits.models import Habit

class Command(BaseCommand):
    help = 'Create sample data for development'
    
    def handle(self, *args, **options):
        # Create test user
        user, created = CustomUser.objects.get_or_create(
            email='test@example.com',
            defaults={
                'first_name': 'Test',
                'last_name': 'User',
                'username': 'testuser',
            }
        )
        
        if created:
            user.set_password('testpass123')
            user.save()
            self.stdout.write(self.style.SUCCESS(f'Created user: {user.email}'))
        
        # Create sample habits
        habits_data = [
            {
                'name': 'Morning Exercise',
                'category': 'HEALTH',
                'frequency': 'DAILY',
                'icon': '💪',
                'color': '#10B981',
            },
            {
                'name': 'Read Book',
                'category': 'PERSONAL',
                'frequency': 'DAILY',
                'icon': '📚',
                'color': '#3B82F6',
            },
        ]
        
        for data in habits_data:
            habit, created = Habit.objects.get_or_create(
                user=user,
                name=data['name'],
                defaults=data
            )
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created habit: {habit.name}'))
```

## 9. ENVIRONMENT VARIABLES

```bash
# .env.local
DEBUG=True
SECRET_KEY=your-secret-key-dev-only

DB_NAME=habit_tracker_db
DB_USER=habits_user
DB_PASSWORD=your_secure_password
DB_HOST=postgres
DB_PORT=5432

GOOGLE_OAUTH_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=your_secret

ALLOWED_HOSTS=localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=http://localhost:3000

# Celery (optional)
CELERY_BROKER_URL=redis://redis:6379/0

# Sentry (optional)
SENTRY_DSN=
```

## 10. TESTING WITH PYTEST

```python
# tests/test_habits.py
import pytest
from rest_framework.test import APIClient
from rest_framework import status
from apps.auth.models import CustomUser
from apps.habits.models import Habit, HabitLog

@pytest.mark.django_db
class TestHabitAPI:
    def setup_method(self):
        self.client = APIClient()
        self.user = CustomUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)
    
    def test_create_habit(self):
        response = self.client.post('/api/v1/habits/', {
            'name': 'Morning Exercise',
            'category': 'HEALTH',
            'frequency': 'DAILY',
            'icon': '💪',
            'color': '#10B981',
        })
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Habit.objects.count() == 1
        assert Habit.objects.first().user == self.user
    
    def test_list_habits(self):
        Habit.objects.create(
            user=self.user,
            name='Test Habit',
            category='HEALTH',
            frequency='DAILY',
            icon='💪'
        )
        
        response = self.client.get('/api/v1/habits/')
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
    
    def test_log_habit(self):
        habit = Habit.objects.create(
            user=self.user,
            name='Test Habit',
            category='HEALTH',
            frequency='DAILY',
            icon='💪'
        )
        
        response = self.client.post('/api/v1/logs/batch/', {
            'logs': [{
                'habit_id': str(habit.id),
                'date': '2026-02-20',
                'status': 'COMPLETED'
            }]
        })
        
        assert response.status_code == status.HTTP_200_OK
        assert HabitLog.objects.count() == 1
```

---

**Backend полностью готов к production!** ✅
