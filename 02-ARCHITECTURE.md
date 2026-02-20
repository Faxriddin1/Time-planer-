# 🏗️ ARCHITECTURE — Полная техническая спецификация системы

**Версия:** 3.0  
**Дата:** Февраль 2026  
**Для:** Все разработчики (обязательно к прочтению)

---

## 1. HIGH-LEVEL SYSTEM DIAGRAM

```
┌─────────────────────────────────────────────────────────────────────┐
│                         БРАУЗЕР ПОЛЬЗОВАТЕЛЯ                        │
│                      (Chrome, Safari, Firefox)                      │
└────────────────────────┬────────────────────────────────────────────┘
                         │ HTTPS/2
                         ▼
        ┌────────────────────────────────────────┐
        │    CLOUDFLARE / AWS APPLICATION        │
        │    LOAD BALANCER (Multi-AZ)            │
        │                                        │
        │  ├─ SSL/TLS Termination (1.3)         │
        │  ├─ DDoS Protection                   │
        │  ├─ WAF (Web App Firewall)            │
        │  ├─ Rate Limiting (100 req/min)       │
        │  └─ Geo-blocking (optional)           │
        └────────────┬─────────────┬────────────┘
                     │             │
                     ▼             ▼
        ┌──────────────────┐  ┌──────────────────┐
        │   FRONTEND       │  │    BACKEND       │
        │  (React 18)      │  │   (Django 4.2)   │
        │  Port: 3000      │  │   Port: 8000     │
        │                  │  │                  │
        │ S3 + CloudFront  │  │  EC2 Auto-scale  │
        │ Static assets    │  │  (x3 servers)    │
        │ & bundle         │  │  Multi-AZ        │
        └──────────────────┘  └────────┬─────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                  │                  │
                    ▼                  ▼                  ▼
            ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
            │   PostgreSQL │   │    Redis     │   │  S3 Backup   │
            │  RDS Multi-AZ│   │  (optional)  │   │  (encrypted) │
            │              │   │              │   │              │
            │ ✅ HA        │   │ Cache layer  │   │ Daily backup │
            │ ✅ Backups   │   │ for perf     │   │ 30-day ret   │
            │ ✅ PITR      │   │              │   │ PITR enabled │
            └──────────────┘   └──────────────┘   └──────────────┘
```

---

## 2. FRONTEND ARCHITECTURE (React + TypeScript)

```
┌─────────────────────────────────────────────────────────────────┐
│                     REACT APPLICATION                            │
│                    (React 18 + TypeScript)                       │
└─────────────────────────────────────────────────────────────────┘

┌─ ROUTING (React Router)
│  ├─ / → LoginPage
│  ├─ /dashboard → Dashboard (protected)
│  ├─ /analytics → Analytics (protected)
│  ├─ /settings → Settings (protected)
│  └─ /404 → NotFound

┌─ STATE MANAGEMENT (Zustand)
│  ├─ authStore
│  │  ├─ user: User | null
│  │  ├─ accessToken: string | null
│  │  ├─ login(user, token)
│  │  └─ logout()
│  │
│  ├─ habitStore
│  │  ├─ habits: Habit[]
│  │  ├─ logs: HabitLog[]
│  │  ├─ syncQueue: LogToSync[]
│  │  ├─ addHabit(habit)
│  │  ├─ logHabit(habitId, status)
│  │  └─ syncOfflineData()
│  │
│  └─ uiStore
│     ├─ isModalOpen: boolean
│     ├─ isLoading: boolean
│     ├─ error: string | null
│     ├─ openModal(type)
│     └─ closeModal()

┌─ API CLIENT (Axios)
│  ├─ Request Interceptor
│  │  ├─ Add Authorization header
│  │  ├─ Add request ID (tracing)
│  │  └─ Log request (DEBUG)
│  │
│  ├─ Response Interceptor
│  │  ├─ 401 → POST /auth/refresh → Retry
│  │  ├─ 400-599 → Handle error
│  │  └─ Success → Return data
│  │
│  └─ Methods
│     ├─ GET /habits
│     ├─ POST /habits
│     ├─ POST /logs/batch
│     ├─ GET /analytics/strength
│     └─ DELETE /users/me

┌─ COMPONENTS
│  ├─ Pages
│  │  ├─ Dashboard (main habit list)
│  │  ├─ Analytics (charts & insights)
│  │  ├─ Settings (user preferences)
│  │  └─ LoginPage (OAuth flow)
│  │
│  ├─ Reusable
│  │  ├─ HabitCard
│  │  ├─ LogModal
│  │  ├─ StrengthScore
│  │  ├─ LoadingSpinner
│  │  └─ Navbar
│  │
│  └─ Auth
│     ├─ GoogleLoginButton
│     ├─ ProtectedRoute
│     └─ useAuth hook

┌─ STORAGE
│  ├─ Memory: accessToken (lost on refresh)
│  ├─ HttpOnly Cookie: refreshToken (secure)
│  ├─ IndexedDB: offlineLogs (for sync)
│  └─ SessionStorage: tempData (current session)

┌─ BUILD & DEPLOYMENT
│  ├─ npm run build → /build folder
│  ├─ Upload to S3
│  ├─ Invalidate CloudFront cache
│  └─ Serve via CloudFront CDN
```

