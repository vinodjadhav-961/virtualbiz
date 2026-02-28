# VirtualBiz — Production Deployment Guide

## Overview

This guide covers deploying the full VirtualBiz stack to production:
- **Control Plane** — FastAPI API + PostgreSQL + Redis + Celery on a cloud VM or managed hosting
- **Frontend** — React SPA served via Nginx (or Vercel/Cloudflare Pages)
- **Execution Node** — Python agent runner on your VPS with Ollama

---

## Architecture Diagram

```
Internet
   │
   ▼
Nginx (reverse proxy)
   ├─► React Frontend     (port 3000 internal)
   └─► FastAPI API        (port 8000 internal)
          │
          ├─► PostgreSQL  (port 5432 internal)
          ├─► Redis        (port 6379 internal)
          └─► Celery Workers

Your VPS (separate server)
   └─► Execution Node ──── polls API ──────────►┘
          └─► Ollama (llama3 / mistral / etc.)
```

---

## Part 1: Control Plane (Cloud VM)

### Requirements
- Ubuntu 22.04+ VPS: **2 vCPU, 4GB RAM minimum** (8GB+ recommended for production)
- Domain name with DNS pointing to your VM's IP
- Open ports: 80, 443

### Step 1 — Install Docker

```bash
# On your cloud VM
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose plugin
sudo apt-get install docker-compose-plugin
```

### Step 2 — Clone and configure

```bash
git clone https://github.com/yourorg/virtualbiz.git /opt/virtualbiz
cd /opt/virtualbiz

# Generate secrets
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# Create .env
cat > control-plane/.env << EOF
# ── Security (NEVER commit these to git) ──────────────────
SECRET_KEY=${SECRET_KEY}
ENCRYPTION_KEY=${ENCRYPTION_KEY}

# ── Database ──────────────────────────────────────────────
DATABASE_URL=postgresql+asyncpg://vbiz:CHANGE_THIS_PASSWORD@postgres:5432/virtualbiz

# ── Redis ─────────────────────────────────────────────────
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2

# ── CORS (your frontend domain) ───────────────────────────
CORS_ORIGINS=["https://app.yourdomain.com"]

# ── JWT ───────────────────────────────────────────────────
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_DAYS=30

# ── Budget defaults ────────────────────────────────────────
DEFAULT_BUDGET_CAP=100.0
NODE_HEARTBEAT_TIMEOUT_SECONDS=120
EOF
```

**⚠ Important:** Change `CHANGE_THIS_PASSWORD` to a strong random password. Update it in both the DATABASE_URL and the docker-compose.yml postgres environment.

### Step 3 — Configure docker-compose for production

Edit `infrastructure/docker-compose.yml` to set:
```yaml
services:
  postgres:
    environment:
      POSTGRES_PASSWORD: CHANGE_THIS_PASSWORD  # match .env

  nginx:
    # Add your SSL configuration here
```

### Step 4 — SSL with Let's Encrypt

```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx

# Obtain certificate (replace with your domain)
sudo certbot --nginx -d api.yourdomain.com -d app.yourdomain.com

# Auto-renewal is configured by certbot
# Verify: sudo certbot renew --dry-run
```

Update `infrastructure/nginx/nginx.conf` to use your certificate paths:
```nginx
server {
    listen 443 ssl;
    server_name api.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;

    location /api { proxy_pass http://api:8000; }
    location /ws  { proxy_pass http://api:8000; upgrade websocket; }
}
```

### Step 5 — Start services

```bash
cd /opt/virtualbiz
make dev           # or: docker compose -f infrastructure/docker-compose.yml up -d
make migrate       # run database migrations
make seed          # optional: load demo data
```

### Step 6 — Verify

```bash
make health
# Expected: {"status": "ok", "postgres": "ok", "redis": "ok"}

curl https://api.yourdomain.com/health
```

---

## Part 2: Execution Node (VPS)

### Requirements
- Ubuntu 22.04+ VPS: **4 vCPU, 8GB RAM minimum** (16GB+ for larger LLMs)
- ~20GB free disk for Ollama models
- Python 3.11+

### Step 1 — Install and register

```bash
# On your VPS
git clone https://github.com/yourorg/virtualbiz.git
cd virtualbiz/execution-node
chmod +x install.sh
sudo ./install.sh
```

### Step 2 — Register from dashboard

1. Open `https://app.yourdomain.com`
2. Go to **VPS Nodes** → **Register Node**
3. Enter a node name (e.g. `prod-node-01`)
4. Copy the `NODE_ID` and `NODE_TOKEN`

### Step 3 — Configure

```bash
sudo nano /opt/virtualbiz-node/.env
```

Fill in:
```env
NODE_ID=<from dashboard>
NODE_TOKEN=<from dashboard>
NODE_NAME=prod-node-01
CONTROL_PLANE_URL=https://api.yourdomain.com/api/v1
OLLAMA_DEFAULT_MODEL=llama3
MAX_COST_PER_TASK=5.00
MAX_CONCURRENT_TASKS=2
```

### Step 4 — Start

```bash
sudo supervisorctl restart virtualbiz-node
sudo supervisorctl status virtualbiz-node

# Monitor logs
tail -f /var/log/virtualbiz-node/node.log
```

### Step 5 — Verify connection

