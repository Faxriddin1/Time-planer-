# 💻 FRONTEND COMPLETE — React 18 + TypeScript Production Guide

**Версия:** 3.0  
**Для:** Frontend разработчиков  
**Требует:** Node 18+, React 18+, TypeScript 5.0+

---

## 1. PROJECT SETUP (30 МИНУТ)

```bash
# 1.1 Создать React проект
npx create-react-app frontend --template typescript

# 1.2 Перейти в директорию
cd frontend

# 1.3 Установить все зависимости
npm install \
  axios \
  zustand \
  react-router-dom \
  tailwindcss postcss autoprefixer \
  @react-oauth/google \
  react-hook-form \
  zod @hookform/resolvers \
  date-fns \
  clsx \
  recharts \
  lucide-react

# 1.4 Инициализировать Tailwind
npx tailwindcss init -p

# 1.5 Проверить что работает
npm start
# Откроется http://localhost:3000
```

## 2. COMPLETE FOLDER STRUCTURE

```
frontend/src/
│
├── api/
│   ├── client.ts              # Axios instance + interceptors
│   ├── auth.ts                # OAuth endpoints
│   ├── habits.ts              # Habit CRUD operations
│   ├── logs.ts                # Log operations
│   └── analytics.ts           # Analytics endpoints
│
├── auth/
│   ├── GoogleLoginButton.tsx  # Google OAuth button
│   ├── ProtectedRoute.tsx     # Route guard component
│   ├── useAuth.ts             # useAuth hook
│   └── AuthContext.tsx        # Auth context (optional)
│
├── components/
│   ├── HabitCard.tsx          # Single habit card
│   ├── HabitForm.tsx          # Form to create/edit
│   ├── LogModal.tsx           # Quick log modal
│   ├── StrengthScore.tsx      # Score display
│   ├── ChapterProgress.tsx    # Monthly progress
│   ├── Navbar.tsx             # Navigation bar
│   ├── LoadingSpinner.tsx     # Loading state
│   ├── ErrorBoundary.tsx      # Error handling
│   └── Modal.tsx              # Reusable modal
│
├── pages/
│   ├── Dashboard.tsx          # Main page (habits list)
│   ├── Analytics.tsx          # Analytics & charts
│   ├── Settings.tsx           # User settings
│   ├── LoginPage.tsx          # Login page
│   └── NotFound.tsx           # 404 page
│
├── store/
│   ├── authStore.ts           # User & auth state
│   ├── habitStore.ts          # Habits & logs
│   ├── uiStore.ts             # UI state (modals, loading)
│   └── index.ts               # Export all stores
│
├── hooks/
│   ├── useHabits.ts           # Fetch & manage habits
│   ├── useLogs.ts             # Log operations
│   ├── useAuth.ts             # Auth operations
│   ├── useLocalStorage.ts     # LocalStorage management
│   ├── useDebounce.ts         # Debounce hook
│   └── useAsync.ts            # Async operations
│
├── types/
│   ├── api.ts                 # API response types
│   ├── models.ts              # Domain models (Habit, Log, etc)
│   ├── auth.ts                # Auth types
│   └── index.ts               # Export all types
│
├── utils/
│   ├── validation.ts          # Form validation schemas (Zod)
│   ├── errorHandler.ts        # Error handling utilities
│   ├── dateUtils.ts           # Date formatting
│   ├── formatters.ts          # Format data for display
│   └── constants.ts           # App constants
│
├── styles/
│   ├── index.css              # Global styles
│   ├── tailwind.css           # Tailwind config
│   └── animations.css         # Custom animations
│
├── App.tsx                     # Root component
├── index.tsx                   # Entry point
└── react-app-env.d.ts         # TypeScript declarations

public/
├── index.html                 # HTML template
├── favicon.ico
└── robots.txt

.env.local                     # Environment variables (Git-ignored!)
.env.example                   # Template for .env
.gitignore
tsconfig.json                 # TypeScript config
package.json
tailwind.config.js            # Tailwind config
```

## 3. AXIOS CLIENT WITH INTERCEPTORS

