#!/usr/bin/env bash
# =============================================================================
# MediCare – One-Command Setup Script for Oracle Cloud Always Free (Ubuntu)
# Truly 24/7 always-on deployment: NO sleep mode, auto-starts on reboot.
#
# Usage (after SSH-ing into your Ubuntu 22.04/24.04 Always Free VM):
#   curl -fsSL https://raw.githubusercontent.com/seenuvasureddy2005-hash/medicare/main/deploy/oracle/setup_oracle.sh -o setup_oracle.sh
#   sudo bash setup_oracle.sh
#
# Note: Also allow TCP ports 80 and 443 in your Oracle Cloud Console
#       (Networking -> Virtual Cloud Networks -> Security Lists -> Ingress Rules).
# =============================================================================
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Please run as root: sudo bash setup_oracle.sh"
  exit 1
fi

REPO_URL="${REPO_URL:-https://github.com/seenuvasureddy2005-hash/medicare.git}"
APP_DIR="/opt/medicare"
APP_USER="${SUDO_USER:-ubuntu}"
if ! id "${APP_USER}" >/dev/null 2>&1; then
  APP_USER="root"
fi

echo "[1/6] Installing system packages (Python, Nginx, PostgreSQL, Git, Certbot)..."
apt-get update -y
apt-get install -y python3 python3-venv python3-pip git nginx postgresql postgresql-contrib certbot python3-certbot-nginx ufw

echo "[2/6] Setting up MediCare repository at ${APP_DIR}..."
if [[ -d "${APP_DIR}/.git" ]]; then
  git -C "${APP_DIR}" pull --ff-only
else
  mkdir -p "${APP_DIR}"
  git clone "${REPO_URL}" "${APP_DIR}"
fi
chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}"

echo "[3/6] Creating Python virtual environment and installing requirements..."
sudo -u "${APP_USER}" python3 -m venv "${APP_DIR}/.venv"
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/pip" install --upgrade pip
sudo -u "${APP_USER}" "${APP_DIR}/.venv/bin/pip" install -r "${APP_DIR}/requirements.txt"

echo "[4/6] Configuring PostgreSQL database and environment file..."
ENV_FILE="${APP_DIR}/.env"
if [[ ! -f "${ENV_FILE}" ]]; then
  DB_PASS="$(openssl rand -hex 20)"
  SECRET_KEY_VAL="$(openssl rand -hex 32)"

  systemctl enable --now postgresql
  sudo -u postgres psql -tc "SELECT 1 FROM pg_roles WHERE rolname='medicare_user'" | grep -q 1 \
    || sudo -u postgres psql -c "CREATE USER medicare_user WITH PASSWORD '${DB_PASS}';"
  sudo -u postgres psql -tc "SELECT 1 FROM pg_database WHERE datname='medicare_db'" | grep -q 1 \
    || sudo -u postgres psql -c "CREATE DATABASE medicare_db OWNER medicare_user;"
  sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE medicare_db TO medicare_user;"

  cat > "${ENV_FILE}" <<EOF
FLASK_ENV=production
SECRET_KEY=${SECRET_KEY_VAL}
DATABASE_URL=postgresql+psycopg://medicare_user:${DB_PASS}@127.0.0.1:5432/medicare_db
AUTO_SEED_DEMO=true
# Set to true immediately after enabling HTTPS with Certbot:
SESSION_COOKIE_SECURE=false
SESSION_LIFETIME_HOURS=8
EOF
  chown "${APP_USER}:${APP_USER}" "${ENV_FILE}"
  chmod 600 "${ENV_FILE}"
  echo "Created ${ENV_FILE} with generated SECRET_KEY and PostgreSQL password."
else
  echo "${ENV_FILE} already exists — keeping existing secrets."
fi

echo "[5/6] Configuring systemd service (24/7 auto-restart, no sleep)..."
cat > /etc/systemd/system/medicare.service <<EOF
[Unit]
Description=MediCare Smart Hospital Management System (Gunicorn)
After=network.target postgresql.service

[Service]
User=${APP_USER}
Group=www-data
WorkingDirectory=${APP_DIR}
EnvironmentFile=${APP_DIR}/.env
ExecStart=${APP_DIR}/.venv/bin/gunicorn wsgi:app --bind 127.0.0.1:8000 --workers 2 --threads 2 --timeout 120
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now medicare.service

echo "[6/6] Configuring Nginx reverse proxy and firewall..."
cat > /etc/nginx/sites-available/medicare <<'EOF'
server {
    listen 80;
    server_name _;
    client_max_body_size 10M;

    location /static/ {
        alias /opt/medicare/static/;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120;
    }
}
EOF

ln -sf /etc/nginx/sites-available/medicare /etc/nginx/sites-enabled/medicare
rm -f /etc/nginx/sites-enabled/default
chmod o+x "${APP_DIR}"
chmod -R a+rX "${APP_DIR}/static"
nginx -t
systemctl enable --now nginx
systemctl restart nginx

# Open OS firewall ports (Oracle Cloud Console VCN rules must also allow 80 & 443)
if command -v ufw >/dev/null 2>&1; then
  ufw allow OpenSSH || true
  ufw allow 'Nginx Full' || true
fi
# Oracle Cloud Ubuntu images include a default iptables REJECT rule that blocks 80/443
if command -v iptables >/dev/null 2>&1; then
  iptables -C INPUT -p tcp --dport 80 -j ACCEPT 2>/dev/null || iptables -I INPUT 6 -p tcp --dport 80 -m state --state NEW -j ACCEPT || true
  iptables -C INPUT -p tcp --dport 443 -j ACCEPT 2>/dev/null || iptables -I INPUT 6 -p tcp --dport 443 -m state --state NEW -j ACCEPT || true
  if command -v netfilter-persistent >/dev/null 2>&1; then
    netfilter-persistent save || true
  fi
fi

PUBLIC_IP="$(curl -fsS --max-time 5 https://api.ipify.org || echo 'YOUR_VM_PUBLIC_IP')"
echo ""
echo "============================================================================="
echo "MediCare is now running 24/7 with NO sleep mode!"
echo "  HTTP URL:     http://${PUBLIC_IP}"
echo "  Health check: http://${PUBLIC_IP}/api/health"
echo "  DB check:     http://${PUBLIC_IP}/api/health/db"
echo ""
echo "To enable FREE HTTPS (when you point a domain name at ${PUBLIC_IP}):"
echo "  1. sudo sed -i 's/server_name _;/server_name yourdomain.com;/' /etc/nginx/sites-available/medicare && sudo nginx -t && sudo systemctl reload nginx"
echo "  2. sudo certbot --nginx -d yourdomain.com"
echo "  3. Set SESSION_COOKIE_SECURE=true in ${ENV_FILE} and run: sudo systemctl restart medicare"
echo ""
echo "Security reminder: Change default demo passwords before sharing publicly."
echo "============================================================================="
