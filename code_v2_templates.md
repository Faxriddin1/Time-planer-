# КОД & ШАБЛОНЫ V2.0: OFFLINE-FIRST + HEALTHY PSYCHOLOGY

**Версия:** 2.0  
**Ключевые изменения:**
- ✅ Offline-first архитектура (IndexedDB + Service Worker)
- ✅ Sync engine для батч-обновлений
- ✅ Strength score вместо streaks
- ✅ Forgiveness логика (пропуск не сбрасывает прогресс)
- ✅ Simplified API (большая логика на фронте)
- ✅ Zero onboarding (прямо в app)

---

## 1. FRONTEND: REACT + OFFLINE-FIRST

### 1.1 Service Worker (Offline + Sync)

```typescript
// src/serviceWorker.ts
import { precacheAndRoute } from 'workbox-precaching';
import { registerRoute } from 'workbox-routing';
import { CacheFirst, NetworkFirst } from 'workbox-strategies';

declare const self: ServiceWorkerGlobalScope;

// Precache static assets
precacheAndRoute(self.__WB_MANIFEST);

// Network-first for API calls (try online first, fallback to cache)
registerRoute(
  ({ url }) => url.pathname.startsWith('/api/'),
  new NetworkFirst({
    cacheName: 'api-cache',
    networkTimeoutSeconds: 3,
    plugins: []
  })
);

// Cache-first for images
registerRoute(
  ({ request }) => request.destination === 'image',
  new CacheFirst({
    cacheName: 'image-cache'
  })
);

// Sync in background when online
self.addEventListener('sync', (event) => {
  if (event.tag === 'sync-habit-logs') {
    event.waitUntil(syncHabitLogs());
  }
});

async function syncHabitLogs() {
  try {
    const db = await openDB('HabitTrackerDB');
    const logsToSync = await db.getAll('sync_queue');
    
    if (logsToSync.length === 0) return;

    // Batch send to server
    const response = await fetch('/api/v1/habits/logs/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        logs: logsToSync.map(log => ({
          habit_id: log.habit_id,
          date: log.date,
          status: log.status,
          value: log.value
        }))
      })
    });

    if (response.ok) {
      // Clear sync queue after successful sync
      const tx = db.transaction('sync_queue', 'readwrite');
      for (const log of logsToSync) {
        await tx.store.delete(log.id);
      }
      await tx.done;

      // Notify client of successful sync
      self.clients.matchAll().then(clients => {
        clients.forEach(client => {
          client.postMessage({
            type: 'SYNC_COMPLETE',
            count: logsToSync.length
          });
        });
      });
    }
  } catch (error) {
    console.error('Sync failed:', error);
    // Retry later
  }
}
```

### 1.2 IndexedDB Schema

```typescript
// src/db/schema.ts
import { DBSchema, openDB, IDBPDatabase } from 'idb';

interface HabitTrackerDB extends DBSchema {
  habits: {
    key: string;
    value: {
      id: string;
      user_id: string;
      name: string;
      category: string;
      frequency: 'DAILY' | 'WEEKLY' | 'MONTHLY';
      is_active: boolean;
      created_at: number;
    };
    indexes: { 'by-user': string; 'by-category': string };
  };
  habit_logs: {
    key: string;
    value: {
      id: string;
      habit_id: string;
      date: string; // YYYY-MM-DD
      status: 'COMPLETED' | 'SKIPPED' | 'PARTIAL';
      value?: number;
      energy_level?: number;
      logged_at: number;
    };
    indexes: { 'by-date': string; 'by-habit': string };
  };
  sync_queue: {
    key: string;
    value: {
      id: string;
      habit_id: string;
      date: string;
      status: string;
      value?: number;
      offline_synced: boolean;
      created_at: number;
    };
  };
  chapters: {
    key: string;
    value: {
      id: string;
      month: string; // 2026-02
      title: string;
      habits: string[];
      target_completion_rate: number;
      created_at: number;
    };
  };
}

export async function initDB(): Promise<IDBPDatabase<HabitTrackerDB>> {
  return openDB<HabitTrackerDB>('HabitTrackerDB', 1, {
    upgrade(db) {
      // Habits store
      if (!db.objectStoreNames.contains('habits')) {
        const habitStore = db.createObjectStore('habits', { keyPath: 'id' });
        habitStore.createIndex('by-user', 'user_id');
        habitStore.createIndex('by-category', 'category');
      }

      // Habit logs store
      if (!db.objectStoreNames.contains('habit_logs')) {
        const logStore = db.createObjectStore('habit_logs', { keyPath: 'id' });
        logStore.createIndex('by-date', 'date');
        logStore.createIndex('by-habit', 'habit_id');
      }

      // Sync queue store (для офлайн логирования)
      if (!db.objectStoreNames.contains('sync_queue')) {
        db.createObjectStore('sync_queue', { keyPath: 'id' });
      }

      // Chapters store
      if (!db.objectStoreNames.contains('chapters')) {
        db.createObjectStore('chapters', { keyPath: 'id' });
      }
    }
  });
}
```

