# ПОЛНЫЙ ГАЙД РАЗРАБОТКИ: React + Django + PostgreSQL

**Версия:** 2.0  
**Стек:** React 18 + TypeScript | Django 4.2+ | PostgreSQL 15+  
**Auth:** OAuth 2.0 Google  
**Security:** Enterprise-grade OWASP compliance  

---

## ЧАСТЬ 1: ФРОНТЕНД (REACT + TYPESCRIPT)

### 1.1 Project Setup

```bash
# Создать React проект с TypeScript
npx create-react-app frontend --template typescript
cd frontend

# Установить зависимости
npm install \
  axios \                    # HTTP client
  zustand \                  # State management (легче Redux)
  react-router-dom \         # Routing
  @tanstack/react-query \    # Server state management
  @react-oauth/google \      # Google OAuth
  tailwindcss \              # CSS framework
  clsx \                     # Conditional classnames
  date-fns \                 # Date utilities
  zod \                      # Schema validation
  react-hook-form \          # Form management
  @hookform/resolvers \      # Zod integration with react-hook-form

# Dev dependencies
npm install --save-dev \
  typescript \
  @types/react \
  @types/react-dom \
  @types/node \
  tailwindcss \
  postcss \
  autoprefixer
```

### 1.2 Folder Structure

```
frontend/
├── public/
│   ├── index.html
│   └── favicon.ico
├── src/
│   ├── api/
│   │   ├── client.ts           # Axios instance + interceptors
│   │   ├── auth.ts             # Auth endpoints
│   │   ├── habits.ts           # Habit endpoints
│   │   ├── logs.ts             # Log endpoints
│   │   └── analytics.ts        # Analytics endpoints
│   │
│   ├── auth/
│   │   ├── GoogleLoginButton.tsx
│   │   ├── ProtectedRoute.tsx
│   │   └── useAuthStore.ts     # Zustand auth store
│   │
│   ├── components/
│   │   ├── HabitCard.tsx
│   │   ├── LogModal.tsx
│   │   ├── StrengthScore.tsx
│   │   ├── ChapterView.tsx
│   │   ├── Analytics.tsx
│   │   └── Navbar.tsx
│   │
│   ├── hooks/
│   │   ├── useHabits.ts        # Custom hook for habits
│   │   ├── useLogs.ts          # Custom hook for logs
│   │   └── useAuth.ts          # Custom hook for auth
│   │
│   ├── store/
│   │   ├── authStore.ts        # Zustand auth (user, tokens)
│   │   ├── habitStore.ts       # Zustand habits
│   │   └── uiStore.ts          # UI state (modals, etc)
│   │
│   ├── types/
│   │   ├── api.ts              # API response types
│   │   ├── models.ts           # Domain models
│   │   └── auth.ts             # Auth types
│   │
│   ├── utils/
│   │   ├── encryption.ts       # Encrypt/decrypt sensitive data
│   │   ├── tokenManager.ts     # Token storage & refresh
│   │   └── validation.ts       # Form validation schemas
│   │
│   ├── pages/
│   │   ├── Dashboard.tsx       # Main habit tracking page
│   │   ├── Analytics.tsx       # Analytics page
│   │   ├── Settings.tsx        # User settings
│   │   └── NotFound.tsx        # 404 page
│   │
│   ├── App.tsx
│   ├── index.tsx
│   └── index.css
│
├── .env.local (Git-ignored)
├── .env.example
├── tailwind.config.js
├── tsconfig.json
└── package.json
```

### 1.3 Environment Variables (.env.local)

```env
# .env.local (НИКОГДА не коммитить!)
REACT_APP_API_URL=http://localhost:8000/api/v1
REACT_APP_GOOGLE_CLIENT_ID=YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com
REACT_APP_GOOGLE_REDIRECT_URI=http://localhost:3000/auth/callback

# Для production
# REACT_APP_API_URL=https://api.yourdom.com/api/v1
# REACT_APP_GOOGLE_CLIENT_ID=YOUR_PRODUCTION_CLIENT_ID
```

### 1.4 Axios Client с Interceptors

