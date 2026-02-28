#!/usr/bin/env bash
# ============================================================
# VirtualBiz Execution Node — VPS Installation Script
# Usage: curl -sSL https://get.virtualbiz.io/install.sh | bash
# Or: chmod +x install.sh && ./install.sh
# ============================================================
set -euo pipefail

INSTALL_DIR="/opt/virtualbiz-node"
SERVICE_USER="virtualbiz"
LOG_DIR="/var/log/virtualbiz-node"
PYTHON_MIN="3.11"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'
info()  { echo -e "${GREEN}[INFO]${NC}  $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }

# ── Root check ────────────────────────────────────────────────────────────────
[[ $EUID -ne 0 ]] && error "Please run as root: sudo ./install.sh"

info "VirtualBiz Execution Node — Installation Starting"
echo "=================================================="

# ── System deps ───────────────────────────────────────────────────────────────
info "Installing system dependencies..."
apt-get update -qq
apt-get install -y -qq python3 python3-pip python3-venv curl supervisor git

# ── Python version check ──────────────────────────────────────────────────────
PY_VERSION=$(python3 --version | awk '{print $2}')
info "Python version: $PY_VERSION"

# ── Ollama installation ───────────────────────────────────────────────────────
if ! command -v ollama &>/dev/null; then
    info "Installing Ollama..."
    curl -fsSL https://ollama.ai/install.sh | sh
    systemctl enable ollama
    systemctl start ollama
    sleep 3
    info "Ollama installed and started."
else
    info "Ollama already installed: $(ollama --version)"
fi

# ── Pull default model ────────────────────────────────────────────────────────
info "Pulling default model: llama3 (this may take a few minutes)..."
ollama pull llama3 || warn "Model pull failed — run 'ollama pull llama3' manually"

# ── Create service user ───────────────────────────────────────────────────────
if ! id "$SERVICE_USER" &>/dev/null; then
    useradd -r -s /bin/false -d "$INSTALL_DIR" "$SERVICE_USER"
    info "Created service user: $SERVICE_USER"
fi

# ── Install node app ──────────────────────────────────────────────────────────
info "Installing VirtualBiz node to $INSTALL_DIR..."
mkdir -p "$INSTALL_DIR" "$LOG_DIR"

# If running from cloned repo
if [[ -f "$(dirname "$0")/requirements.txt" ]]; then
    cp -r "$(dirname "$0")"/* "$INSTALL_DIR/"
else
    error "Run this script from the execution-node directory"
fi

# Python virtual environment
python3 -m venv "$INSTALL_DIR/.venv"
"$INSTALL_DIR/.venv/bin/pip" install --upgrade pip -q
"$INSTALL_DIR/.venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt" -q
info "Python dependencies installed."

# ── Environment config ────────────────────────────────────────────────────────
if [[ ! -f "$INSTALL_DIR/.env" ]]; then
    cp "$INSTALL_DIR/.env.example" "$INSTALL_DIR/.env"
    warn ""
    warn "ACTION REQUIRED:"
    warn "Edit $INSTALL_DIR/.env and fill in:"
    warn "  NODE_ID       — from the control plane registration response"
    warn "  NODE_TOKEN    — from the control plane registration response"
    warn "  CONTROL_PLANE_URL — your VirtualBiz API URL"
    warn ""
fi

# ── Supervisor config ─────────────────────────────────────────────────────────
cat > /etc/supervisor/conf.d/virtualbiz-node.conf <<EOF
[program:virtualbiz-node]
command=$INSTALL_DIR/.venv/bin/python -m node.main
directory=$INSTALL_DIR
user=$SERVICE_USER
autostart=true
autorestart=true
startretries=5
startsecs=10
stdout_logfile=$LOG_DIR/node.log
stderr_logfile=$LOG_DIR/node_err.log
stdout_logfile_maxbytes=50MB
stdout_logfile_backups=5
environment=PYTHONUNBUFFERED="1",PYTHONPATH="$INSTALL_DIR"
EOF

# ── Permissions ───────────────────────────────────────────────────────────────
chown -R "$SERVICE_USER:$SERVICE_USER" "$INSTALL_DIR" "$LOG_DIR"

# ── Start service ─────────────────────────────────────────────────────────────
supervisorctl reread
supervisorctl update
supervisorctl start virtualbiz-node || true

info ""
info "=================================================="
info "Installation complete!"
info ""
info "Next steps:"
info "  1. Edit $INSTALL_DIR/.env with your node credentials"
info "  2. Run: supervisorctl restart virtualbiz-node"
info "  3. Check logs: tail -f $LOG_DIR/node.log"
info ""
info "Status: supervisorctl status virtualbiz-node"
info "Stop:   supervisorctl stop virtualbiz-node"
info "=================================================="
