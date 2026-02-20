# 📚 API REFERENCE — Complete Endpoint Documentation

**Версия:** 3.0  
**Base URL:** `http://localhost:8000/api/v1`  
**Production:** `https://api.yourdomain.com/api/v1`

---

## AUTHENTICATION ENDPOINTS

### POST /auth/google/callback
**Google OAuth callback**
```json
Request:
{
  "id_token": "eyJhbGc..."
}

Response (200):
{
  "access": "eyJhbGc...",
  "refresh": "eyJhbGc...",
  "expires_in": 900,
  "user": {
    "id": "550e8400-e29b",
    "email": "user@example.com",
    "name": "John Doe",
    "picture": "https://..."
  }
}
```

### POST /auth/refresh
**Refresh access token**
```
Request: POST /api/v1/auth/refresh
Cookie: refresh=eyJhbGc...

Response (200):
{"access": "eyJhbGc..."}
```

---

## HABIT ENDPOINTS

### GET /habits
**List all habits**
```
Query: ?category=HEALTH&is_active=true&page=1&limit=20

Response (200):
{
  "count": 15,
  "next": "/api/v1/habits?page=2",
  "results": [
    {
      "id": "550e8400-e29b",
      "name": "Morning Exercise",
      "category": "HEALTH",
      "frequency": "DAILY",
      "is_active": true,
      "created_at": "2026-02-20T10:00:00Z"
    }
  ]
}
```

### POST /habits
**Create habit**
```json
Request:
{
  "name": "Morning Exercise",
  "category": "HEALTH",
  "frequency": "DAILY",
  "description": "30 minutes",
  "icon": "💪",
  "color": "#10B981"
}

Response (201): Created habit object
```

### PUT /habits/{id}
**Update habit**
```json
Request:
{
  "name": "Morning Workout",
  "description": "Updated description"
}

Response (200): Updated habit object
```

### DELETE /habits/{id}
**Archive habit (soft delete)**
```
Response (204): No content
```

---

## LOG ENDPOINTS

### POST /logs/batch
**Batch sync offline logs**
```json
Request:
{
  "logs": [
    {
      "habit_id": "550e8400-e29b",
      "date": "2026-02-20",
      "status": "COMPLETED",
      "value": 30,
      "notes": "30 minutes at gym"
    }
  ]
}

Response (200):
{
  "synced": 2,
  "failed": 0,
  "errors": []
}
```

### GET /logs
**Get logs for habit**
```
Query: ?habit_id=550e8400-e29b&from=2026-02-01&to=2026-02-28

Response (200): List of logs
```

---

## ANALYTICS ENDPOINTS

### GET /analytics/strength
**Get strength score**
```
Query: ?habit_id=550e8400-e29b&days=90

Response (200):
{
  "score": 75,
  "trend": "up",
  "completed": 68,
  "total": 90
}
```

### GET /analytics/monthly
**Get monthly statistics**
```
Query: ?month=2026-02

Response (200):
{
  "month": "2026-02",
  "total_habits": 5,
  "completion_rate": 0.75,
  "week_breakdown": [...],
  "category_progress": {...}
}
```

---

## USER ENDPOINTS

### GET /users/me
**Get current user**
```
Response (200): User object
```

### PUT /users/me
**Update user preferences**
```json
Request:
{
  "timezone": "America/New_York",
  "language": "en",
  "dark_mode": true
}

Response (200): Updated user object
```

### DELETE /users/me
**Delete account (GDPR)**
```json
Request:
{
  "password": "user_password"
}

Response (204): No content
```

---

## ERROR RESPONSES

```json
// 400 Bad Request
{
  "field": ["Error message"]
}

// 401 Unauthorized
{"detail": "Invalid token"}

// 403 Forbidden
{"detail": "Permission denied"}

// 404 Not Found
{"detail": "Resource not found"}

// 429 Too Many Requests
{"detail": "Rate limit exceeded"}

// 500 Server Error
{"detail": "Internal server error"}
```

---

## RATE LIMITS

```
Anonymous:  100 requests/hour
User:       1000 requests/hour
Auth:       10 requests/hour

Headers:
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1645084800
```

---

**API fully documented!** ✅
