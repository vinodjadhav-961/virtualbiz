FROM python:3.12-slim

WORKDIR /app

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc curl supervisor && rm -rf /var/lib/apt/lists/*

# Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# App code
COPY . .

# Log directory
RUN mkdir -p /var/log/virtualbiz-node

# Supervisor manages the node process
COPY supervisord.conf /etc/supervisor/conf.d/virtualbiz-node.conf

CMD ["supervisord", "-n", "-c", "/etc/supervisor/conf.d/virtualbiz-node.conf"]
