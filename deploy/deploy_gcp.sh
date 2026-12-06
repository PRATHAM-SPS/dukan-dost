#!/usr/bin/env bash
# One-command deploy to a Google Cloud VM. Run from the project folder:
#     bash deploy/deploy_gcp.sh
# Needs: gcloud logged in as an account that can create VMs in the project that owns the service-account key
#        (gcloud auth login), and credentials/google-service-account.json present.
# Optional: MACHINE=e2-micro (default, free tier, 1 GB + swap) or e2-small / e2-medium for more headroom.
set -euo pipefail
cd "$(dirname "$0")/.."

KEY=credentials/google-service-account.json
[ -f "$KEY" ] || { echo "Missing $KEY"; exit 1; }
PROJECT=$(python3 -c "import json;print(json.load(open('$KEY'))['project_id'])")
ZONE=${ZONE:-us-central1-a}
MACHINE=${MACHINE:-e2-medium}   # 4 GB: the live voice model, face matching and PostgreSQL do not fit in the free 1 GB e2-micro
VM=dukaandost
export CLOUDSDK_CORE_PROJECT="$PROJECT"   # only for this script; your saved gcloud settings are not changed
echo "Project: $PROJECT   Zone: $ZONE   Machine: $MACHINE"
echo "Signed in as: $(gcloud config get-value account 2>/dev/null)"
echo "This will create a VM and firewall rule in project $PROJECT (it can use free-tier or billing credit)."
read -r -p "Continue? [y/N] " ok; [ "$ok" = "y" ] || { echo "Cancelled."; exit 1; }

echo "1/6 Enabling Compute Engine API"
gcloud services enable compute.googleapis.com

echo "2/6 Firewall: web (80, 443) and WebRTC audio (UDP)"
gcloud compute firewall-rules describe dukaandost-web >/dev/null 2>&1 || \
  gcloud compute firewall-rules create dukaandost-web --allow tcp:80,tcp:443,udp:1024-65535 --target-tags dukaandost-web

echo "3/6 Creating the VM (skipped if it exists)"
if ! gcloud compute instances describe "$VM" --zone "$ZONE" >/dev/null 2>&1; then
  gcloud compute instances create "$VM" --zone "$ZONE" --machine-type "$MACHINE" \
    --image-family debian-12 --image-project debian-cloud --boot-disk-size 20GB --tags dukaandost-web \
    --metadata startup-script='#!/bin/bash
set -e
if [ ! -f /swapfile ]; then fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile && echo "/swapfile none swap sw 0 0" >> /etc/fstab; fi
if ! command -v docker >/dev/null; then curl -fsSL https://get.docker.com | sh; fi
touch /var/lib/dukaandost-ready'
fi
IP=$(gcloud compute instances describe "$VM" --zone "$ZONE" --format='get(networkInterfaces[0].accessConfigs[0].natIP)')
DOMAIN="$(echo "$IP" | tr . -).sslip.io"
echo "   VM address: $IP  ->  https://$DOMAIN"

echo "4/6 Waiting for the VM to finish installing Docker (about 2 minutes)"
for i in $(seq 1 60); do
  gcloud compute ssh "$VM" --zone "$ZONE" --quiet --command 'test -f /var/lib/dukaandost-ready && docker --version' 2>/dev/null && break
  sleep 10
done

echo "5/6 Copying the app and the Google key"
SESSION_SECRET=$(python3 -c "import secrets;print(secrets.token_hex(32))")
DB_PASSWORD=$(python3 -c "import secrets;print(secrets.token_hex(16))")
TMP=$(mktemp -d)
sed -e "s|__DOMAIN__|$DOMAIN|g" -e "s|__DB_PASSWORD__|$DB_PASSWORD|" -e "s|__SESSION_SECRET__|$SESSION_SECRET|" deploy/env.template > "$TMP/.env"
# Plivo (phone call) settings are copied from your local .env ONLY when you run:  COPY_PLIVO=1 bash deploy/deploy_gcp.sh
if [ "${COPY_PLIVO:-0}" = 1 ] && [ -f .env ]; then grep -E '^(PLIVO_AUTH_ID|PLIVO_AUTH_TOKEN|PLIVO_PHONE_NUMBER)=' .env >> "$TMP/.env" || true; fi
tar --exclude=.venv --exclude=__pycache__ --exclude=.env --exclude=credentials --exclude=models --exclude=node_modules --exclude=dist --exclude='*.pyc' \
    -czf "$TMP/app.tgz" Dockerfile .dockerignore docker-compose.yml requirements.txt app dashboard db deploy frontend bot.py dealer_bot.py
gcloud compute scp --zone "$ZONE" --quiet "$TMP/app.tgz" "$TMP/.env" "$KEY" "$VM":/tmp/
gcloud compute ssh "$VM" --zone "$ZONE" --quiet --command '
  set -e; sudo mkdir -p /opt/dukaandost/credentials && cd /opt/dukaandost
  sudo tar xzf /tmp/app.tgz && sudo mv /tmp/.env .env
  sudo mv /tmp/google-service-account.json credentials/ && sudo chmod 600 .env credentials/google-service-account.json'
rm -rf "$TMP"

echo "6/6 Building and starting (the first build takes 5-10 minutes)"
gcloud compute ssh "$VM" --zone "$ZONE" --quiet --command 'cd /opt/dukaandost && sudo docker compose up -d --build'

cat <<EOT

==================================================================
 DukaanDost is starting. Give the Google team:

   URL:          https://$DOMAIN
   Register your owner account on the first screen (phone number + password); there is no separate access code.

 The HTTPS certificate takes about a minute the first time.
 Check logs:   gcloud compute ssh $VM --zone $ZONE --command 'cd /opt/dukaandost && sudo docker compose logs -f app'
 Stop to save credit:   gcloud compute instances stop $VM --zone $ZONE   (the URL changes after a restart)
==================================================================
EOT
