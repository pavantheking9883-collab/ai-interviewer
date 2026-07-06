# Scalability Architecture

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Phase:** 0+1 Hardening

---

## Scalability Goals

| Metric | MVP (Phase 20) | 6 Months | 12 Months |
|--------|----------------|----------|-----------|
| **Concurrent Users** | 100 | 1,000 | 10,000 |
| **Concurrent Sessions** | 50 | 500 | 5,000 |
| **Requests/Second** | 100 | 1,000 | 10,000 |
| **WebSocket Connections** | 100 | 1,000 | 10,000 |
| **Database Size** | 10 GB | 100 GB | 1 TB |
| **Audio Storage** | 50 GB | 500 GB | 5 TB |

---

## Architecture Layers

### 1. Load Balancer (AWS Application Load Balancer)

**Purpose:** Distribute traffic across multiple backend instances

**Configuration:**
- Health checks: `GET /v1/health/readiness` every 30s
- Deregistration delay: 30s (graceful shutdown)
- Connection draining: Enabled (60s timeout)
- Sticky sessions: Disabled (stateless API)
- WebSocket support: Enabled (upgrade to ws://)

**Scaling Triggers:**
- CPU >70% for 5 minutes → Scale up
- CPU <30% for 15 minutes → Scale down
- Active connections >5000 per instance → Scale up

```yaml
# ALB configuration (Terraform)
resource "aws_lb" "interview_platform" {
  name               = "interview-platform-alb"
  load_balancer_type = "application"
  subnets            = var.public_subnets
  security_groups    = [aws_security_group.alb.id]
  
  enable_deletion_protection = true
  enable_http2              = true
  enable_cross_zone_load_balancing = true
  
  tags = {
    Environment = "production"
  }
}

resource "aws_lb_target_group" "backend" {
  name     = "backend-tg"
  port     = 8000
  protocol = "HTTP"
  vpc_id   = var.vpc_id
  
  health_check {
    path                = "/v1/health/readiness"
    interval            = 30
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 2
    matcher             = "200"
  }
  
  deregistration_delay = 30
  
  stickiness {
    type    = "lb_cookie"
    enabled = false
  }
}
```

---

### 2. Application Layer (ECS Fargate)

**Purpose:** Run stateless backend containers with auto-scaling

**Container Specs:**
- CPU: 2 vCPU (4 vCPU for prod)
- Memory: 4 GB (8 GB for prod)
- Disk: Ephemeral (logs only)
- Network: awsvpc mode

**Auto-Scaling Configuration:**
```yaml
# ECS Service Auto Scaling
resource "aws_appautoscaling_target" "backend" {
  max_capacity       = 20   # Max containers
  min_capacity       = 2    # Min containers (HA)
  resource_id        = "service/interview-platform-prod/backend-service"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

# CPU-based scaling
resource "aws_appautoscaling_policy" "cpu_scaling" {
  name               = "cpu-autoscaling"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.backend.resource_id
  scalable_dimension = aws_appautoscaling_target.backend.scalable_dimension
  service_namespace  = aws_appautoscaling_target.backend.service_namespace
  
  target_tracking_scaling_policy_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
    target_value       = 70.0
    scale_in_cooldown  = 300   # 5 minutes
    scale_out_cooldown = 60    # 1 minute
  }
}

# Memory-based scaling
resource "aws_appautoscaling_policy" "memory_scaling" {
  name               = "memory-autoscaling"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.backend.resource_id
  scalable_dimension = aws_appautoscaling_target.backend.scalable_dimension
  service_namespace  = aws_appautoscaling_target.backend.service_namespace
  
  target_tracking_scaling_policy_configuration {
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageMemoryUtilization"
    }
    target_value       = 80.0
    scale_in_cooldown  = 300
    scale_out_cooldown = 60
  }
}

# Request-based scaling (custom metric)
resource "aws_appautoscaling_policy" "request_scaling" {
  name               = "request-count-autoscaling"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.backend.resource_id
  scalable_dimension = aws_appautoscaling_target.backend.scalable_dimension
  service_namespace  = aws_appautoscaling_target.backend.service_namespace
  
  target_tracking_scaling_policy_configuration {
    customized_metric_specification {
      metric_name = "RequestCountPerTarget"
      namespace   = "AWS/ApplicationELB"
      statistic   = "Sum"
    }
    target_value = 1000  # 1000 requests per target per minute
  }
}
```

**Scaling Behavior:**
| Current Load | Target Capacity | Scale Action | Duration |
|--------------|----------------|--------------|----------|
| 2 containers, CPU 40% | 2 | No action | Steady |
| 2 containers, CPU 75% | 3 | Scale out +1 | 1 minute |
| 3 containers, CPU 80% | 5 | Scale out +2 | 1 minute |
| 5 containers, CPU 25% | 4 | Scale in -1 | 5 minutes |

---

### 3. Database Layer (Amazon RDS PostgreSQL)

**Purpose:** Persistent data storage with read replicas

**Primary Instance:**
- Type: db.r6g.xlarge (4 vCPU, 32 GB RAM)
- Storage: 500 GB (auto-scaling to 2 TB)
- Multi-AZ: Enabled (automatic failover)
- Backup: Daily automated backups (7-day retention)

**Read Replicas:**
- Type: db.r6g.large (2 vCPU, 16 GB RAM)
- Count: 2 (cross-AZ for HA)
- Lag: <1 second target
- Use cases: Analytics queries, report generation

```yaml
resource "aws_db_instance" "primary" {
  identifier             = "interview-platform-prod"
  engine                 = "postgres"
  engine_version         = "15.4"
  instance_class         = "db.r6g.xlarge"
  allocated_storage      = 500
  max_allocated_storage  = 2000  # Auto-scaling
  storage_type           = "gp3"
  storage_encrypted      = true
  
  multi_az               = true
  publicly_accessible    = false
  
  backup_retention_period = 7
  backup_window          = "03:00-04:00"
  maintenance_window     = "Mon:04:00-Mon:05:00"
  
  performance_insights_enabled = true
  monitoring_interval          = 60
  
  tags = {
    Environment = "production"
  }
}

resource "aws_db_instance" "read_replica_1" {
  identifier             = "interview-platform-prod-replica-1"
  replicate_source_db    = aws_db_instance.primary.id
  instance_class         = "db.r6g.large"
  publicly_accessible    = false
  
  tags = {
    Environment = "production"
    Role        = "read-replica"
  }
}
```

**Connection Pooling (PgBouncer):**
```ini
# pgbouncer.ini
[databases]
interview_db = host=rds-endpoint port=5432 dbname=interview_db

[pgbouncer]
listen_addr = 0.0.0.0
listen_port = 6432
pool_mode = transaction
max_client_conn = 10000
default_pool_size = 25
reserve_pool_size = 5
reserve_pool_timeout = 3
```

**Read/Write Splitting:**
```python
# app/infrastructure/db/session.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Primary (write operations)
engine_primary = create_engine(
    settings.DATABASE_URL_PRIMARY,
    pool_size=25,
    max_overflow=10,
    pool_pre_ping=True
)

# Read replica (read-only queries)
engine_replica = create_engine(
    settings.DATABASE_URL_REPLICA,
    pool_size=50,
    max_overflow=20,
    pool_pre_ping=True
)

SessionPrimary = sessionmaker(bind=engine_primary)
SessionReplica = sessionmaker(bind=engine_replica)

def get_db_session(read_only: bool = False):
    if read_only:
        return SessionReplica()
    return SessionPrimary()
```

**Database Scaling Strategy:**
- **Vertical Scaling:** Upgrade instance type when CPU >80% consistently
- **Read Replicas:** Add replicas when read queries >5000/second
- **Sharding (future):** Shard by user_id when DB size >5 TB

---

### 4. Cache Layer (Amazon ElastiCache Redis)

**Purpose:** Session state, rate limiting, frequently accessed data

**Cluster Configuration:**
- Node Type: cache.r6g.large (2 vCPU, 13 GB RAM)
- Nodes: 3 (1 primary + 2 replicas)
- Multi-AZ: Enabled
- Automatic Failover: Enabled
- Cluster Mode: Enabled (for horizontal scaling)

```yaml
resource "aws_elasticache_replication_group" "redis" {
  replication_group_id       = "interview-platform-redis"
  replication_group_description = "Redis cluster for session state and caching"
  
  node_type                  = "cache.r6g.large"
  number_cache_clusters      = 3
  
  engine                     = "redis"
  engine_version             = "7.0"
  port                       = 6379
  
  automatic_failover_enabled = true
  multi_az_enabled          = true
  
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  
  snapshot_retention_limit   = 5
  snapshot_window           = "03:00-05:00"
  
  tags = {
    Environment = "production"
  }
}
```

**Caching Strategy:**
```python
# Cache patterns

# 1. Session state (TTL: 15 minutes)
await redis.setex(f"session:{session_id}", 900, json.dumps(session_data))

# 2. User profile (TTL: 1 hour)
await redis.setex(f"user:{user_id}", 3600, json.dumps(user_profile))

# 3. Question bank (TTL: 24 hours)
await redis.setex(f"questions:{interview_type}", 86400, json.dumps(questions))

# 4. Rate limit (TTL: 60 seconds)
await redis.setex(f"ratelimit:{user_id}", 60, str(request_count))

# 5. Circuit breaker state (TTL: 60 seconds)
await redis.setex(f"circuit:{provider}", 60, "open")
```

**Cache Eviction Policy:**
- LRU (Least Recently Used) for general cache
- TTL expiration for time-sensitive data
- Max memory: 10 GB (80% of available memory)

---

### 5. Message Queue (Amazon SQS + EventBridge)

**Purpose:** Asynchronous task processing (resume parsing, report generation, email notifications)

**Queue Configuration:**
```yaml
# SQS Queues

# 1. Resume Parsing Queue
resource "aws_sqs_queue" "resume_parsing" {
  name                      = "resume-parsing-queue"
  visibility_timeout_seconds = 300  # 5 minutes
  message_retention_seconds  = 86400  # 24 hours
  max_message_size          = 262144  # 256 KB
  receive_wait_time_seconds = 20      # Long polling
  
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.resume_parsing_dlq.arn
    maxReceiveCount     = 3
  })
}

# 2. Report Generation Queue
resource "aws_sqs_queue" "report_generation" {
  name                      = "report-generation-queue"
  visibility_timeout_seconds = 180  # 3 minutes
  message_retention_seconds  = 86400
  max_message_size          = 262144
  receive_wait_time_seconds = 20
  
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.report_generation_dlq.arn
    maxReceiveCount     = 3
  })
}

# 3. Email Notification Queue
resource "aws_sqs_queue" "email_notifications" {
  name                      = "email-notifications-queue"
  visibility_timeout_seconds = 60
  message_retention_seconds  = 86400
  max_message_size          = 262144
  receive_wait_time_seconds = 20
  
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.email_notifications_dlq.arn
    maxReceiveCount     = 5
  })
}
```

**Worker Auto-Scaling:**
```python
# Worker service (separate ECS service)
# Scales based on SQS ApproximateNumberOfMessagesVisible

resource "aws_appautoscaling_policy" "sqs_scaling" {
  name               = "sqs-message-count-autoscaling"
  policy_type        = "TargetTrackingScaling"
  resource_id        = "service/interview-platform-prod/worker-service"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
  
  target_tracking_scaling_policy_configuration {
    customized_metric_specification {
      metric_name = "ApproximateNumberOfMessagesVisible"
      namespace   = "AWS/SQS"
      statistic   = "Average"
      dimensions {
        name  = "QueueName"
        value = "resume-parsing-queue"
      }
    }
    target_value = 100  # Scale when >100 messages in queue
  }
}
```

---

### 6. Object Storage (Amazon S3)

**Purpose:** Audio recordings, resumes, generated reports

**Bucket Structure:**
```
s3://interview-platform-prod/
├── audio/
│   ├── sessions/{session_id}/
│   │   ├── user_audio_{turn_id}.pcm
│   │   └── ai_audio_{turn_id}.pcm
├── resumes/
│   ├── {user_id}/
│   │   └── {resume_id}.pdf
└── reports/
    ├── {session_id}/
    │   ├── report.pdf
    │   └── report.json
```

**Lifecycle Policies:**
```yaml
resource "aws_s3_bucket_lifecycle_configuration" "audio" {
  bucket = aws_s3_bucket.interview_platform.id
  
  rule {
    id     = "delete-audio-after-90-days"
    status = "Enabled"
    
    filter {
      prefix = "audio/"
    }
    
    expiration {
      days = 90
    }
  }
  
  rule {
    id     = "transition-reports-to-glacier"
    status = "Enabled"
    
    filter {
      prefix = "reports/"
    }
    
    transition {
      days          = 30
      storage_class = "GLACIER"
    }
    
    expiration {
      days = 365
    }
  }
}
```

**Access Patterns:**
- **Upload:** Direct from backend (signed URLs for client uploads in future)
- **Download:** CloudFront CDN with signed URLs
- **Compression:** Gzip for JSON reports, no compression for audio (already PCM)

---

### 7. CDN (Amazon CloudFront)

**Purpose:** Cache static assets, reduce latency for global users

**Configuration:**
```yaml
resource "aws_cloudfront_distribution" "main" {
  enabled         = true
  is_ipv6_enabled = true
  
  origin {
    domain_name = aws_s3_bucket.interview_platform.bucket_regional_domain_name
    origin_id   = "S3-interview-platform"
    
    s3_origin_config {
      origin_access_identity = aws_cloudfront_origin_access_identity.main.cloudfront_access_identity_path
    }
  }
  
  default_cache_behavior {
    allowed_methods  = ["GET", "HEAD", "OPTIONS"]
    cached_methods   = ["GET", "HEAD"]
    target_origin_id = "S3-interview-platform"
    
    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }
    
    viewer_protocol_policy = "redirect-to-https"
    min_ttl                = 0
    default_ttl            = 3600   # 1 hour
    max_ttl                = 86400  # 24 hours
    compress               = true
  }
  
  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
  
  viewer_certificate {
    acm_certificate_arn = var.acm_certificate_arn
    ssl_support_method  = "sni-only"
  }
}
```

---

## Horizontal Scaling Limits

| Component | Current Capacity | Bottleneck | Mitigation |
|-----------|------------------|------------|------------|
| **Application Containers** | 20 max | ECS service limit | Increase limit via AWS support |
| **Database Connections** | 5000 | RDS max_connections | Add read replicas, connection pooling |
| **Redis Connections** | 65,000 | Redis max clients | Cluster mode, add shards |
| **WebSocket Connections** | 10,000 per container | File descriptors | Increase ulimit, scale containers |
| **ALB Targets** | 1000 | ALB limit | Use NLB for higher scale |

---

## Cost Optimization

### 1. Reserved Instances

**Savings:** ~40% vs on-demand

```
# 1-year reserved instances for predictable baseline
- RDS: db.r6g.xlarge (primary) — $8,500/year
- ElastiCache: cache.r6g.large (3 nodes) — $4,200/year
- ECS Fargate: 2 vCPU, 4 GB baseline — Savings Plan
```

### 2. Auto-Scaling Policies

Scale down aggressively during off-peak hours:
```python
# Off-peak hours (midnight-6am UTC)
if hour_utc >= 0 and hour_utc < 6:
    min_capacity = 2  # Minimum for HA
else:
    min_capacity = 4  # Normal minimum
```

### 3. Spot Instances (for workers)

Use Spot instances for async workers (80% cost savings):
```yaml
resource "aws_ecs_capacity_provider" "spot" {
  name = "spot-capacity-provider"
  
  auto_scaling_group_provider {
    auto_scaling_group_arn = aws_autoscaling_group.workers_spot.arn
    
    managed_scaling {
      maximum_scaling_step_size = 10
      minimum_scaling_step_size = 1
      status                    = "ENABLED"
      target_capacity           = 100
    }
  }
}
```

---

## Disaster Recovery

### RTO/RPO Targets

| Scenario | RTO (Recovery Time Objective) | RPO (Recovery Point Objective) |
|----------|-------------------------------|--------------------------------|
| **Single AZ Failure** | <5 minutes (automatic failover) | 0 (Multi-AZ replication) |
| **Regional Failure** | <1 hour (manual failover) | <1 hour (cross-region backup) |
| **Data Corruption** | <4 hours (restore from backup) | <24 hours (daily backups) |

### Backup Strategy

```yaml
# Automated backups
RDS: Daily snapshots (7-day retention)
Redis: Daily snapshots (5-day retention)
S3: Versioning enabled + cross-region replication
```

### Failover Procedure

1. **Detect failure:** CloudWatch alarm triggers
2. **Failover RDS:** Automatic (Multi-AZ) or manual (promote read replica)
3. **Failover Redis:** Automatic (ElastiCache replication group)
4. **Failover ECS:** Automatic (tasks redistributed to healthy AZs)
5. **Update DNS:** Route 53 failover routing policy (if regional failure)

---

## Monitoring & Alerting

### Scaling Alerts

| Alert | Condition | Action |
|-------|-----------|--------|
| **High Container Count** | Running containers >15 | Investigate load, optimize |
| **Database CPU High** | RDS CPU >80% for 10 min | Consider upgrading instance |
| **Redis Memory High** | Redis memory >90% | Increase eviction, add nodes |
| **Queue Backlog** | SQS messages >1000 for 5 min | Scale workers |

---

*Scalability is not an afterthought. Design for 10x growth from day one.*