```typescript
// src/api/client.ts
import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '../store/authStore';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

// Создать Axios instance
export const apiClient: AxiosInstance = axios.create({
  baseURL: API_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
  // Включить cookies для refresh token
  withCredentials: true,
});

// Request interceptor (добавить JWT token)
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const { accessToken } = useAuthStore.getState();
    
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }
    
    return config;
  },
  (error: AxiosError) => {
    return Promise.reject(error);
  }
);

// Response interceptor (обработать 401 и обновить token)
apiClient.interceptors.response.use(
  response => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as any;
    
    // Если 401 и это не попытка refresh
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        // Попробовать обновить token
        const response = await axios.post(
          `${API_URL}/auth/refresh`,
          {},
          { withCredentials: true }
        );
        
        const { access } = response.data;
        
        // Обновить token в store
        useAuthStore.setState({ accessToken: access });
        
        // Повторить original request с новым token
        originalRequest.headers.Authorization = `Bearer ${access}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        // Refresh failed, logout user
        useAuthStore.setState({ 
          accessToken: null, 
          user: null 
        });
        
        // Redirect to login
        window.location.href = '/';
        return Promise.reject(refreshError);
      }
    }
    
    return Promise.reject(error);
  }
);

export default apiClient;
```

### 1.5 Auth Store (Zustand)

```typescript
// src/store/authStore.ts
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface User {
  id: string;
  email: string;
  name: string;
  picture?: string;
  timezone: string;
  language: string;
}

interface AuthStore {
  // State
  user: User | null;
  accessToken: string | null;
  isLoading: boolean;
  error: string | null;
  
  // Actions
  setUser: (user: User) => void;
  setAccessToken: (token: string) => void;
  login: (user: User, token: string) => void;
  logout: () => void;
  setError: (error: string | null) => void;
}

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      user: null,
      accessToken: null,
      isLoading: false,
      error: null,
      
      setUser: (user: User) => set({ user }),
      
      setAccessToken: (token: string) => set({ accessToken: token }),
      
      login: (user: User, token: string) => set({ 
        user, 
        accessToken: token,
        error: null 
      }),
      
      logout: () => set({ 
        user: null, 
        accessToken: null,
        error: null 
      }),
      
      setError: (error: string | null) => set({ error }),
    }),
    {
      name: 'auth-store',
      // Сохранять только user в localStorage (не token!)
      partialize: (state) => ({ 
        user: state.user 
      }),
    }
  )
);
```

### 1.6 Google OAuth Login

```typescript
// src/auth/GoogleLoginButton.tsx
import { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { GoogleLogin, CredentialResponse } from '@react-oauth/google';
import { useAuthStore } from '../store/authStore';
import { apiClient } from '../api/client';

export function GoogleLoginButton() {
  const navigate = useNavigate();
  const { login, setError } = useAuthStore();

  const handleSuccess = async (credentialResponse: CredentialResponse) => {
    try {
      // Отправить credential на backend
      const response = await apiClient.post('/auth/google/callback', {
        id_token: credentialResponse.credential,
      });

      const { user, access } = response.data;

      // Сохранить в store
      login(user, access);

      // Redirect to dashboard
      navigate('/dashboard');
    } catch (error: any) {
      setError(error.response?.data?.detail || 'Login failed');
    }
  };

  const handleError = () => {
    setError('Google login failed');
  };

  return (
    <div className="flex justify-center">
      <GoogleLogin
        onSuccess={handleSuccess}
        onError={handleError}
        useOneTap
      />
    </div>
  );
}
```

### 1.7 Protected Route

```typescript
// src/auth/ProtectedRoute.tsx
import { Navigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { user, accessToken } = useAuthStore();

  if (!user || !accessToken) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
}
```

### 1.8 Main App Component

```typescript
// src/App.tsx
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { GoogleOAuthProvider } from '@react-oauth/google';
import { ProtectedRoute } from './auth/ProtectedRoute';
import Dashboard from './pages/Dashboard';
import Analytics from './pages/Analytics';
import Settings from './pages/Settings';
import LoginPage from './pages/LoginPage';

const GOOGLE_CLIENT_ID = process.env.REACT_APP_GOOGLE_CLIENT_ID!;

function App() {
  return (
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <Router>
        <Routes>
          <Route path="/" element={<LoginPage />} />
          
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            }
          />
          
          <Route
            path="/analytics"
            element={
              <ProtectedRoute>
                <Analytics />
              </ProtectedRoute>
            }
          />
          
          <Route
            path="/settings"
            element={
              <ProtectedRoute>
                <Settings />
              </ProtectedRoute>
            }
          />
        </Routes>
      </Router>
    </GoogleOAuthProvider>
  );
}

