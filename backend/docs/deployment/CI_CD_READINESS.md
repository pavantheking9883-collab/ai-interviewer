# CI/CD Readiness

**AI Interview Platform — Backend**  
**Version:** 1.0.0 | **Status:** Designed | **Phase:** 0+1 Hardening

---

## CI/CD Pipeline Overview

```
┌─────────────┐     ┌──────────┐     ┌─────────┐     ┌─────────┐     ┌────────────┐
│   Commit    │────▶│   Build  │────▶│  Test   │────▶│  Stage  │────▶│ Production │
│  (GitHub)   │     │  (Docker)│     │  (PyTest)│    │ Deploy  │     │   Deploy   │
└─────────────┘     └──────────┘     └─────────┘     └─────────┘     └────────────┘
                          │                │                │                │
                          ▼                ▼                ▼                ▼
                    Lint & Format   Unit + Integration  Smoke Tests    Health Checks
                    Security Scan    Performance Tests   Load Tests      Monitoring
                    Dependency Check  Coverage Report    Rollback Ready   Alerts
```

---

## Pipeline Stages

### Stage 1: Code Quality & Security

**Triggered on:** Every push, every PR

**Duration:** ~2 minutes

```yaml
# .github/workflows/code-quality.yml
name: Code Quality

on: [push, pull_request]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements-dev.txt
      
      - name: Ruff (linting)
        run: ruff check app/ tests/
      
      - name: Black (formatting check)
        run: black --check app/ tests/
      
      - name: MyPy (type checking)
        run: mypy app/
      
      - name: Bandit (security issues)
        run: bandit -r app/ -f json -o bandit-report.json
      
      - name: Safety (dependency vulnerabilities)
        run: safety check --json
      
      - name: Architecture Validation
        run: python scripts/validate_architecture.py
      
      - name: Performance Budget Check
        run: python scripts/check_performance_budget.py
```

**Quality Gates:**
- Ruff: 0 errors
- Black: Code formatted
- MyPy: 0 type errors
- Bandit: 0 high/critical issues
- Safety: 0 known vulnerabilities
- Architecture score: ≥95/100
- Performance budget: Consistent

**Action on Failure:** Block PR merge

---

### Stage 2: Build

**Triggered on:** Stage 1 success

**Duration:** ~5 minutes

```yaml
# .github/workflows/build.yml
name: Build Docker Image

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v2
      
      - name: Build Docker image
        uses: docker/build-push-action@v4
        with:
          context: backend/
          file: backend/Dockerfile
          tags: interview-backend:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max
          outputs: type=docker,dest=/tmp/interview-backend.tar
      
      - name: Upload artifact
        uses: actions/upload-artifact@v3
        with:
          name: interview-backend-image
          path: /tmp/interview-backend.tar
      
      - name: Scan image with Trivy
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: interview-backend:${{ github.sha }}
          format: 'sarif'
          output: 'trivy-results.sarif'
      
      - name: Upload Trivy results to GitHub Security
        uses: github/codeql-action/upload-sarif@v2
        with:
          sarif_file: 'trivy-results.sarif'
```

**Quality Gates:**
- Docker build: Success
- Image size: <500MB (alert if >500MB)
- Trivy scan: 0 critical vulnerabilities

**Artifacts:**
- Docker image (tagged with commit SHA)
- Trivy security report

---

### Stage 3: Test

**Triggered on:** Stage 2 success

**Duration:** ~10 minutes

```yaml
# .github/workflows/test.yml
name: Test Suite

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: test_user
          POSTGRES_PASSWORD: test_password
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      redis:
        image: redis:7-alpine
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r requirements-dev.txt
      
      - name: Run unit tests
        run: |
          pytest tests/unit/ \
            --cov=app \
            --cov-report=xml \
            --cov-report=term \
            --junitxml=junit-unit.xml \
            -v
      
      - name: Run integration tests
        env:
          DATABASE_URL: postgresql://test_user:test_password@localhost:5432/test_db
          REDIS_URL: redis://localhost:6379/0
        run: |
          pytest tests/integration/ \
            --junitxml=junit-integration.xml \
            -v
      
      - name: Run performance tests
        run: |
          pytest tests/performance/ \
            --budget-enforcement \
            --junitxml=junit-performance.xml \
            -v
      
      - name: Upload coverage to Codecov
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          flags: unittests
          name: codecov-umbrella
      
      - name: Publish test results
        uses: EnricoMi/publish-unit-test-result-action@v2
        if: always()
        with:
          files: |
            junit-*.xml
```

**Quality Gates:**
- Unit test pass rate: 100%
- Integration test pass rate: 100%
- Code coverage: ≥80%
- Performance tests: All budgets met

**Action on Failure:** Block deployment

---

### Stage 4: Deploy to Staging

**Triggered on:** Stage 3 success + merge to `develop` branch

**Duration:** ~3 minutes