The node appears as **online** in the dashboard within 30 seconds of startup. Its CPU/RAM metrics and available Ollama models will show in the status view.

---

## Part 3: Frontend (Optional — Standalone Deployment)

The frontend can be deployed separately on Vercel or Cloudflare Pages for better CDN performance.

### Vercel

```bash
cd frontend
npm install -g vercel
vercel --prod

# Set environment variable in Vercel dashboard:
# VITE_API_URL = https://api.yourdomain.com/api/v1
# VITE_WS_URL  = wss://api.yourdomain.com/ws
```

### Cloudflare Pages

```bash
# Build
npm run build

# Deploy
npx wrangler pages deploy dist \
  --project-name virtualbiz \
  --branch main
```

---

## Part 4: Database Backup & Maintenance

### Automated daily backups

```bash
# /etc/cron.d/virtualbiz-backup
0 2 * * * root \
  docker exec virtualbiz-postgres-1 \
  pg_dump -U vbiz virtualbiz | gzip \
  > /backups/virtualbiz-$(date +\%Y\%m\%d).sql.gz \
  && find /backups -mtime +30 -delete
```

### Restore from backup

```bash
gunzip < /backups/virtualbiz-20260219.sql.gz | \
  docker exec -i virtualbiz-postgres-1 \
  psql -U vbiz virtualbiz
```

### Running migrations in production

**Always back up before migrating:**
```bash
# Backup
docker exec virtualbiz-postgres-1 pg_dump -U vbiz virtualbiz > pre-migration-backup.sql

# Apply
make migrate

# Verify
make migrate-status
```

---

## Part 5: Monitoring & Observability

### Log collection

Logs are emitted as structured JSON. Pipe them to your preferred log aggregator:

```bash
# Loki + Grafana (recommended)
docker compose -f infrastructure/docker-compose.yml \
  -f infrastructure/docker-compose.monitoring.yml up -d

# Or tail manually:
make logs-api
make logs-worker
```

### Uptime monitoring

Add a health check in your uptime tool (UptimeRobot, Better Stack, etc.):
- URL: `https://api.yourdomain.com/health`
- Expected response: `200 OK` with `{"status": "ok"}`
- Check interval: 60 seconds

### Metrics to watch

| Metric | Warning | Critical |
|--------|---------|----------|
| API response time (p95) | > 500ms | > 2s |
| Task queue depth | > 50 | > 200 |
| DB connection pool | > 80% | > 95% |
| Node heartbeat gap | > 60s | > 120s |
| Budget utilization | > 80% | > 95% |

---

## Part 6: Security Hardening

### Firewall (UFW)

```bash
# On control plane VM
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP (redirect to HTTPS)
sudo ufw allow 443   # HTTPS
sudo ufw enable

# Block direct API port (only nginx should proxy)
sudo ufw deny 8000
```

### Secrets rotation

Rotate `SECRET_KEY` to invalidate all active JWTs:
```bash
# Generate new key
NEW_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")

# Update .env
sed -i "s/^SECRET_KEY=.*/SECRET_KEY=$NEW_KEY/" control-plane/.env

# Restart API (all users must re-login)
docker compose -f infrastructure/docker-compose.yml restart api
```

Rotate `ENCRYPTION_KEY` (requires re-encrypting all tool credentials):
```bash
# Run migration script (provided in scripts/rotate_encryption_key.py)
docker exec virtualbiz-api-1 python scripts/rotate_encryption_key.py \
  --old-key OLD_KEY --new-key NEW_KEY
```

### Rate limiting

Add Nginx rate limiting for the API:
```nginx
limit_req_zone $binary_remote_addr zone=api:10m rate=30r/m;

location /api {
    limit_req zone=api burst=10 nodelay;
    proxy_pass http://api:8000;
}
```

---

## Troubleshooting

### Node not connecting

```bash
# Check node logs
tail -50 /var/log/virtualbiz-node/node.log

# Common issues:
# - Wrong NODE_TOKEN (token is shown once — re-register if lost)
# - CONTROL_PLANE_URL uses http:// instead of https://
# - Firewall blocking outbound 443
```

### Ollama not loading models

```bash
ollama serve                    # ensure Ollama is running
ollama list                     # check available models
ollama pull llama3              # pull if missing
systemctl status ollama         # check system service
```

### Database connection failures

```bash
make shell-db                   # open psql shell
\dt                             # list tables
\l                              # list databases
make migrate-status             # check migration state
```

### Tasks stuck in "queued"

```bash
# Check Celery worker is running
docker compose -f infrastructure/docker-compose.yml ps celery-worker
make logs-worker

# Check nodes are online in dashboard
# Check node heartbeat in execution_nodes table
make shell-db
# SELECT id, node_name, status, last_heartbeat FROM execution_nodes;
```

---

## Upgrade Guide

```bash
# Pull latest code
cd /opt/virtualbiz
git pull

# Rebuild and restart
docker compose -f infrastructure/docker-compose.yml build
docker compose -f infrastructure/docker-compose.yml up -d

# Apply any new migrations
make migrate

# Update execution node
cd /opt/virtualbiz/execution-node
sudo cp -r node/* /opt/virtualbiz-node/node/
sudo supervisorctl restart virtualbiz-node
```