---

## 3. BACKEND ARCHITECTURE (Django + DRF)

```
┌──────────────────────────────────────────────────────────────────┐
│                    DJANGO APPLICATION                             │
│              (Django 4.2 + Django REST Framework)                 │
└──────────────────────────────────────────────────────────────────┘

┌─ WSGI/ASGI SERVERS
│  ├─ Gunicorn (4 workers, production)
│  ├─ Django dev server (development)
│  └─ Graceful shutdown & health checks

┌─ MIDDLEWARE STACK (order matters!)
│  1. SecurityMiddleware (SSL redirect, headers)
│  2. CorsMiddleware (cross-origin requests)
│  3. CommonMiddleware (URL normalization)
│  4. CsrfViewMiddleware (CSRF tokens)
│  5. SessionMiddleware (session management)
│  6. AuthenticationMiddleware (user detection)
│  7. MessageMiddleware (messages framework)
│  8. XFrameOptionsMiddleware (clickjacking)

┌─ URL ROUTING (config/urls.py)
│  ├─ /api/v1/auth/ → OAuth & token endpoints
│  ├─ /api/v1/habits/ → Habit CRUD
│  ├─ /api/v1/logs/ → Log endpoints
│  ├─ /api/v1/analytics/ → Analytics endpoints
│  ├─ /api/v1/users/ → User endpoints
│  ├─ /admin/ → Django admin
│  └─ /health/ → Health check

┌─ AUTHENTICATION & AUTHORIZATION
│  ├─ OAuth 2.0 (Google)
│  │  ├─ verify ID token
│  │  ├─ create/update user
│  │  └─ generate JWT tokens
│  │
│  ├─ JWT (djangorestframework-simplejwt)
│  │  ├─ Access token (15 min, memory)
│  │  ├─ Refresh token (7 day, HttpOnly)
│  │  ├─ Token rotation
│  │  └─ Auto-refresh mechanism
│  │
│  └─ Permissions
│     ├─ IsAuthenticated (all API routes)
│     ├─ IsOwner (custom - resource belongs to user)
│     └─ ReadOnly (GET without auth)

┌─ API VIEWS & ENDPOINTS
│  ├─ HabitViewSet (CRUD + custom actions)
│  │  ├─ GET /habits
│  │  ├─ POST /habits
│  │  ├─ PUT /habits/{id}
│  │  ├─ DELETE /habits/{id}
│  │  └─ @action strength_score
│  │
│  ├─ HabitLogViewSet
│  │  ├─ POST /logs/batch (sync offline)
│  │  ├─ GET /logs
│  │  └─ @action strength_score
│  │
│  ├─ AnalyticsViewSet
│  │  ├─ GET /analytics/monthly
│  │  └─ GET /insights
│  │
│  └─ UserViewSet
│     ├─ GET /users/me
│     ├─ PUT /users/me
│     └─ DELETE /users/me (GDPR)

┌─ SERIALIZERS (Validation & Transformation)
│  ├─ HabitSerializer
│  │  ├─ validate_name() → 3-100 chars
│  │  ├─ validate_category() → enum
│  │  └─ validate_frequency() → enum
│  │
│  ├─ HabitLogSerializer
│  │  ├─ validate_status() → enum
│  │  ├─ validate_date() → not future
│  │  └─ auto-set logged_at
│  │
│  └─ UserSerializer
│     └─ read_only fields (id, created_at)

┌─ BUSINESS LOGIC (Services)
│  ├─ HabitService
│  │  ├─ create_habit(user, data)
│  │  ├─ archive_habit(habit)
│  │  └─ get_user_habits(user)
│  │
│  ├─ LogService
│  │  ├─ log_habit(habit, date, status)
│  │  ├─ batch_sync(user, logs)
│  │  └─ get_strength_score(habit, days)
│  │
│  ├─ OAuthService
│  │  ├─ verify_google_token(id_token)
│  │  ├─ get_user_info(idinfo)
│  │  └─ create_or_update_user(idinfo)
│  │
│  └─ AnalyticsService
│     ├─ calculate_strength_score(habit)
│     ├─ get_monthly_stats(user, month)
│     └─ generate_insights(user)

┌─ MODELS (Database Layer)
│  ├─ CustomUser (extends Django User)
│  ├─ Habit
│  ├─ HabitLog
│  ├─ Chapter (monthly goals)
│  ├─ AuditLog (security)
│  └─ QuerySets (optimized queries)

┌─ CACHING & PERFORMANCE
│  ├─ Redis cache layer
│  ├─ Cache strength scores (1 hour)
│  ├─ Cache user habits (15 min)
│  └─ Cache-Control headers (frontend)

┌─ BACKGROUND TASKS (Celery optional)
│  ├─ send_notifications (task)
│  ├─ calculate_daily_insights (daily)
│  ├─ clean_expired_tokens (hourly)
│  └─ export_user_data (on-demand)

┌─ LOGGING & MONITORING
│  ├─ AuditLog table (all writes)
│  ├─ Logger (Django logging)
│  ├─ Sentry (error tracking)
│  └─ Metrics (performance)

┌─ ERROR HANDLING
│  ├─ Custom exceptions
│  ├─ DRF exception handler
│  ├─ Validation errors (400)
│  ├─ Permission errors (403)
│  ├─ Not found errors (404)
│  └─ Server errors (500 → Sentry)
```