```yaml
# .github/workflows/deploy-staging.yml
name: Deploy to Staging

on:
  push:
    branches: [develop]

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - uses: actions/checkout@v3
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1
      
      - name: Login to ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v1
      
      - name: Download Docker image
        uses: actions/download-artifact@v3
        with:
          name: interview-backend-image
          path: /tmp
      
      - name: Load Docker image
        run: docker load --input /tmp/interview-backend.tar
      
      - name: Tag and push to ECR
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          ECR_REPOSITORY: interview-backend
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker tag interview-backend:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker tag interview-backend:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:staging
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:staging
      
      - name: Deploy to ECS (Staging)
        run: |
          aws ecs update-service \
            --cluster interview-platform-staging \
            --service backend-service \
            --force-new-deployment
      
      - name: Wait for deployment
        run: |
          aws ecs wait services-stable \
            --cluster interview-platform-staging \
            --services backend-service
      
      - name: Run smoke tests
        run: |
          python scripts/smoke_tests.py --env staging
      
      - name: Notify Slack
        uses: slackapi/slack-github-action@v1
        with:
          payload: |
            {
              "text": "✅ Staging deployment successful",
              "blocks": [
                {
                  "type": "section",
                  "text": {
                    "type": "mrkdwn",
                    "text": "Staging deployment successful\nCommit: ${{ github.sha }}\nBranch: develop"
                  }
                }
              ]
            }
        env:
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}
```

**Quality Gates:**
- ECS deployment: Success
- Service health: All containers running
- Smoke tests: Pass

**Rollback Strategy:**
If smoke tests fail:
```bash
# Rollback to previous task definition
aws ecs update-service \
  --cluster interview-platform-staging \
  --service backend-service \
  --task-definition backend-service:$(( $(aws ecs describe-services --cluster interview-platform-staging --services backend-service --query 'services[0].taskDefinition' --output text | cut -d: -f7) - 1 ))
```

---

### Stage 5: Deploy to Production

**Triggered on:** Manual approval after staging validation + merge to `main` branch

**Duration:** ~5 minutes (blue-green deployment)

```yaml
# .github/workflows/deploy-production.yml
name: Deploy to Production

on:
  push:
    branches: [main]
  workflow_dispatch:  # Manual trigger

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: production
      url: https://api.interview-platform.com
    steps:
      - uses: actions/checkout@v3
      
      - name: Require approval
        uses: trstringer/manual-approval@v1
        with:
          secret: ${{ github.TOKEN }}
          approvers: team-leads,devops-team
          minimum-approvals: 2
          issue-title: "Deploy to Production: ${{ github.sha }}"
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID_PROD }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY_PROD }}
          aws-region: us-east-1
      
      - name: Login to ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v1
      
      - name: Copy image to production ECR
        run: |
          docker pull $ECR_REGISTRY_STAGING/interview-backend:${{ github.sha }}
          docker tag $ECR_REGISTRY_STAGING/interview-backend:${{ github.sha }} \
                     $ECR_REGISTRY_PROD/interview-backend:${{ github.sha }}
          docker tag $ECR_REGISTRY_STAGING/interview-backend:${{ github.sha }} \
                     $ECR_REGISTRY_PROD/interview-backend:latest
          docker push $ECR_REGISTRY_PROD/interview-backend:${{ github.sha }}
          docker push $ECR_REGISTRY_PROD/interview-backend:latest
      
      - name: Blue-Green Deployment
        run: |
          # Update target group to new task definition (green)
          python scripts/blue_green_deploy.py \
            --cluster interview-platform-prod \
            --service backend-service \
            --image $ECR_REGISTRY_PROD/interview-backend:${{ github.sha }}
      
      - name: Health check (green environment)
        run: |
          python scripts/health_check.py \
            --url https://api-green.interview-platform.com/v1/health/readiness \
            --timeout 60 \
            --retries 10
      
      - name: Smoke tests (green environment)
        run: |
          python scripts/smoke_tests.py --env production-green
      
      - name: Load test (green environment)
        run: |
          locust -f tests/load/locustfile.py \
            --host https://api-green.interview-platform.com \
            --users 100 \
            --spawn-rate 10 \
            --run-time 5m \
            --headless
      
      - name: Switch traffic to green
        if: success()
        run: |
          # Update ALB listener to route traffic to green target group
          aws elbv2 modify-listener \
            --listener-arn $LISTENER_ARN \
            --default-actions Type=forward,TargetGroupArn=$GREEN_TARGET_GROUP_ARN
      
      - name: Monitor for errors (5 minutes)
        run: |
          python scripts/monitor_deployment.py \
            --duration 300 \
            --error-threshold 1.0 \
            --latency-threshold 2000
      
      - name: Finalize deployment
        if: success()
        run: |
          # Decommission blue environment
          aws ecs update-service \
            --cluster interview-platform-prod \
            --service backend-service-blue \
            --desired-count 0
      
      - name: Rollback on failure
        if: failure()
        run: |
          # Switch traffic back to blue
          aws elbv2 modify-listener \
            --listener-arn $LISTENER_ARN \
            --default-actions Type=forward,TargetGroupArn=$BLUE_TARGET_GROUP_ARN
          
          # Scale down green
          aws ecs update-service \
            --cluster interview-platform-prod \
            --service backend-service-green \
            --desired-count 0
      
      - name: Notify Slack
        uses: slackapi/slack-github-action@v1
        with:
          payload: |
            {
              "text": "${{ job.status == 'success' && '✅ Production deployment successful' || '❌ Production deployment failed' }}",
              "blocks": [
                {
                  "type": "section",
                  "text": {
                    "type": "mrkdwn",
                    "text": "Production Deployment ${{ job.status }}\nCommit: ${{ github.sha }}\nBranch: main"
                  }
                }
              ]
            }
        env:
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}
```

