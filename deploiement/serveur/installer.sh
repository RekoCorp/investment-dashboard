#!/usr/bin/env bash
# Installe Investment Dashboard RekoCorp sur un serveur Debian ou Ubuntu (VPS, mini-PC, Raspberry Pi 4/5).
# Usage (en root) :  bash installer.sh  [nom-de-domaine]
# Sans nom de domaine, la page est servie en HTTP sur l'adresse IP du serveur (port 80).
set -euo pipefail

DOMAINE="${1:-}"
DOSSIER=/opt/investment-dashboard
DEPOT="${DEPOT:-https://github.com/RekoCorp/investment-dashboard.git}"

apt-get update
apt-get install -y python3 python3-venv git caddy

id -u dashboard >/dev/null 2>&1 || useradd --system --home "$DOSSIER" --shell /usr/sbin/nologin dashboard
if [ -d "$DOSSIER/.git" ]; then git -C "$DOSSIER" pull --ff-only; else git clone "$DEPOT" "$DOSSIER"; fi
python3 -m venv "$DOSSIER/.venv"
"$DOSSIER/.venv/bin/pip" install --upgrade pip
"$DOSSIER/.venv/bin/pip" install -r "$DOSSIER/requirements.txt"
chown -R dashboard:dashboard "$DOSSIER"

install -m 644 "$DOSSIER/deploiement/serveur/investment-dashboard.service" /etc/systemd/system/
install -m 644 "$DOSSIER/deploiement/serveur/investment-dashboard.timer" /etc/systemd/system/

# Caddy sert la page ; avec un nom de domaine, il obtient et renouvelle seul le certificat HTTPS.
ADRESSE="${DOMAINE:-:80}"
sed "s|__ADRESSE__|$ADRESSE|; s|__DOSSIER__|$DOSSIER|" "$DOSSIER/deploiement/serveur/Caddyfile" > /etc/caddy/Caddyfile
chmod o+x "$DOSSIER"
systemctl reload caddy || systemctl restart caddy

systemctl daemon-reload
systemctl enable --now investment-dashboard.timer
echo "Premier relevé en cours (5 à 10 minutes)…"
systemctl start investment-dashboard.service
echo "Terminé. Page : http://${DOMAINE:-<adresse-du-serveur>}/ · journal : journalctl -u investment-dashboard -n 50"