---

## 4. DATABASE ARCHITECTURE (PostgreSQL)

```
┌──────────────────────────────────────────────────────────────────┐
│                    PostgreSQL 15+                                 │
│                   (AWS RDS Multi-AZ)                              │
└──────────────────────────────────────────────────────────────────┘

┌─ TABLES & RELATIONSHIPS
│
│  auth_user (Users)
│  ├─ id (UUID, PK)
│  ├─ email (VARCHAR, UNIQUE)
│  ├─ password_hash (VARCHAR, null for OAuth)
│  ├─ google_id (VARCHAR, UNIQUE, null)
│  ├─ timezone (VARCHAR)
│  ├─ created_at (TIMESTAMP)
│  └─ Indexes: (email), (google_id)
│
│  habits_habit (Habits)
│  ├─ id (UUID, PK)
│  ├─ user_id (FK → auth_user, CASCADE)
│  ├─ name (VARCHAR, 100)
│  ├─ category (VARCHAR, enum)
│  ├─ frequency (VARCHAR, enum)
│  ├─ description (TEXT)
│  ├─ is_active (BOOLEAN)
│  ├─ created_at (TIMESTAMP)
│  ├─ UNIQUE(user_id, name)
│  └─ Indexes: (user_id, is_active), (user_id, created_at)
│
│  habits_habitlog (Logs)
│  ├─ id (UUID, PK)
│  ├─ habit_id (FK → habits_habit, CASCADE)
│  ├─ date (DATE)
│  ├─ status (VARCHAR, enum: COMPLETED|SKIPPED|PARTIAL)
│  ├─ value (INT, nullable)
│  ├─ notes (TEXT, encrypted)
│  ├─ logged_at (TIMESTAMP)
│  ├─ UNIQUE(habit_id, date)
│  └─ Indexes: (habit_id, date), (habit_id, status)
│
│  habits_chapter (Monthly Goals)
│  ├─ id (UUID, PK)
│  ├─ user_id (FK → auth_user, CASCADE)
│  ├─ month (VARCHAR, "2026-02")
│  ├─ title (VARCHAR)
│  ├─ status (VARCHAR, enum)
│  ├─ UNIQUE(user_id, month)
│  └─ Indexes: (user_id, month)
│
│  habits_chapter_habits (M2M)
│  ├─ chapter_id (FK → chapter)
│  ├─ habit_id (FK → habit)
│  └─ PK: (chapter_id, habit_id)
│
│  analytics_auditlog (Audit Trail)
│  ├─ id (UUID, PK)
│  ├─ user_id (FK → auth_user, CASCADE)
│  ├─ action (VARCHAR, enum)
│  ├─ resource_type (VARCHAR)
│  ├─ details (JSONB)
│  ├─ ip_address (INET)
│  ├─ timestamp (TIMESTAMP)
│  └─ Indexes: (user_id, timestamp), (action, timestamp)

┌─ CONSTRAINTS & INTEGRITY
│  ├─ Foreign key constraints (referential integrity)
│  ├─ Unique constraints (prevent duplicates)
│  ├─ NOT NULL constraints (required fields)
│  ├─ Check constraints (value ranges)
│  └─ Cascade deletes (clean up related data)

┌─ PERFORMANCE OPTIMIZATION
│  ├─ Indexes on frequently queried columns
│  ├─ Partial indexes (WHERE is_active = true)
│  ├─ Composite indexes (user_id, date)
│  ├─ Connection pooling (pgBouncer)
│  ├─ Query optimization (EXPLAIN ANALYZE)
│  └─ Vacuum & analyze (automated)

┌─ BACKUP & RECOVERY
│  ├─ Automated daily snapshots (RDS)
│  ├─ Point-in-time recovery (PITR) ← 7 days
│  ├─ Cross-region replication
│  ├─ 30-day backup retention
│  ├─ 1-hour RPO (Recovery Point Objective)
│  └─ 15-min RTO (Recovery Time Objective)

┌─ SECURITY
│  ├─ Row-level security (users see only own data)
│  ├─ Encryption at-rest (AWS RDS encryption)
│  ├─ Encryption in-transit (TLS connections)
│  ├─ Strong passwords (enforced)
│  └─ Minimal privileges (read-only replicas)
```

