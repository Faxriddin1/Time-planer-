# 🛠️ OPERATIONS & MONITORING — Production Operations Guide

**Версия:** 3.0  
**Для:** DevOps, SRE, Operations teams

---

## 1. MONITORING STACK

```yaml
# CloudWatch (AWS)
Metrics:
  - CPU usage (target: < 70%)
  - Memory usage (target: < 80%)
  - Disk usage (target: < 85%)
  - Network I/O
  - RDS connections
  - API response time (target: < 200ms p95)
  - Error rate (target: < 0.1%)

Logs:
  - /var/log/app.log
  - Django application logs
  - Nginx access/error logs
  - PostgreSQL logs

Alarms:
  - High CPU (> 80% for 5 min)
  - High memory (> 90%)
  - Database connectivity issues
  - API error rate > 1%
  - RTO target violations

# Sentry (Error Tracking)
- Error aggregation
- Stack traces
- Session replay (optional)
- Release tracking
- Performance monitoring

# Grafana (Dashboards)
- Real-time metrics
- Historical trends
- Custom visualizations
- Alert integration
```

## 2. DAILY OPERATIONS

```bash
# Morning checks (before business hours)
1. Check system status
   - SSH to bastion: ssh -i key.pem ec2-user@bastion.amazonaws.com
   - Check EC2 instances: aws ec2 describe-instances
   - Check RDS: aws rds describe-db-instances
   - Check CloudWatch alarms: aws cloudwatch describe-alarms

2. Review overnight logs
   - Check Sentry for new errors
   - Review application logs in CloudWatch
   - Check error rate and latency trends

3. Database health
   - Check connection pool usage
   - Monitor slow queries
   - Verify backup completion

# Weekly checks
1. Review performance trends
2. Analyze usage patterns
3. Check capacity planning
4. Review security logs
5. Test disaster recovery procedures

# Monthly checks
1. Review cost optimization
2. Analyze infrastructure efficiency
3. Update runbooks if needed
4. Plan capacity for next quarter
5. Security audit
```

## 3. TROUBLESHOOTING GUIDE

```
Problem: High API latency
Solution:
  1. Check application logs for slow queries
  2. Check database connection pool
  3. Check CloudWatch metrics (CPU, memory, network)
  4. Check if data has grown significantly
  5. Run query optimization: ANALYZE;
  6. Scale horizontally if needed

Problem: Database connection errors
Solution:
  1. Check RDS status in AWS console
  2. Verify security groups allow inbound on port 5432
  3. Check connection pool limits
  4. Restart pgBouncer if needed
  5. Check for long-running queries: SELECT * FROM pg_stat_activity;

Problem: Memory leak in application
Solution:
  1. Check CloudWatch memory graph
  2. Review recent code changes
  3. Check for unbounded loops or caches
  4. Profile with memory profiler
  5. Restart affected service if critical

Problem: High error rate
Solution:
  1. Check Sentry for error patterns
  2. Look at application logs
  3. Check external service dependencies
  4. Review recent deployments
  5. Rollback if recent deployment caused issue

Problem: Database disk full
Solution:
  1. Check disk usage: SELECT pg_size_pretty(pg_database_size('habit_tracker_db'));
  2. Archive old logs: DELETE FROM analytics_auditlog WHERE timestamp < NOW() - INTERVAL '1 year';
  3. VACUUM FULL; to reclaim space
  4. Upgrade storage if permanent issue
```

## 4. BACKUP & RECOVERY PROCEDURES

```bash
# Automated backups (RDS)
- Enabled: Yes
- Retention: 30 days
- Backup window: 03:00-04:00 UTC
- Multi-AZ: Enabled

# Manual backup before major changes
aws rds create-db-snapshot \
  --db-instance-identifier habit-tracker \
  --db-snapshot-identifier habit-tracker-$(date +%Y%m%d-%H%M%S)

# Point-in-time recovery
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier habit-tracker \
  --target-db-instance-identifier habit-tracker-restored \
  --restore-time 2026-02-20T10:00:00Z

# Verify recovery
aws rds describe-db-instances --db-instance-identifier habit-tracker-restored

# Promote if successful
# 1. Update DNS/connection strings
# 2. Test application
# 3. Delete old instance

# Backup verification
1. Monthly test restore to staging
2. Verify data integrity
3. Test application startup
4. Document findings
```

## 5. SCALING PROCEDURES

```
Horizontal Scaling (more servers):
1. Monitor demand trends
2. Set up auto-scaling group
3. Define scaling policies:
   - Scale up if CPU > 70% for 5 minutes
   - Scale down if CPU < 30% for 15 minutes
4. Test scaling with load testing
5. Monitor metrics during peak hours

Vertical Scaling (bigger servers):
1. Schedule during off-peak hours
2. Backup database
3. Upgrade instance type
4. Verify performance
5. Monitor for 24 hours

Database Scaling:
1. Read replicas for read-heavy workloads
2. Connection pooling (pgBouncer)
3. Caching layer (Redis)
4. Query optimization
5. Archive old data
```

## 6. INCIDENT RESPONSE

```
During outage:
1. Identify and communicate
   - Alert on-call engineer
   - Post to status page
   - Notify stakeholders

2. Assess impact
   - Which services affected?
   - How many users impacted?
   - Business impact?

3. Mitigate
   - Try quick fix if safe
   - Or execute rollback
   - Or failover to standby

4. Investigate
   - Gather logs and metrics
   - Identify root cause
   - Document findings

Post-incident:
1. Incident report (within 24h)
2. Root cause analysis (RCA)
3. Action items for prevention
4. Share learnings with team
5. Update runbooks

SLA targets:
- P1 (Critical): 15 min response, 1h resolution
- P2 (High): 1h response, 4h resolution  
- P3 (Medium): 4h response, 1 day resolution
- P4 (Low): 1 day response, 1 week resolution
```

## 7. SECURITY OPERATIONS

```
Weekly:
- Review IAM permissions
- Check for unusual API activity
- Review CloudTrail logs
- Check certificate expiration dates

Monthly:
- Security audit logs
- Review access controls
- Test password reset procedures
- Verify encryption

Quarterly:
- Penetration testing
- Security awareness training
- Update security policies
- Review compliance status

Immediately:
- Suspected data breach
  1. Isolate affected systems
  2. Preserve evidence
  3. Notify legal/compliance
  4. Communicate to users (72h window)
  5. Fix vulnerability
```

## 8. PERFORMANCE OPTIMIZATION

```sql
-- Slow query analysis
SELECT query, calls, total_time, mean_time
FROM pg_stat_statements
WHERE mean_time > 1000
ORDER BY mean_time DESC
LIMIT 10;

-- Index usage analysis
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
ORDER BY idx_scan DESC;

-- Cache hit ratio
SELECT 
  sum(heap_blks_hit)::float / (sum(heap_blks_hit) + sum(heap_blks_read)) as ratio
FROM pg_statio_user_tables;

-- Connection analysis
SELECT datname, usename, count(*)
FROM pg_stat_activity
GROUP BY datname, usename;
```

## 9. RUNBOOK TEMPLATES

```
Service: Django Backend
Status: Critical
Owners: Backend team

Health checks:
- HTTP GET /health/
- Response: { "status": "ok" }
- Database connectivity
- Redis connectivity

Common issues:
1. High latency → See "Troubleshooting: High API latency"
2. Error 500 → Check Sentry and application logs
3. Database down → Check RDS in AWS console

Escalation:
- P1: On-call engineer → Tech lead
- P2: On-call engineer → Manager
- P3: Team during business hours
```

---

**Operations fully documented!** ✅
