# 🗄️ DATABASE — PostgreSQL 15+ Comprehensive Guide

**Версия:** 3.0  
**Для:** All developers  

---

## 1. SCHEMA & DDL

```sql
-- Users table
CREATE TABLE auth_user (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255),
    google_id VARCHAR(255) UNIQUE,
    timezone VARCHAR(50) DEFAULT 'UTC',
    first_name VARCHAR(150),
    last_name VARCHAR(150),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_login TIMESTAMP
);

-- Habits table
CREATE TABLE habits_habit (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(20) NOT NULL,
    frequency VARCHAR(10) NOT NULL,
    description TEXT,
    icon VARCHAR(10),
    color VARCHAR(7) DEFAULT '#4F46E5',
    difficulty_level INT DEFAULT 2,
    is_negative_habit BOOLEAN DEFAULT FALSE,
    trigger_time TIME,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    archived_at TIMESTAMP,
    UNIQUE(user_id, name)
);

-- Habit logs table
CREATE TABLE habits_habitlog (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    habit_id UUID NOT NULL REFERENCES habits_habit(id) ON DELETE CASCADE,
    date DATE NOT NULL,
    status VARCHAR(10) NOT NULL,
    value INT,
    energy_level INT,
    notes TEXT,
    logged_at TIMESTAMP DEFAULT NOW(),
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(habit_id, date)
);

-- Chapters (monthly goals)
CREATE TABLE habits_chapter (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    month VARCHAR(7) NOT NULL,
    title VARCHAR(200),
    status VARCHAR(20) DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, month)
);

-- Audit log table
CREATE TABLE analytics_auditlog (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth_user(id) ON DELETE CASCADE,
    action VARCHAR(50) NOT NULL,
    resource_type VARCHAR(50),
    resource_id VARCHAR(36),
    status VARCHAR(20),
    details JSONB,
    ip_address INET,
    user_agent TEXT,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- Create indexes
CREATE INDEX idx_habits_user_active ON habits_habit(user_id, is_active);
CREATE INDEX idx_habitlog_habit_date ON habits_habitlog(habit_id, date);
CREATE INDEX idx_habitlog_habit_status ON habits_habitlog(habit_id, status);
CREATE INDEX idx_chapter_user_month ON habits_chapter(user_id, month);
CREATE INDEX idx_auditlog_user_timestamp ON analytics_auditlog(user_id, timestamp);
CREATE INDEX idx_auditlog_action ON analytics_auditlog(action, timestamp);
```

## 2. QUERY OPTIMIZATION

```sql
-- Get user's habits with latest log
SELECT h.*, MAX(hl.date) as latest_log
FROM habits_habit h
LEFT JOIN habits_habitlog hl ON h.id = hl.habit_id
WHERE h.user_id = $1 AND h.is_active = TRUE
GROUP BY h.id
ORDER BY h.created_at DESC;

-- Calculate strength score (rolling 90-day)
SELECT 
  h.id,
  ROUND(
    (CAST(SUM(CASE WHEN hl.status = 'COMPLETED' THEN 1 ELSE 0 END) 
           + SUM(CASE WHEN hl.status = 'PARTIAL' THEN 0.5 ELSE 0 END)
     AS DECIMAL) / COUNT(hl.id) * 100
  )::INT as strength_score
FROM habits_habit h
LEFT JOIN habits_habitlog hl ON h.id = hl.habit_id
WHERE h.id = $1 AND hl.date >= NOW()::DATE - INTERVAL '90 days'
GROUP BY h.id;

-- Get monthly completion rate
SELECT 
  DATE_TRUNC('month', hl.date) as month,
  COUNT(DISTINCT hl.habit_id) as total_habits,
  CAST(SUM(CASE WHEN hl.status = 'COMPLETED' THEN 1 ELSE 0 END) AS DECIMAL)
    / COUNT(*) * 100 as completion_rate
FROM habits_habitlog hl
WHERE hl.habit_id IN (
  SELECT id FROM habits_habit WHERE user_id = $1
)
GROUP BY DATE_TRUNC('month', hl.date)
ORDER BY month DESC;
```