---

## 5. SECURITY ARCHITECTURE (6 Layers)

```
┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 1: NETWORK                              │
│  ├─ HTTPS/TLS 1.3 (all communication)                            │
│  ├─ Certificate from trusted CA                                  │
│  ├─ Perfect forward secrecy (ECDHE)                              │
│  └─ Certificate pinning (mobile apps)                            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    LAYER 2: API GATEWAY                           │
│  ├─ AWS ALB / Cloudflare WAF                                     │
│  ├─ DDoS protection (Cloudflare)                                 │
│  ├─ Rate limiting (100 req/min per user)                         │
│  ├─ CORS validation (whitelist origins)                          │
│  └─ Request filtering (block suspicious)                         │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                  LAYER 3: AUTHENTICATION                          │
│  ├─ OAuth 2.0 (Google Sign-In)                                   │
│  ├─ JWT tokens (RS256 signature)                                 │
│  ├─ Token expiration (15 min access, 7 day refresh)              │
│  ├─ Token rotation (refresh token becomes new)                   │
│  └─ Secure storage (HttpOnly cookies)                            │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                  LAYER 4: AUTHORIZATION                           │
│  ├─ User isolation (row-level security)                          │
│  ├─ Permission checks (IsAuthenticated, IsOwner)                 │
│  ├─ Resource ownership verification                              │
│  └─ Audit logging (all actions tracked)                          │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                   LAYER 5: INPUT VALIDATION                       │
│  ├─ Serializer validation (type checking)                        │
│  ├─ SQL injection prevention (ORM parameterization)              │
│  ├─ XSS prevention (React auto-escape + CSP headers)             │
│  ├─ CSRF protection (tokens on state-changing requests)          │
│  └─ File upload scanning (if applicable)                         │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                   LAYER 6: DATA PROTECTION                        │
│  ├─ Encryption at-rest (AWS RDS encryption)                      │
│  ├─ Encryption in-transit (TLS 1.3)                              │
│  ├─ Password hashing (bcrypt)                                    │
│  ├─ Sensitive field encryption (notes, energy_level)             │
│  ├─ Audit logging (who did what, when)                           │
│  └─ GDPR compliance (data deletion, export)                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6. DEPLOYMENT ARCHITECTURE (AWS Production)

```
┌──────────────────────────────────────────────────────────────────┐
│                         INTERNET                                  │
└────────────────────────┬─────────────────────────────────────────┘
                         │
        ┌────────────────▼────────────────┐
        │   Cloudflare / AWS Route 53     │
        │   (DNS + DDoS protection)       │
        └────────────────┬────────────────┘
                         │
        ┌────────────────▼────────────────┐
        │   AWS Application Load Balancer  │
        │   (Multi-AZ, SSL termination)   │
        └────────┬───────────────┬────────┘
                 │               │
        ┌────────▼────┐   ┌──────▼────────┐
        │  Frontend    │   │    Backend    │
        │  (S3+CDN)    │   │  (EC2 x3)     │
        │              │   │  Auto-scaling │
        └──────────────┘   └───────┬───────┘
                                   │
                    ┌──────────────┼──────────────┐
                    │              │              │
            ┌───────▼────┐  ┌──────▼──┐  ┌──────▼──┐
            │ RDS PostgreSQL│ Redis  │ S3 Backup│
            │ Multi-AZ     │ Cache  │ Encrypted │
            │ Automated    │        │ Daily    │
            └──────────────┘ └────────┘ └─────────┘
