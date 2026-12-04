#!/usr/bin/env bash
# ==============================================================================
# Despliegue automatizado de la infraestructura SrPotato Cloud en AWS EC2
#   - Nodo 1 (Debian 13): Nginx TLS (Certbot) + Varnish (:6081) + Apache2 LB (:8080)
#                         + Apache2 Backend (:8081) + Telemetría API + GoAccess
#   - Nodo 2 (Amazon Linux 2023): Apache httpd (:80) + /server-status
#
# Uso:
#   chmod +x deploy_infra.sh
#   ./deploy_infra.sh \
#     --dom srpotato.ddns.net \
#     --email tu@email.com \
#     --n1-ip 98.90.200.9 --n1-priv 172.31.31.119 --n1-key ~/Escritorio/AWS.pem \
#     --n2-ip 54.159.50.29 --n2-priv 172.31.46.234 --n2-key ~/Escritorio/Claves-apache.pem
# ==============================================================================
set -euo pipefail

DOM=""
EMAIL=""
N1_IP=""
N1_PRIV=""
N1_KEY=""
N2_IP=""
N2_PRIV=""
N2_KEY=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dom)     DOM="$2"; shift 2 ;;
    --email)   EMAIL="$2"; shift 2 ;;
    --n1-ip)   N1_IP="$2"; shift 2 ;;
    --n1-priv) N1_PRIV="$2"; shift 2 ;;
    --n1-key)  N1_KEY="$2"; shift 2 ;;
    --n2-ip)   N2_IP="$2"; shift 2 ;;
    --n2-priv) N2_PRIV="$2"; shift 2 ;;
    --n2-key)  N2_KEY="$2"; shift 2 ;;
    *) echo "Opción desconocida: $1"; exit 1 ;;
  esac
done

for var in DOM EMAIL N1_IP N1_PRIV N1_KEY N2_IP N2_PRIV N2_KEY; do
  if [[ -z "${!var}" ]]; then
    echo "Error: falta el parámetro --$(echo "$var" | tr '[:upper:]_' '[:lower:]-')"
    exit 1
  fi
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CFG_N1="$SCRIPT_DIR/configs/nodo1_debian13"
CFG_N2="$SCRIPT_DIR/configs/nodo2_al2023"
SSH_OPTS="-o StrictHostKeyChecking=no -o BatchMode=yes"

echo "==> [1/4] Desplegando NODO 2 (Amazon Linux 2023 en $N2_IP)..."
ssh -i "$N2_KEY" $SSH_OPTS "ec2-user@$N2_IP" bash -s << EOF
set -euo pipefail
sudo dnf update -y -q
sudo dnf install -y -q httpd
sudo systemctl disable --now nginx varnish 2>/dev/null || true
sudo sed -i 's/^Listen .*/Listen 80/' /etc/httpd/conf/httpd.conf

cat << 'TELEM' | sudo tee /etc/httpd/conf.d/telemetry.conf > /dev/null
ExtendedStatus On
<Location "/server-status">
    SetHandler server-status
    Require ip 127.0.0.1 $N1_PRIV
</Location>
LogFormat "%h %t \"%r\" %>s %b latencia=%D_us" telemetry_n2
CustomLog logs/telemetry.log telemetry_n2
TELEM
EOF

scp -i "$N2_KEY" $SSH_OPTS \
  "$CFG_N2/var/www/html/index.html" \
  "$CFG_N1/var/www/html/styles.css" \
  "$CFG_N1/var/www/html/app.js" \
  "ec2-user@$N2_IP:/tmp/"

ssh -i "$N2_KEY" $SSH_OPTS "ec2-user@$N2_IP" '
  sudo mv /tmp/index.html /tmp/styles.css /tmp/app.js /var/www/html/
  sudo httpd -t && sudo systemctl enable --now httpd && sudo systemctl restart httpd
'

echo "==> [2/4] Instalando servicios en NODO 1 (Debian 13 en $N1_IP)..."
ssh -i "$N1_KEY" $SSH_OPTS "admin@$N1_IP" '
  sudo apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nginx varnish apache2 goaccess certbot python3-certbot-nginx python3
  sudo a2enmod proxy proxy_http proxy_balancer lbmethod_byrequests slotmem_shm status
'

echo "==> [3/4] Copiando configuraciones y adaptando IPs/Dominio en NODO 1..."
TMP_N1="$(mktemp -d)"
cp -r "$CFG_N1"/* "$TMP_N1/"
sed -i "s/172\.31\.46\.234/$N2_PRIV/g" "$TMP_N1/etc/apache2/sites-available/balanceador.conf"
sed -i "s/172\.31\.46\.234/$N2_PRIV/g" "$TMP_N1/usr/local/bin/telemetry_api.py"
sed -i "s/srpotato\.ddns\.net/$DOM/g" "$TMP_N1/etc/systemd/system/goaccess-report.service"

tar -C "$TMP_N1" -cf - . | ssh -i "$N1_KEY" $SSH_OPTS "admin@$N1_IP" '
  sudo tar -C / -xf -
  sudo a2dissite 000-default.conf 2>/dev/null || true
  sudo a2ensite balanceador.conf
  sudo touch /var/log/varnish/varnishncsa.log
  sudo apache2ctl configtest
  sudo systemctl daemon-reload
  sudo systemctl enable --now apache2 varnish varnishncsa srpotato-telemetry goaccess-report
  sudo systemctl restart apache2 varnish varnishncsa srpotato-telemetry goaccess-report
'
rm -rf "$TMP_N1"

echo "==> [4/4] Configurando Nginx + Certificado SSL Let's Encrypt ($DOM)..."
ssh -i "$N1_KEY" $SSH_OPTS "admin@$N1_IP" bash -s << EOF
set -euo pipefail
sudo certbot --nginx -d "$DOM" --non-interactive --agree-tos -m "$EMAIL" --redirect || true
sudo nginx -t && sudo systemctl enable --now nginx && sudo systemctl reload nginx
EOF

echo "=================================================================="
echo " Despliegue completado: https://$DOM"
echo "   - Telemetría en vivo: https://$DOM/telemetria.html"
echo "   - GoAccess real-time: https://$DOM/goaccess.html"
echo "=================================================================="