## 3. BACKUPS & RECOVERY

```bash
# Manual backup
pg_dump -U habits_user -d habit_tracker_db > backup.sql

# Compressed backup
pg_dump -U habits_user -d habit_tracker_db | gzip > backup.sql.gz

# Restore
psql -U habits_user -d habit_tracker_db < backup.sql

# Point-in-time recovery (AWS RDS)
# 1. Create snapshot from specific time
# 2. Restore to new instance
# 3. Verify data
# 4. Promote to primary (if needed)

# Backup verification
psql -U habits_user -d habit_tracker_db -c "SELECT COUNT(*) FROM auth_user;"
```

## 4. CONNECTION POOLING (pgBouncer)

```ini
# pgbouncer.ini
[databases]
habit_tracker_db = host=localhost port=5432 dbname=habit_tracker_db

[pgbouncer]
logfile = /var/log/pgbouncer/pgbouncer.log
pidfile = /var/run/pgbouncer/pgbouncer.pid

pool_mode = transaction
max_client_conn = 1000
default_pool_size = 25
min_pool_size = 10
reserve_pool_size = 5
reserve_pool_timeout = 3
max_db_connections = 100
max_user_connections = 50

server_lifetime = 3600
server_idle_timeout = 600
```

## 5. MONITORING

```sql
-- Database size
SELECT datname, pg_size_pretty(pg_database_size(datname)) as size
FROM pg_database
WHERE datname = 'habit_tracker_db';

-- Table sizes
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename))
FROM pg_tables
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Active connections
SELECT datname, usename, count(*) as connections
FROM pg_stat_activity
GROUP BY datname, usename;

-- Cache hit ratio (should be > 99%)
SELECT 
  sum(heap_blks_read) as heap_read,
  sum(heap_blks_hit) as heap_hit,
  sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) as ratio
FROM pg_statio_user_tables;

-- Slow queries (> 1 second)
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
WHERE mean_time > 1000
ORDER BY mean_time DESC;
```

## 6. PERFORMANCE TUNING

```sql
-- postgresql.conf
shared_buffers = 256MB           # 25% of RAM
effective_cache_size = 1GB       # 75% of RAM
work_mem = 4MB                   # RAM / (max_connections * 2)
maintenance_work_mem = 64MB      # RAM / 16
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1           # For SSD
effective_io_concurrency = 200

-- Vacuum & Analyze
VACUUM ANALYZE;                  # After migrations
VACUUM (ANALYZE, VERBOSE);       # Detailed version

-- Monitor query plans
EXPLAIN ANALYZE
SELECT * FROM habits_habit WHERE user_id = $1 AND is_active = TRUE;
```

## 7. DISASTER RECOVERY PLAN

```
RPO (Recovery Point Objective): 1 hour
RTO (Recovery Time Objective): 15 minutes

Procedure:
1. Detect failure (CloudWatch alert)
2. Failover to standby (Multi-AZ)
3. Verify data integrity
4. Update DNS/connection strings
5. Monitor traffic
6. Investigate root cause
7. Plan incident post-mortem
```

## 8. GDPR DATA RETENTION

```python
# Delete old audit logs (keep 7 years for compliance)
DELETE FROM analytics_auditlog
WHERE timestamp < NOW() - INTERVAL '7 years';

# Archive old logs to S3
SELECT * INTO OUTFILE 's3://backup-bucket/logs-2023.sql'
FROM habits_habitlog
WHERE date < '2024-01-01';

# Verify deletion
SELECT COUNT(*) FROM analytics_auditlog
WHERE user_id = $1;  # Should be 0 after deletion
```

---

**Database fully optimized!** ✅