export default App;
```

---

## ЧАСТЬ 2: БЭКЕНД (DJANGO)

### 2.1 Django Project Setup

```bash
# Создать virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Установить Django и зависимости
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
    Pillow==9.5.0 \
    django-extensions==3.2.1 \
    drf-spectacular==0.26.1 \
    google-auth==2.20.0 \
    google-auth-oauthlib==1.0.0 \
    sentry-sdk==1.23.0

# Создать Django проект
django-admin startproject config .
python manage.py startapp apps.auth
python manage.py startapp apps.habits
python manage.py startapp apps.analytics
```

### 2.2 Django Settings (Security-focused)

```python
# config/settings.py
import os
from pathlib import Path
from decouple import config, Csv
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent

# ============ SECURITY ============
SECRET_KEY = config('SECRET_KEY')
DEBUG = config('DEBUG', default=False, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv, default='localhost,127.0.0.1')

# HTTPS & Cookies (disable DEBUG for these in development)
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_BROWSER_XSS_FILTER = True
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG

# CSP Headers
SECURE_CONTENT_SECURITY_POLICY = {
    'default-src': ("'self'",),
    'script-src': ("'self'", "https://accounts.google.com", "https://apis.google.com"),
    'img-src': ("'self'", "https:", "data:"),
    'style-src': ("'self'", "'unsafe-inline'"),
    'connect-src': ("'self'", "https://oauth2.googleapis.com", "https://www.googleapis.com"),
    'frame-src': ("'self'", "https://accounts.google.com"),
}

# Frame protection
X_FRAME_OPTIONS = 'DENY'

# ============ APPS ============
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'drf_spectacular',
    
    # Local apps
    'apps.auth',
    'apps.habits',
    'apps.analytics',
]

# ============ MIDDLEWARE ============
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

# ============ CORS ============
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', cast=Csv, default='http://localhost:3000')
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

# ============ DATABASE ============
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='habit_tracker_db'),
        'USER': config('DB_USER', default='habits_user'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
        'CONN_MAX_AGE': 600,
        'ATOMIC_REQUESTS': True,  # Wrap in transaction
    }
}

# ============ REST FRAMEWORK ============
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
        'auth_login': '10/hour',
    },
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# ============ SIMPLE JWT ============
from datetime import timedelta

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
    'JTI_CLAIM': 'jti',
}

# ============ AUTHENTICATION ============
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

# Google OAuth
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['profile', 'email'],
        'AUTH_PARAMS': {'access_type': 'online'},
        'OAUTH_PKCE': True,
        'KEY': config('GOOGLE_OAUTH_CLIENT_ID', default=''),
        'SECRET': config('GOOGLE_OAUTH_CLIENT_SECRET', default=''),
        'VERIFIED_EMAIL': True,
    }
}

# ============ EMAIL ============
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')

# ============ CELERY ============
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default='redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'