**Quality Gates:**
- Manual approval: 2 approvers required
- Green environment health: All checks pass
- Smoke tests: Pass
- Load test: p95 latency <500ms, error rate <0.1%
- Post-deployment monitoring: Error rate <1% for 5 minutes

**Rollback Strategy:**
Automatic rollback if any post-deployment check fails (switch ALB back to blue target group)

---

## Branching Strategy

```
main (production)
  ↑
  └── develop (staging)
        ↑
        ├── feature/user-authentication
        ├── feature/llm-integration
        └── bugfix/session-timeout-issue
```

**Branch Protection Rules (main):**
- Require pull request reviews (2 approvals)
- Require status checks to pass before merging
- Require branches to be up to date before merging
- Do not allow force push
- Do not allow deletion

**Branch Protection Rules (develop):**
- Require pull request reviews (1 approval)
- Require status checks to pass before merging

---

## Environment Configuration

| Environment | Branch | URL | Database | Secrets |
|-------------|--------|-----|----------|---------|
| **Development** | feature/* | localhost:8000 | Local PostgreSQL | .env file |
| **Staging** | develop | api-staging.interview-platform.com | RDS (db.t3.medium) | AWS Secrets Manager |
| **Production** | main | api.interview-platform.com | RDS (db.r6g.xlarge) | AWS Secrets Manager |

---

## Deployment Frequency

| Metric | Target | Current |
|--------|--------|---------|
| **Lead Time for Changes** | <1 hour (commit to production) | TBD |
| **Deployment Frequency** | Multiple times per day | TBD |
| **Mean Time to Recovery (MTTR)** | <15 minutes | TBD |
| **Change Failure Rate** | <5% | TBD |

---

## CI/CD Tooling

| Tool | Purpose | Status |
|------|---------|--------|
| **GitHub Actions** | CI/CD orchestration | ✅ Configured |
| **Docker** | Containerization | ✅ Configured |
| **AWS ECR** | Container registry | ✅ Configured |
| **AWS ECS** | Container orchestration | ✅ Configured |
| **AWS ALB** | Load balancing + blue-green | ✅ Configured |
| **Pytest** | Testing framework | ✅ Configured |
| **Locust** | Load testing | 🔄 To configure (Phase 20) |
| **Codecov** | Code coverage reporting | 🔄 To configure (Phase 2) |
| **Trivy** | Container security scanning | ✅ Configured |
| **Bandit** | Python security scanning | ✅ Configured |
| **Safety** | Dependency vulnerability scanning | ✅ Configured |

---

## Monitoring & Alerting (Post-Deployment)

### Key Metrics

```python
# Prometheus metrics scraped by CloudWatch
deployment_success_total = Counter("deployment_success_total", ["environment"])
deployment_failure_total = Counter("deployment_failure_total", ["environment", "reason"])
deployment_duration_seconds = Histogram("deployment_duration_seconds", ["environment"])
rollback_total = Counter("rollback_total", ["environment", "reason"])
```

### Alerts

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| **Deployment Failed** | Deployment fails in production | Critical | Page on-call, rollback |
| **High Error Rate Post-Deployment** | Error rate >1% within 10 min of deployment | Critical | Automatic rollback |
| **High Latency Post-Deployment** | p95 latency >2s within 10 min of deployment | Warning | Investigate, manual rollback if needed |

---

## Pre-Production Checklist

- [ ] All tests pass (unit, integration, performance)
- [ ] Code coverage ≥80%
- [ ] Security scans pass (Bandit, Safety, Trivy)
- [ ] Architecture validation passes
- [ ] Performance budgets validated
- [ ] Smoke tests pass in staging
- [ ] Load tests pass in staging (p95 latency <500ms)
- [ ] Database migrations tested in staging
- [ ] Secrets configured in AWS Secrets Manager
- [ ] Monitoring dashboards configured (Grafana)
- [ ] Alerts configured (PagerDuty)
- [ ] Rollback procedure documented and tested
- [ ] Incident response playbook updated
- [ ] Changelog updated
- [ ] API documentation updated (OpenAPI spec)

---

*CI/CD is not just automation; it's confidence. Every stage validates that the code is production-ready.*
