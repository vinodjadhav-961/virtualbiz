# VirtualBiz — AI Business OS

A production-ready SaaS platform for deploying AI departments, agents, and automated workflows on your own infrastructure.

---

## Architecture

```
Control Plane (Cloud)          Execution Node (Your VPS)
┌─────────────────────┐        ┌──────────────────────────┐
│  React Dashboard    │        │  Agent Runner            │
│  FastAPI Backend    │◄──────►│  Ollama LLM              │
│  PostgreSQL         │  REST  │  Tool Adapters           │
│  Redis + Celery     │        │  Budget Guard            │
└─────────────────────┘        └──────────────────────────┘
```

---

## Quick Start

### Prerequisites
- Docker + Docker Compose
- Node.js 20+ (for frontend dev)
- Python 3.12+

### 1. Clone and configure

```bash
git clone https://github.com/yourorg/virtualbiz
cd virtualbiz

cp control-plane/.env.example control-plane/.env
# Edit .env — generate SECRET_KEY and ENCRYPTION_KEY:
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))"
python3 -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
```

### 2. Start control plane

```bash
cd infrastructure
docker compose up -d

# Run database migrations
docker exec -it virtualbiz-api-1 alembic upgrade head
```

Dashboard: http://localhost:3000
API Docs:  http://localhost:8000/api/docs

### 3. Install execution node on your VPS

```bash
# On your VPS (Ubuntu 22.04+):
git clone https://github.com/yourorg/virtualbiz
cd virtualbiz/execution-node
chmod +x install.sh
sudo ./install.sh
```

Then register the node from the dashboard:
1. Dashboard → VPS Nodes → Register Node
2. Copy NODE_ID and NODE_TOKEN into `/opt/virtualbiz-node/.env`
3. `sudo supervisorctl restart virtualbiz-node`

---

## Example Workflow: Email Outreach Campaign

```
1. Register → Create account at http://localhost:3000

2. Create Business
   POST /api/v1/business
   { "name": "Acme Sales", "monthly_revenue_goal": 50000 }

3. Create Department
   POST /api/v1/business/{id}/departments
   { "name": "Sales", "budget_cap": 20.00 }

4. Deploy Agent
   POST /api/v1/departments/{id}/agents
   {
     "name": "Sales Bot",
     "role": "Sales Development Representative",
     "model_type": "local",
     "model_name": "llama3",
     "budget_cap": 5.00,
     "tool_access": ["<gmail_tool_id>"]
   }

5. Connect Gmail
   POST /api/v1/business/{id}/tools
   {
     "tool_name": "gmail",
     "credentials": { "access_token": "ya29.xxx", "sender_email": "sales@co.io" }
   }

6. Assign Task
   POST /api/v1/tasks
   {
     "business_id": "...",
     "agent_id": "...",
     "title": "Generate and send 10 personalized outreach emails",
     "description": "Find 10 potential leads in the SaaS space...",
     "priority": "high"
   }

7. Monitor in Dashboard → Tasks (real-time via WebSocket)
   Watch each step: plan → draft → send → report
```

---

## Project Structure

```
virtualbiz/
├── control-plane/          FastAPI backend
│   ├── app/
│   │   ├── api/v1/        REST endpoints
│   │   ├── models/        SQLAlchemy ORM
│   │   ├── schemas/       Pydantic validators
│   │   ├── services/      Business logic
│   │   └── workers/       Celery tasks
│   └── tests/
├── execution-node/         VPS agent runner
│   ├── node/
│   │   ├── agent/         Planner/Executor/Memory/Budget
│   │   ├── llm/           Ollama + Cloud fallback
│   │   ├── tools/         Gmail/Stripe/Webhook/HTTP
│   │   ├── queue/         Task consumer
│   │   └── monitoring/    Resource + rate limiting
│   └── install.sh
├── frontend/               React + Tailwind dashboard
│   └── src/
│       ├── pages/         Dashboard/Agents/Tasks/Tools...
│       ├── components/    Layout/UI/Dashboard widgets
│       ├── store/         Zustand state
│       ├── hooks/         WebSocket hook
│       └── api/           Axios client
└── infrastructure/
    ├── docker-compose.yml
    └── nginx/
```

---

## API Reference

Full OpenAPI docs at `/api/docs` when running.

| Group | Endpoints |
|-------|-----------|
| Auth | POST /auth/register, /auth/login, /auth/refresh, GET /auth/me |
| Business | CRUD /business |
| Departments | CRUD /business/{id}/departments |
| Agents | CRUD /departments/{id}/agents, POST /agents/{id}/stop |
| Tasks | CRUD /tasks, POST /tasks/{id}/approve |
| Tools | /business/{id}/tools |
| Budget | GET/POST /budget/business/{id} |
| Logs | GET /logs |
| Nodes | POST /execution-node/register, /heartbeat, /result |

---

## Security

- JWT (HS256) with access + refresh token rotation
- Tool credentials encrypted with Fernet (AES-128-CBC)
- VPS nodes authenticated via SHA-256 hashed tokens
- All actions written to immutable audit log
- Role-based access (owner / admin / viewer)
- Emergency stop switch per agent

---

## Adding New Tools

```python
# execution-node/node/tools/my_tool.py
from node.tools.base_tool import BaseTool, ToolResult

class MyTool(BaseTool):
    tool_name = "my_tool"

    async def authenticate(self) -> bool: ...
    def validate_input(self, input_data): ...
    async def _run(self, input_data) -> ToolResult: ...

# Register in node/tools/__init__.py
TOOL_REGISTRY["my_tool"] = MyTool
```

---

## Running Tests

```bash
# Backend
cd control-plane
pytest tests/ -v

# Execution node
cd execution-node
pytest tests/ -v
```

---

## Next Steps (Phase 2)

- Agent-to-agent communication and hierarchy
- Vector memory with pgvector
- LLM fine-tuning pipeline
- Revenue analytics and forecasting
- Multi-tenant team support
- Marketplace for agent templates