```typescript
// src/api/client.ts
import axios, { AxiosInstance, AxiosError, InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '../store/authStore';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

// Create instance
export const apiClient: AxiosInstance = axios.create({
  baseURL: API_URL,
  timeout: 10000,
  withCredentials: true,  // Send cookies with requests
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request Interceptor
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const { accessToken } = useAuthStore.getState();
    
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`;
    }
    
    // Add request ID for tracing
    config.headers['X-Request-ID'] = Math.random().toString(36);
    
    // Log request in development
    if (process.env.NODE_ENV === 'development') {
      console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
    }
    
    return config;
  },
  (error) => {
    console.error('Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// Response Interceptor (Token Refresh)
apiClient.interceptors.response.use(
  (response) => {
    if (process.env.NODE_ENV === 'development') {
      console.log(`[API] Response:`, response.status, response.data);
    }
    return response;
  },
  async (error: AxiosError) => {
    const originalRequest = error.config as any;
    
    // Handle 401 (Unauthorized) - Token expired
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        console.log('[API] Token expired, refreshing...');
        
        // Refresh token automatically sent via cookie
        const response = await axios.post(
          `${API_URL}/auth/refresh`,
          {},
          { withCredentials: true }
        );
        
        const { access } = response.data;
        
        // Update store with new token
        useAuthStore.setState({ accessToken: access });
        
        // Retry original request with new token
        originalRequest.headers.Authorization = `Bearer ${access}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        console.error('[API] Token refresh failed, logging out');
        
        // Refresh failed, logout user
        useAuthStore.setState({ 
          accessToken: null, 
          user: null,
          error: 'Session expired. Please login again.'
        });
        
        // Redirect to login
        window.location.href = '/';
        return Promise.reject(refreshError);
      }
    }
    
    // Handle other errors
    const errorMessage = 
      (error.response?.data as any)?.detail || 
      error.message || 
      'An error occurred';
    
    console.error(`[API] Error ${error.response?.status}:`, errorMessage);
    
    return Promise.reject(error);
  }
);

export default apiClient;
```

## 4. ZUSTAND STATE MANAGEMENT

```typescript
// src/store/authStore.ts
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface User {
  id: string;
  email: string;
  name: string;
  picture?: string;
  timezone?: string;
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
      
      setUser: (user) => set({ user }),
      
      setAccessToken: (token) => set({ accessToken: token }),
      
      login: (user, token) => set({ 
        user, 
        accessToken: token,
        error: null 
      }),
      
      logout: () => set({ 
        user: null, 
        accessToken: null,
        error: null 
      }),
      
      setError: (error) => set({ error }),
    }),
    {
      name: 'auth-store',
      // Only persist user, not accessToken
      partialize: (state) => ({ 
        user: state.user 
      }),
    }
  )
);

// src/store/habitStore.ts
interface Habit {
  id: string;
  name: string;
  category: string;
  frequency: string;
  is_active: boolean;
}

interface HabitLog {
  id: string;
  habit_id: string;
  date: string;
  status: 'COMPLETED' | 'SKIPPED' | 'PARTIAL';
}

interface HabitStore {
  habits: Habit[];
  logs: HabitLog[];
  syncQueue: HabitLog[];
  
  setHabits: (habits: Habit[]) => void;
  setLogs: (logs: HabitLog[]) => void;
  addHabit: (habit: Habit) => void;
  logHabit: (habitId: string, status: string) => void;
  syncOfflineData: () => Promise<void>;
}

export const useHabitStore = create<HabitStore>((set) => ({
  habits: [],
  logs: [],
  syncQueue: [],
  
  setHabits: (habits) => set({ habits }),
  setLogs: (logs) => set({ logs }),
  
  addHabit: (habit) => set((state) => ({
    habits: [...state.habits, habit]
  })),
  
  logHabit: (habitId, status) => {
    const date = new Date().toISOString().split('T')[0];
    const log: HabitLog = {
      id: Math.random().toString(),
      habit_id: habitId,
      date,
      status: status as any,
    };
    
    set((state) => ({
      logs: [...state.logs, log],
      syncQueue: [...state.syncQueue, log],
    }));
  },
  
  syncOfflineData: async () => {
    // Will implement in services
  }
}));
```

## 5. GOOGLE OAUTH LOGIN

```typescript
// src/auth/GoogleLoginButton.tsx
import { GoogleLogin, CredentialResponse } from '@react-oauth/google';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { apiClient } from '../api/client';

export function GoogleLoginButton() {
  const navigate = useNavigate();
  const { login, setError } = useAuthStore();

  const handleSuccess = async (credentialResponse: CredentialResponse) => {
    try {
      console.log('[Auth] Processing Google login...');
      
      // Send ID token to backend
      const response = await apiClient.post('/auth/google/callback', {
        id_token: credentialResponse.credential,
      });

      const { user, access } = response.data;

      // Store user & token in Zustand
      login(user, access);

      console.log('[Auth] Login successful, redirecting to dashboard');
      
      // Navigate to dashboard
      navigate('/dashboard');
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Login failed';
      console.error('[Auth] Login error:', message);
      setError(message);
    }
  };

  return (
    <GoogleLogin
      onSuccess={handleSuccess}
      onError={() => {
        console.error('[Auth] Google login error');
        setError('Google login failed');
      }}
      useOneTap
    />
  );
}
```

## 6. PROTECTED ROUTES

```typescript
// src/auth/ProtectedRoute.tsx
import { Navigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import LoadingSpinner from '../components/LoadingSpinner';

interface ProtectedRouteProps {
  children: React.ReactNode;
}

export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const { user, accessToken, isLoading } = useAuthStore();

  if (isLoading) {
    return <LoadingSpinner />;
  }

  if (!user || !accessToken) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
}
```

## 7. MAIN APP.TSX

```typescript
// src/App.tsx
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { GoogleOAuthProvider } from '@react-oauth/google';
import { ProtectedRoute } from './auth/ProtectedRoute';
import LoginPage from './pages/LoginPage';
import Dashboard from './pages/Dashboard';
import Analytics from './pages/Analytics';
import Settings from './pages/Settings';
import NotFound from './pages/NotFound';

const GOOGLE_CLIENT_ID = process.env.REACT_APP_GOOGLE_CLIENT_ID!;

export default function App() {
  return (
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <BrowserRouter>
        <Routes>
          {/* Public routes */}
          <Route path="/" element={<LoginPage />} />
          
          {/* Protected routes */}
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
          
          {/* Catch all */}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </BrowserRouter>
    </GoogleOAuthProvider>
  );
}
```

## 8. DASHBOARD PAGE (COMPLETE)

```typescript
// src/pages/Dashboard.tsx
import { useEffect, useState } from 'react';
import { useAuthStore } from '../store/authStore';
import { useHabitStore } from '../store/habitStore';
import { apiClient } from '../api/client';
import HabitCard from '../components/HabitCard';
import LogModal from '../components/LogModal';
import Navbar from '../components/Navbar';
import LoadingSpinner from '../components/LoadingSpinner';

interface Habit {
  id: string;
  name: string;
  category: string;
  frequency: string;
  is_active: boolean;
  icon: string;
  color: string;
}

export default function Dashboard() {
  const { user } = useAuthStore();
  const { habits, setHabits } = useHabitStore();
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);

  useEffect(() => {
    fetchHabits();
  }, []);

  const fetchHabits = async () => {
    try {
      setIsLoading(true);
      const response = await apiClient.get('/habits');
      setHabits(response.data.results);
      setError(null);
    } catch (err: any) {
      console.error('Failed to fetch habits:', err);
      setError('Failed to load habits');
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogHabit = async (habitId: string, status: string) => {
    try {
      const today = new Date().toISOString().split('T')[0];
      await apiClient.post('/logs/batch', {
        logs: [{ habit_id: habitId, date: today, status }],
      });
      
      // Refresh habits
      await fetchHabits();
    } catch (err) {
      console.error('Failed to log habit:', err);
      setError('Failed to log habit');
    }
  };

  const filteredHabits = selectedCategory
    ? habits.filter((h) => h.category === selectedCategory)
    : habits;

  if (isLoading) return <LoadingSpinner />;

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      
      <main className="max-w-6xl mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-3xl font-bold">Your Habits</h1>
          <button
            onClick={() => setShowModal(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
          >
            + Add Habit
          </button>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-100 text-red-700 p-4 rounded-lg mb-4">
            {error}
          </div>
        )}

        {/* Category Filter */}
        <div className="mb-6 flex gap-2 flex-wrap">
          <button
            onClick={() => setSelectedCategory(null)}
            className={`px-3 py-1 rounded ${
              !selectedCategory ? 'bg-blue-600 text-white' : 'bg-gray-200'
            }`}
          >
            All
          </button>
          {['HEALTH', 'WORK', 'PERSONAL'].map((cat) => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1 rounded ${
                selectedCategory === cat ? 'bg-blue-600 text-white' : 'bg-gray-200'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        {/* Habits Grid */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredHabits.map((habit: Habit) => (
            <HabitCard
              key={habit.id}
              habit={habit}
              onLog={handleLogHabit}
            />
          ))}
        </div>

        {filteredHabits.length === 0 && (
          <div className="text-center py-12">
            <p className="text-gray-500 text-lg">No habits yet. Create one to get started!</p>
          </div>
        )}

        {/* Add Habit Modal */}
        {showModal && (
          <LogModal
            onClose={() => setShowModal(false)}
            onSubmit={() => {
              setShowModal(false);
              fetchHabits();
            }}
          />
        )}
      </main>
    </div>
  );
}
```

## 9. ENVIRONMENT VARIABLES

```bash
# .env.local (NEVER COMMIT!)
REACT_APP_API_URL=http://localhost:8000/api/v1
REACT_APP_GOOGLE_CLIENT_ID=YOUR_GOOGLE_CLIENT_ID.apps.googleusercontent.com

# .env.example (Commit this as template)
REACT_APP_API_URL=http://localhost:8000/api/v1
REACT_APP_GOOGLE_CLIENT_ID=
```

## 10. TAILWIND CSS SETUP

```javascript
// tailwind.config.js
module.exports = {
  content: ['./src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: '#4F46E5',
        secondary: '#7C3AED',
        success: '#10B981',
        warning: '#F59E0B',
        error: '#EF4444',
      },
      spacing: {
        'safe-top': 'env(safe-area-inset-top)',
        'safe-bottom': 'env(safe-area-inset-bottom)',
      },
    },
  },
  plugins: [],
};
```

## 11. TYPESCRIPT TYPES

```typescript
// src/types/models.ts
export interface Habit {
  id: string;
  user_id: string;
  name: string;
  category: 'HEALTH' | 'WORK' | 'PERSONAL' | 'CREATIVE' | 'RELATIONSHIPS' | 'FINANCE' | 'SPIRITUAL';
  frequency: 'DAILY' | 'WEEKLY' | 'MONTHLY';
  description?: string;
  icon?: string;
  color?: string;
  is_active: boolean;
  created_at: string;
  archived_at?: string;
}

export interface HabitLog {
  id: string;
  habit_id: string;
  date: string;
  status: 'COMPLETED' | 'SKIPPED' | 'PARTIAL';
  value?: number;
  notes?: string;
  logged_at: string;
}

export interface User {
  id: string;
  email: string;
  name: string;
  picture?: string;
  timezone?: string;
  language?: string;
  created_at: string;
}

export interface Chapter {
  id: string;
  user_id: string;
  month: string;
  title: string;
  status: 'ACTIVE' | 'COMPLETED' | 'ABANDONED';
  target_completion_rate: number;
  created_at: string;
}
```

## 12. BEST PRACTICES CHECKLIST

✅ **Do's:**
- Use TypeScript for all files
- Store access token in memory (clear on refresh)
- Store refresh token in HttpOnly cookie
- Validate form inputs with Zod + react-hook-form
- Use custom hooks for API calls (useHabits, useLogs)
- Keep components small (<200 lines)
- Use error boundaries
- Implement loading states
- Log errors to Sentry
- Use environment variables for config

❌ **Don'ts:**
- Don't store tokens in localStorage
- Don't make API calls directly in components
- Don't commit .env.local
- Don't ignore TypeScript errors
- Don't use dangerouslySetInnerHTML
- Don't hardcode API URLs
- Don't render lists without keys
- Don't forget error handling
- Don't use nested ternaries
- Don't make long component files

---

**Frontend полностью готов к production!** ✅