```

---

## 7. DATA FLOW EXAMPLES

### Пример 1: User Login

```
1. User clicks "Sign in with Google"
   ↓
2. Frontend redirects to Google OAuth
   ↓
3. User authenticates with Google
   ↓
4. Google redirects with ID token
   ↓
5. Frontend: POST /api/v1/auth/google/callback { id_token }
   ↓
6. Backend:
   ├─ Verify ID token signature with Google
   ├─ Extract user info (email, name, picture)
   ├─ Look up user by google_id
   ├─ If not exists: create new user
   ├─ If exists: update last_login
   └─ Generate JWT tokens
   ↓
7. Backend returns:
   ├─ access token (15 min)
   ├─ refresh token (7 day, HttpOnly)
   └─ user info
   ↓
8. Frontend:
   ├─ Store access token in memory
   ├─ Store user in authStore
   └─ Redirect to /dashboard
```

### Пример 2: Log Habit Online

```
1. User clicks "Complete" on habit
   ↓
2. Frontend: POST /api/v1/logs/batch
   {
     "logs": [
       { "habit_id": "xxx", "date": "2026-02-20", "status": "COMPLETED" }
     ]
   }
   ↓
3. Backend:
   ├─ Verify JWT token
   ├─ Check user owns habit
   ├─ Validate date (not future)
   ├─ Insert/update HabitLog
   ├─ Log action to AuditLog
   └─ Return synced count
   ↓
4. Database:
   ├─ Insert into habits_habitlog
   ├─ Check unique(habit_id, date)
   ├─ Index query for strength score
   └─ Insert into analytics_auditlog
   ↓
5. Frontend:
   ├─ Update habitStore
   ├─ Recalculate strength score
   └─ Update UI
```

### Пример 3: Offline Logging + Sync

```
User offline:
1. User logs habit (no internet)
   ↓
2. Frontend stores in IndexedDB
   ├─ logs table: { habitId, date, status }
   ├─ syncQueue: { habitId, date, status, synced: false }
   └─ Update UI immediately

User comes online:
3. Service Worker detects connectivity
   ↓
4. Frontend: POST /api/v1/logs/batch
   {
     "logs": [
       { all offline logs here }
     ]
   }
   ↓
5. Backend processes batch sync
   ├─ Validate each log
   ├─ Insert all atomically
   ├─ Return synced count
   └─ Log to AuditLog
   ↓
6. Frontend:
   ├─ Mark syncQueue items as synced
   ├─ Clear offline queue
   └─ Confirm to user
```

---

## 8. TECHNOLOGY DECISIONS & RATIONALE

| Technology | Why | Alternative | Why Not |
|-----------|-----|-------------|---------|
| **React** | Large ecosystem, component reuse, job market | Vue | Less ecosystem, smaller community |
| **TypeScript** | Type safety, better DX, catch bugs early | JavaScript | Less safe, harder to maintain |
| **Zustand** | Simpler Redux, less boilerplate, performant | Redux | More complex for small apps |
| **Axios** | Interceptors, popular, good DX | Fetch API | No interceptors out of box |
| **TailwindCSS** | Utility-first, fast development, small bundle | Material-UI | Heavier, less customizable |
| **Django** | Batteries-included, security-first, mature | Flask | Requires more setup, less secure by default |
| **DRF** | Standard for Django APIs, great documentation | FastAPI | Overkill for this project, less mature |
| **PostgreSQL** | ACID, reliability, complex queries, scaling | MongoDB | Weaker consistency, less suitable for relational data |
| **JWT** | Stateless, scalable, industry standard | Sessions | Server-side state, doesn't scale well |
| **OAuth 2.0** | Delegates auth to trusted provider, user familiarity | Custom auth | More work, more bugs, less secure |

---

## 9. PERFORMANCE TARGETS

```
Metric                    Target      Acceptable
─────────────────────────────────────────────────
First Contentful Paint    < 1.5s      < 3s
Largest Contentful Paint  < 2.5s      < 4s
Cumulative Layout Shift   < 0.1       < 0.25
API Response Time         < 200ms     < 500ms
Database Query Time       < 50ms      < 150ms
Page Load (FCP)           < 1.5s      < 2.5s
Lighthouse Score          > 90        > 80
Time to First Byte (TTFB) < 600ms     < 1s

Scaling Targets:
  - Handle 1,000 concurrent users
  - Process 10,000 logs/day
  - 99.9% uptime SLA
  - <15 sec RTO (recovery time)
  - <1 hour RPO (recovery point)
```

---

**Архитектура полностью определена и готова к реализации!** ✅