### 1.3 Strength Score Calculation (Offline)

```typescript
// src/services/strengthScore.ts
/**
 * STRENGTH SCORE: 0-100
 * 
 * Не как streaks (бесконечные / сбрасываются),
 * а как rolling 90-day consistency metric.
 * 
 * Пропуск 1 дня = small dip
 * Пропуск 3+ дней = larger dip
 * Но НИКОГДА не сбрасывается на 0
 */

interface LogData {
  date: string;
  status: 'COMPLETED' | 'SKIPPED' | 'PARTIAL';
}

export function calculateStrengthScore(
  habitLogs: LogData[],
  days: number = 90
): number {
  if (habitLogs.length === 0) return 50; // New habit

  // Sort by date descending (most recent first)
  const sorted = habitLogs
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
    .slice(0, days);

  if (sorted.length === 0) return 50;

  // Calculate completion percentage
  const completed = sorted.filter(l => l.status === 'COMPLETED').length;
  const partial = sorted.filter(l => l.status === 'PARTIAL').length;
  
  // PARTIAL counts as 0.5
  const weightedScore = (completed + partial * 0.5) / sorted.length;

  // Weight recent days higher (last 7 days are 2x important)
  const recentWeight = 2;
  const recentDays = sorted.slice(0, 7);
  const recentCompletion = recentDays.filter(l => l.status !== 'SKIPPED').length / 7;

  // Combine: 70% overall + 30% recent
  const score = weightedScore * 0.7 + recentCompletion * 0.3;

  // Map 0-1 range to 0-100, but floor at 20 (never < 20)
  return Math.max(20, Math.round(score * 100));
}

// FORGIVENESS LOGIC
export function canLogHabitToday(lastLog?: LogData): boolean {
  if (!lastLog) return true;

  const daysSinceLastLog = Math.floor(
    (new Date().getTime() - new Date(lastLog.date).getTime()) / (1000 * 60 * 60 * 24)
  );

  // Юзер может залогировать до 3 дней назад
  // Это "forgiveness window" — позволяет вернуться без сброса
  return daysSinceLastLog <= 3;
}

export function getForgivenessMessage(lastLog?: LogData): string {
  if (!lastLog) return "Let's start! Log today's completion.";

  const daysSince = Math.floor(
    (new Date().getTime() - new Date(lastLog.date).getTime()) / (1000 * 60 * 60 * 24)
  );

  if (daysSince === 0) return "Great! Already logged today.";
  if (daysSince === 1) return "Yesterday was great. Keep it up!";
  if (daysSince === 2) return "You missed yesterday. No worries, let's get back on track.";
  if (daysSince === 3) return "3 days without logging. But it's never too late to restart!";
  
  return "Time to get back on track. Your strength will rebound quickly!";
}
```

### 1.4 Main Component with Offline Sync

