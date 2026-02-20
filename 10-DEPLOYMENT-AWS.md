# ☁️ DEPLOYMENT — AWS Production Setup

**Версия:** 3.0  
**Для:** DevOps engineers

---

## 1. AWS ARCHITECTURE

```
CloudFlare (DNS + DDoS)
    ↓
AWS ALB (SSL termination)
    ├─ Frontend (S3 + CloudFront)
    └─ Backend (EC2 Auto-scaling)
         ├─ RDS PostgreSQL (Multi-AZ)
         ├─ ElastiCache Redis
         └─ ECS Celery (optional)

Monitoring:
  - CloudWatch (metrics, logs)
  - Sentry (error tracking)
  - AWS X-Ray (tracing)
```

## 2. INFRASTRUCTURE AS CODE (Terraform)

```hcl
# main.tf
provider "aws" {
  region = "us-east-1"
}

# VPC
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
}

# RDS PostgreSQL
resource "aws_rds_cluster" "main" {
  cluster_identifier      = "habit-tracker"
  engine                  = "aurora-postgresql"
  engine_version          = "15.2"
  database_name           = "habit_tracker_db"
  master_username         = "admin"
  master_password         = random_password.db_password.result
  backup_retention_period = 30
  preferred_backup_window = "03:00-04:00"
  enabled_cloudwatch_logs_exports = ["postgresql"]
  
  tags = {
    Name = "habit-tracker-db"
  }
}

# EC2 Auto-scaling
resource "aws_autoscaling_group" "backend" {
  name                = "habit-tracker-backend"
  vpc_zone_identifier = aws_subnet.private[*.id]
  target_group_arns   = [aws_lb_target_group.backend.arn]
  health_check_type   = "ELB"
  
  min_size         = 2
  max_size         = 6
  desired_capacity = 3
  
  launch_template {
    id      = aws_launch_template.backend.id
    version = "$Latest"
  }
}

# S3 for frontend
resource "aws_s3_bucket" "frontend" {
  bucket = "habit-tracker-frontend"
  
  tags = {
    Name = "habit-tracker-frontend"
  }
}

resource "aws_cloudfront_distribution" "frontend" {
  origin {
    domain_name = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id   = "S3"
  }
  
  enabled = true
  
  default_cache_behavior {
    allowed_methods = ["GET", "HEAD"]
    cached_methods  = ["GET", "HEAD"]
    
    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }
    
    viewer_protocol_policy = "redirect-to-https"
    min_ttl                = 0
    default_ttl            = 3600
    max_ttl                = 86400
    
    target_origin_id = "S3"
  }
  
  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
  
  viewer_certificate {
    cloudfront_default_certificate = true
  }
}
```

## 3. ENVIRONMENT VARIABLES

```bash
# Production .env
DEBUG=False
SECRET_KEY=<VERY_LONG_RANDOM_STRING>

DB_HOST=habit-tracker.*.rds.amazonaws.com
DB_NAME=habit_tracker_db
DB_USER=admin
DB_PASSWORD=<STRONG_PASSWORD>

ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
CORS_ALLOWED_ORIGINS=https://yourdomain.com

GOOGLE_OAUTH_CLIENT_ID=<PRODUCTION_CLIENT_ID>
GOOGLE_OAUTH_CLIENT_SECRET=<PRODUCTION_SECRET>

AWS_STORAGE_BUCKET_NAME=habit-tracker-media
AWS_S3_REGION_NAME=us-east-1
AWS_ACCESS_KEY_ID=<KEY>
AWS_SECRET_ACCESS_KEY=<SECRET>

SENTRY_DSN=https://...@sentry.io/...
```

## 4. DEPLOYMENT STEPS

```bash
# 1. Build Docker images
docker build -t habit-tracker-backend:latest ./backend
docker build -t habit-tracker-frontend:latest ./frontend

# 2. Push to ECR
aws ecr get-login-password | docker login --username AWS --password-stdin 123456789.dkr.ecr.us-east-1.amazonaws.com
docker tag habit-tracker-backend:latest 123456789.dkr.ecr.us-east-1.amazonaws.com/habit-tracker:latest
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/habit-tracker:latest

# 3. Deploy with Terraform
terraform apply

# 4. Run migrations
ECS_TASK_DEFINITION=habit-tracker-backend
aws ecs run-task \
  --cluster habit-tracker \
  --task-definition $ECS_TASK_DEFINITION \
  --overrides '{"containerOverrides":[{"name":"backend","command":["python","manage.py","migrate"]}]}'

# 5. Update service
aws ecs update-service \
  --cluster habit-tracker \
  --service backend \
  --force-new-deployment

# 6. Monitor
aws cloudwatch get-metric-statistics \
  --namespace AWS/ELB \
  --metric-name TargetResponseTime \
  --start-time 2026-02-20T00:00:00Z \
  --end-time 2026-02-21T00:00:00Z \
  --period 300 \
  --statistics Average
```

---

**AWS deployment ready!** ✅