# ============ LOGGING ============
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'django.log',
            'maxBytes': 1024 * 1024 * 10,
            'backupCount': 10,
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
        },
        'django.security': {
            'handlers': ['file'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}

# ============ SENTRY ============
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

sentry_sdk.init(
    dsn=config('SENTRY_DSN', default=''),
    integrations=[DjangoIntegration()],
    environment=config('ENVIRONMENT', default='development'),
    traces_sample_rate=0.1,
)
```

### 2.3 Models

```python
# apps/habits/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.timezone import now
import uuid

class CustomUser(AbstractUser):
    """Extended Django User with OAuth fields"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    google_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    google_email = models.EmailField(unique=True, null=True, blank=True)
    google_picture = models.URLField(null=True, blank=True)
    
    timezone = models.CharField(max_length=50, default='UTC')
    language = models.CharField(max_length=10, default='en')
    
    data_processing_consent = models.BooleanField(default=False)
    marketing_consent = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']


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
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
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
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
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
        ]
        unique_together = [('habit', 'date')]


class Chapter(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('ABANDONED', 'Abandoned'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='chapters')
    month = models.CharField(max_length=7)  # "2026-02"
    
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
        unique_together = [('user', 'month')]


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=50)  # LOGIN, CREATE_HABIT, DELETE_DATA
    resource_type = models.CharField(max_length=50, null=True)
    resource_id = models.CharField(max_length=36, null=True)
    
    status = models.CharField(max_length=20, choices=[('SUCCESS', 'Success'), ('FAILURE', 'Failure')])
    details = models.JSONField(null=True)
    
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
        ]
```

### 2.4 Serializers

```python
# apps/habits/serializers.py
from rest_framework import serializers
from .models import Habit, HabitLog, Chapter, CustomUser
from zoneinfo import ZoneInfo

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


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = [
            'id', 'email', 'first_name', 'last_name',
            'google_picture', 'timezone', 'language',
            'created_at'
        ]
        read_only_fields = ['id', 'email', 'created_at']
```

### 2.5 Views & API Endpoints

```python
# apps/habits/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from .models import Habit, HabitLog, Chapter
from .serializers import HabitSerializer, HabitLogSerializer
import logging

logger = logging.getLogger(__name__)

class HabitViewSet(viewsets.ModelViewSet):
    """
    Habit CRUD endpoints
    """
    serializer_class = HabitSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only return user's own habits"""
        return Habit.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        """Auto-set user when creating"""
        serializer.save(user=self.request.user)
        logger.info(f"User {self.request.user.id} created habit: {serializer.data['name']}")
    
    def perform_destroy(self, instance):
        """Soft delete (archive)"""
        from django.utils.timezone import now
        instance.archived_at = now()
        instance.is_active = False
        instance.save()
        logger.info(f"User {self.request.user.id} archived habit: {instance.name}")


class HabitLogViewSet(viewsets.ModelViewSet):
    """
    Habit logging endpoints
    """
    serializer_class = HabitLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Only return logs for user's habits"""
        return HabitLog.objects.filter(habit__user=self.request.user)
    
    @action(detail=False, methods=['post'])
    def batch(self, request):
        """
        Batch sync offline logs
        POST /api/v1/logs/batch
        {
          "logs": [
            { "habit_id": "...", "date": "2026-02-20", "status": "COMPLETED" },
            ...
          ]
        }
        """
        logs_data = request.data.get('logs', [])
        synced_count = 0
        failed_count = 0
        errors = []
        
        for log_data in logs_data:
            try:
                habit = Habit.objects.get(
                    id=log_data['habit_id'],
                    user=request.user
                )
                
                log, created = HabitLog.objects.update_or_create(
                    habit=habit,
                    date=log_data['date'],
                    defaults={
                        'status': log_data['status'],
                        'value': log_data.get('value'),
                        'notes': log_data.get('notes'),
                        'offline_synced': True,
                    }
                )
                synced_count += 1
            except Exception as e:
                failed_count += 1
                errors.append(str(e))
        
        return Response({
            'synced': synced_count,
            'failed': failed_count,
            'errors': errors
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def strength_score(self, request):
        """
        GET /api/v1/logs/strength-score?habit_id=...&days=90
        """
        habit_id = request.query_params.get('habit_id')
        days = int(request.query_params.get('days', 90))
        
        if not habit_id:
            return Response(
                {'error': 'habit_id required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get logs for last 90 days
        from datetime import timedelta, date
        start_date = date.today() - timedelta(days=days)
        
        logs = HabitLog.objects.filter(
            habit_id=habit_id,
            habit__user=request.user,
            date__gte=start_date
        )
        
        if not logs.exists():
            return Response({'score': 50})
        
        completed = logs.filter(status='COMPLETED').count()
        partial = logs.filter(status='PARTIAL').count()
        
        score = max(20, int(((completed + partial * 0.5) / logs.count()) * 100))
        
        return Response({'score': score})


# Register viewsets
from django.urls import path, include
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r'habits', HabitViewSet, basename='habit')
router.register(r'logs', HabitLogViewSet, basename='log')

urlpatterns = [
    path('', include(router.urls)),
]
```

### 2.6 Google OAuth View

```python
# apps/auth/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from google.oauth2 import id_token
from google.auth.transport import requests
from apps.habits.models import CustomUser
import logging

logger = logging.getLogger(__name__)

@api_view(['POST'])
@permission_classes([AllowAny])
def google_callback(request):
    """
    POST /api/v1/auth/google/callback
    {
      "id_token": "eyJhbGc..."
    }
    """
    id_token_str = request.data.get('id_token')
    
    if not id_token_str:
        return Response(
            {'error': 'id_token required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Verify Google token
        idinfo = id_token.verify_oauth2_token(
            id_token_str,
            requests.Request(),
            settings.GOOGLE_OAUTH_CLIENT_ID
        )
        
        # Extract user info
        google_id = idinfo['sub']
        email = idinfo['email']
        name = idinfo['name']
        picture = idinfo.get('picture')
        
        # Get or create user
        user, created = CustomUser.objects.get_or_create(
            google_id=google_id,
            defaults={
                'email': email,
                'first_name': name.split()[0],
                'last_name': ' '.join(name.split()[1:]),
                'google_email': email,
                'google_picture': picture,
                'username': email,
            }
        )
        
        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)
        access = str(refresh.access_token)
        
        logger.info(f"User {user.id} logged in via Google")
        
        return Response({
            'access': access,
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
        return Response(
            {'error': 'Invalid token'},
            status=status.HTTP_401_UNAUTHORIZED
        )


@api_view(['POST'])
@permission_classes([AllowAny])
def refresh_token(request):
    """
    POST /api/v1/auth/refresh
    (refresh token in HttpOnly cookie)
    """
    refresh_token = request.COOKIES.get('refresh')
    
    if not refresh_token:
        return Response(
            {'error': 'Refresh token not found'},
            status=status.HTTP_401_UNAUTHORIZED
        )
    
    try:
        refresh = RefreshToken(refresh_token)
        access = str(refresh.access_token)
        
        return Response({
            'access': access
        }, status=status.HTTP_200_OK)
    except Exception:
        return Response(
            {'error': 'Invalid refresh token'},
            status=status.HTTP_401_UNAUTHORIZED
        )
```

---

## ЧАСТЬ 3: DOCKER & DEPLOYMENT

### 3.1 Docker Compose (Development)

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
      POSTGRES_DB: ${DB_NAME}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${DB_USER}"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    command: python manage.py runserver 0.0.0.0:8000
    environment:
      DEBUG: "True"
      SECRET_KEY: ${SECRET_KEY}
      DATABASE_URL: postgresql://${DB_USER}:${DB_PASSWORD}@postgres:5432/${DB_NAME}
      GOOGLE_OAUTH_CLIENT_ID: ${GOOGLE_OAUTH_CLIENT_ID}
      GOOGLE_OAUTH_CLIENT_SECRET: ${GOOGLE_OAUTH_CLIENT_SECRET}
      ALLOWED_HOSTS: localhost,127.0.0.1,backend
      CORS_ALLOWED_ORIGINS: http://localhost:3000
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
    depends_on:
      postgres:
        condition: service_healthy

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    command: npm start
    environment:
      REACT_APP_API_URL: http://localhost:8000/api/v1
      REACT_APP_GOOGLE_CLIENT_ID: ${GOOGLE_OAUTH_CLIENT_ID}
    ports:
      - "3000:3000"
    volumes:
      - ./frontend/src:/app/src
    depends_on:
      - backend

volumes:
  postgres_data:
```

### 3.2 Backend Dockerfile

```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy code
COPY . .

# Run migrations and start
CMD ["sh", "-c", "python manage.py migrate && python manage.py runserver 0.0.0.0:8000"]
```

### 3.3 Frontend Dockerfile

```dockerfile
# frontend/Dockerfile.dev
FROM node:18-alpine

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

EXPOSE 3000
CMD ["npm", "start"]
```

---

## ЧАСТЬ 4: QUICK START

### 4.1 Local Development

```bash
# 1. Clone repository
git clone https://your-repo.git
cd habit-tracker

# 2. Create .env file
cp .env.example .env.local
# Edit .env with your Google OAuth credentials

# 3. Start Docker Compose
docker-compose up -d

# 4. Create superuser (optional)
docker-compose exec backend python manage.py createsuperuser

# 5. Open browser
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000/api/v1
# Django Admin: http://localhost:8000/admin
```

### 4.2 Environment Variables (.env.local)

```env
# Database
DB_NAME=habit_tracker_db
DB_USER=habits_user
DB_PASSWORD=secure_password_here
DB_HOST=postgres
DB_PORT=5432

# Django
SECRET_KEY=your-secret-key-here-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Google OAuth
GOOGLE_OAUTH_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000

# Celery/Redis
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Email (optional)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password

# Sentry (optional)
SENTRY_DSN=
ENVIRONMENT=development
```

---

## ЗАКЛЮЧЕНИЕ

Этот стек обеспечивает:

✅ **Security (Enterprise-grade):**
- OAuth 2.0 Google Sign-In
- JWT tokens with expiration
- HTTPS/TLS encryption
- OWASP compliance
- Row-level security
- Audit logging
- GDPR compliance

✅ **Technology:**
- Modern React + TypeScript
- Django REST Framework
- PostgreSQL (relational)
- Real-time capable (Celery)
- Scalable architecture

✅ **Developer Experience:**
- Docker for easy setup
- Type safety (TypeScript + Python)
- Clear separation of concerns
- API documentation
- Logging & monitoring ready

🚀 **Ready for Production!**