```typescript
// src/components/HabitTracker.tsx
import React, { useEffect, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { initDB } from '../db/schema';
import { logHabitAction, syncLogsAction } from '../store/habitSlice';

const HabitTracker: React.FC = () => {
  const dispatch = useDispatch();
  const habits = useSelector((state) => state.habits.items);
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [syncStatus, setSyncStatus] = useState<'idle' | 'syncing'>('idle');

  // Initialize offline DB on mount
  useEffect(() => {
    initDB().then(() => {
      console.log('✅ Offline DB initialized');
    });
  }, []);

  // Listen for online/offline status
  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      setSyncStatus('syncing');
      // Trigger background sync
      if ('serviceWorker' in navigator && 'SyncManager' in window) {
        navigator.serviceWorker.ready.then((reg) => {
          reg.sync.register('sync-habit-logs');
        });
      }
      // Fallback: sync immediately
      dispatch(syncLogsAction()).finally(() => setSyncStatus('idle'));
    };

    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [dispatch]);

  // Listen for sync messages from Service Worker
  useEffect(() => {
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.addEventListener('message', (event) => {
        if (event.data.type === 'SYNC_COMPLETE') {
          console.log(`✅ Synced ${event.data.count} habit logs`);
          setSyncStatus('idle');
        }
      });
    }
  }, []);

  return (
    <div className="habit-tracker">
      <header className="flex justify-between items-center mb-6">
        <h1>Habit Tracker</h1>
        <div className="status-indicator">
          {isOnline ? (
            <span className="text-green-500">🟢 Online</span>
          ) : (
            <span className="text-yellow-500">🟡 Offline</span>
          )}
          {syncStatus === 'syncing' && (
            <span className="ml-2 text-blue-500">Syncing...</span>
          )}
        </div>
      </header>

      <div className="habits-list">
        {habits.map((habit) => (
          <HabitCard key={habit.id} habit={habit} onLog={handleLog} />
        ))}
      </div>
    </div>
  );

  async function handleLog(
    habitId: string,
    date: string,
    status: 'COMPLETED' | 'SKIPPED' | 'PARTIAL',
    value?: number
  ) {
    // Log locally to IndexedDB first
    const db = await initDB();
    const logId = `${habitId}-${date}`;
    
    await db.put('habit_logs', {
      id: logId,
      habit_id: habitId,
      date,
      status,
      value,
      logged_at: Date.now()
    });

    // Add to sync queue
    await db.put('sync_queue', {
      id: logId,
      habit_id: habitId,
      date,
      status,
      value,
      offline_synced: false,
      created_at: Date.now()
    });

    // Update Redux for UI
    dispatch(logHabitAction({ habitId, date, status, value }));

    // If online, sync immediately
    if (isOnline) {
      dispatch(syncLogsAction());
    } else {
      // Queue for background sync when online
      if ('serviceWorker' in navigator && 'SyncManager' in window) {
        navigator.serviceWorker.ready.then((reg) => {
          reg.sync.register('sync-habit-logs');
        });
      }
    }
  }
};

export default HabitTracker;
```

### 1.5 Healthy Notifications (Affirmations)

```typescript
// src/services/notifications.ts
/**
 * NOTIFICATION STRATEGY:
 * - Max 2 notifications/день (утро, вечер)
 * - Positive tone only
 * - Never shame-based or streak-focused
 */

interface NotificationParams {
  completionRate: number;
  strengthScore: number;
  daysSinceLastLog: number;
  currentStreak?: number;
}

export function getMotivationalMessage(params: NotificationParams): string {
  const { completionRate, strengthScore, daysSinceLastLog } = params;

  // Morning notification (before logging)
  if (new Date().getHours() < 12) {
    if (completionRate > 0.8) {
      return "You're crushing it! Let's keep the momentum. 💪";
    } else if (completionRate > 0.6) {
      return "You're on track! One more day to keep going. 🌟";
    } else {
      return "Fresh start today. Let's make it count! 🚀";
    }
  }

  // Evening notification (after logging)
  if (daysSinceLastLog === 0) {
    return `Amazing! You're ${strengthScore}% consistent this month. 🎯`;
  } else if (daysSinceLastLog === 1) {
    return "Let's complete today's habits and keep the flow! 🌊";
  } else {
    return "Welcome back! Your habits missed you. 👋";
  }
}

export function scheduleNotifications() {
  // Morning: 9 AM
  scheduleAt(9, () => {
    const msg = getMotivationalMessage({
      completionRate: 0.7,
      strengthScore: 75,
      daysSinceLastLog: 0
    });
    sendNotification('Good morning!', msg);
  });

  // Evening: 8 PM (optional, customizable)
  scheduleAt(20, () => {
    const msg = "Did you complete today's habits?";
    sendNotification('Evening check-in', msg);
  });
}

function scheduleAt(hour: number, callback: () => void) {
  const now = new Date();
  const target = new Date();
  target.setHours(hour, 0, 0, 0);

  // If time has passed today, schedule for tomorrow
  if (now > target) {
    target.setDate(target.getDate() + 1);
  }

  const delay = target.getTime() - now.getTime();
  setTimeout(callback, delay);
}

function sendNotification(title: string, body: string) {
  if ('Notification' in window && Notification.permission === 'granted') {
    new Notification(title, { body, icon: '/icon-192.png' });
  }
}
```

---

## 2. BACKEND: SIMPLIFIED EXPRESSAPI

### 2.1 API Routes (V2.0 - упрощен)

```typescript
// src/routes/habits.ts
import { Router } from 'express';
import { auth } from '../middleware/auth';
import HabitService from '../services/HabitService';

const router = Router();
router.use(auth);

// Create habit
router.post('/', async (req, res) => {
  const { name, category, frequency, description, difficulty_level } = req.body;
  
  try {
    const habit = await HabitService.create({
      user_id: req.user.id,
      name,
      category,
      frequency,
      description,
      difficulty_level,
      is_active: true
    });
    res.status(201).json(habit);
  } catch (error) {
    res.status(400).json({ error: error.message });
  }
});

// Get all habits
router.get('/', async (req, res) => {
  const habits = await HabitService.getUserHabits(req.user.id);
  res.json(habits);
});

// Update habit
router.put('/:id', async (req, res) => {
  const habit = await HabitService.update(req.params.id, req.body);
  res.json(habit);
});

// Delete (archive) habit
router.delete('/:id', async (req, res) => {
  const habit = await HabitService.archive(req.params.id);
  res.json(habit);
});

// Batch sync logs (НОВОЕ в V2.0)
router.post('/logs/batch', async (req, res) => {
  const { logs } = req.body;

  try {
    const savedLogs = await Promise.all(
      logs.map(log =>
        HabitService.logHabit({
          habit_id: log.habit_id,
          user_id: req.user.id,
          date: log.date,
          status: log.status,
          value: log.value
        })
      )
    );

    res.json({
      success: true,
      synced_count: savedLogs.length,
      timestamp: new Date()
    });
  } catch (error) {
    res.status(400).json({ error: error.message });
  }
});

// Get habit stats
router.get('/:id/stats', async (req, res) => {
  const { month } = req.query;
  const stats = await HabitService.getStats(req.params.id, month as string);
  res.json(stats);
});

export default router;
```

### 2.2 Batch Sync Service

```typescript
// src/services/SyncService.ts
import { prisma } from '../db/prisma';

export class SyncService {
  static async batchSyncLogs(userId: string, logs: any[]) {
    // Используем Prisma transaction для atomicity
    return await prisma.$transaction(
      logs.map(log =>
        prisma.habitLog.upsert({
          where: { habit_id_date: { habit_id: log.habit_id, date: log.date } },
          update: {
            status: log.status,
            value: log.value,
            updated_at: new Date()
          },
          create: {
            habit_id: log.habit_id,
            date: log.date,
            status: log.status,
            value: log.value,
            logged_at: new Date()
          }
        })
      )
    );
  }

  static async getStrengthScore(habitId: string, days: number = 90): Promise<number> {
    const logs = await prisma.habitLog.findMany({
      where: { habit_id: habitId },
      orderBy: { date: 'desc' },
      take: days
    });

    if (logs.length === 0) return 50;

    const completed = logs.filter(l => l.status === 'COMPLETED').length;
    const partial = logs.filter(l => l.status === 'PARTIAL').length;
    const score = ((completed + partial * 0.5) / logs.length) * 100;

    // Floor at 20 (never go to 0)
    return Math.max(20, Math.round(score));
  }
}
```

### 2.3 Prisma Schema (Simplified)

```prisma
// prisma/schema.prisma

datasource db {
  provider = "postgresql"
  url      = env("DATABASE_URL")
}

generator client {
  provider = "prisma-client-js"
}

model User {
  id        String   @id @default(uuid())
  email     String   @unique
  password  String
  timezone  String   @default("UTC")
  language  String   @default("en")
  
  habits    Habit[]
  chapters  Chapter[]
  
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt
}

model Habit {
  id        String   @id @default(uuid())
  userId    String
  user      User     @relation(fields: [userId], references: [id], onDelete: Cascade)
  
  name      String
  category  String   // ENUM-like: HEALTH, WORK, etc
  frequency String   // DAILY, WEEKLY, MONTHLY
  description String?
  difficulty Int?    // 1-3
  
  isNegativeHabit Boolean @default(false)
  triggerTime     String?
  triggerType     String?
  
  isActive  Boolean  @default(true)
  archivedAt DateTime?
  
  logs      HabitLog[]
  chapters  ChapterHabit[]
  
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt
  
  @@unique([userId, id])
}

model HabitLog {
  id        String   @id @default(uuid())
  habitId   String
  habit     Habit    @relation(fields: [habitId], references: [id], onDelete: Cascade)
  
  date      String   // YYYY-MM-DD
  status    String   // COMPLETED, SKIPPED, PARTIAL
  value     Int?
  energyLevel Int?   // 1-5
  notes     String?
  
  loggedAt  DateTime
  offlineSynced Boolean @default(false)
  
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt
  
  @@unique([habitId, date])
}

model Chapter {
  id        String   @id @default(uuid())
  userId    String
  user      User     @relation(fields: [userId], references: [id], onDelete: Cascade)
  
  month     String   // 2026-02
  title     String
  description String?
  targetCompletionRate Decimal @default(0.75)
  
  status    String   // ACTIVE, COMPLETED, ABANDONED
  completedAt DateTime?
  
  habits    ChapterHabit[]
  
  createdAt DateTime @default(now())
  updatedAt DateTime @updatedAt
  
  @@unique([userId, month])
}

model ChapterHabit {
  chapterId String
  chapter   Chapter @relation(fields: [chapterId], references: [id], onDelete: Cascade)
  
  habitId   String
  habit     Habit   @relation(fields: [habitId], references: [id], onDelete: Cascade)
  
  @@id([chapterId, habitId])
}

model SyncLog {
  id        String   @id @default(uuid())
  userId    String
  
  syncedAt  DateTime
  changeCount Int
  
  createdAt DateTime @default(now())
}
```

---

## 3. DOCKER SETUP (UNCHANGED)

```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: habits_user
      POSTGRES_PASSWORD: local_dev_password
      POSTGRES_DB: habit_tracker_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  backend:
    build: .
    environment:
      DATABASE_URL: postgresql://habits_user:local_dev_password@postgres:5432/habit_tracker_db
      NODE_ENV: development
    ports:
      - "5000:5000"
    depends_on:
      - postgres

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      REACT_APP_API_URL: http://localhost:5000
    depends_on:
      - backend

volumes:
  postgres_data:
```

---

## 4. ИТОГОВОЕ ИЗМЕНЕНИЕ: V1.0 → V2.0

| Компонент | V1.0 | V2.0 |
|-----------|------|------|
| **Offline support** | ❌ None | ✅ Full IndexedDB + Service Worker |
| **Logging flow** | Modal form | ✅ 1-tap (or 2 if details needed) |
| **Sync strategy** | Real-time API calls | ✅ Batch sync when online |
| **Strength metric** | Streaks (breaks) | ✅ Rolling 90-day score (never breaks) |
| **Notifications** | Shame-based | ✅ Affirmation-based |
| **API endpoints** | 20+ | ✅ 8 core (simplified) |
| **Complexity** | Medium | ✅ Low (lots on frontend) |
| **Reliability** | Depends on internet | ✅ Works without internet |

---

**V2.0 готов к разработке! 🚀**
