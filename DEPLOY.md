# Hosting DukaanDost on a Google Cloud VM

Gives you a public HTTPS link for the demo (app, frontend and PostgreSQL on one VM). It uses Google Cloud billing
(or your new-customer credit): see <https://cloud.google.com/free> and <https://cloud.google.com/compute/vm-instance-pricing>.

## One-time steps (about 15 minutes, mostly waiting)

1. In the Google Cloud project that owns `credentials/google-service-account.json`, make sure **billing is on**
   and the Vertex AI, Speech-to-Text and Text-to-Speech APIs are enabled (they already are if the app works locally).
2. Sign in with the Google account that owns that project:
   ```bash
   gcloud auth login
   ```
3. From the project folder:
   ```bash
   bash deploy/deploy_gcp.sh
   ```
   Press `y` when asked. It enables the Compute API, opens ports 80/443 and UDP (for voice), creates a Debian VM,
   copies the app and the key, and starts everything with Docker Compose (app + PostgreSQL + Caddy for HTTPS).
4. It prints the **URL** (`https://<ip>.sslip.io`). Open it and register an owner account (phone number + password).
   The app has its own login, so there is no separate access code. Dealer phone calls are OFF by default (no Plivo keys are copied). To turn them on, run
   `COPY_PLIVO=1 bash deploy/deploy_gcp.sh`; it sets `PUBLIC_BASE_URL` to this URL and copies your `PLIVO_*` values.

The default machine is `e2-medium` (4 GB, a few dollars a month while it runs; stop it when you are not demoing).
The free `e2-micro` (1 GB) is too small for the live voice model plus face matching.

## Before you share the link

- Set a **budget alert** on the Google project (Billing > Budgets). Anyone with the code can start voice calls.
- Use **demo data only** (the seeded shop). Do not enter real customers or real faces on a public demo.
- Tell testers the camera and mic must be allowed, and that face photos are stored on this server only.

## Operating it

```bash
gcloud compute ssh dukaandost --zone us-central1-a --command 'cd /opt/dukaandost && sudo docker compose logs -f app'
gcloud compute ssh dukaandost --zone us-central1-a --command 'cd /opt/dukaandost && sudo docker compose restart app'
gcloud compute instances stop dukaandost --zone us-central1-a      # stop billing; the public IP/URL changes on restart
gcloud compute instances delete dukaandost --zone us-central1-a    # remove everything
```

Re-running `deploy_gcp.sh` after code changes updates the files and rebuilds. It creates a new random access code each time.

## If something fails

- **Page does not load right after deploy:** wait 1-2 minutes for the HTTPS certificate, then check the logs above.
- **Page loads but the voice call never connects:** your network may block UDP. Add a TURN server to `ICE_SERVERS`
  in `/opt/dukaandost/.env` on the VM, then restart the app. Free options: Cloudflare Realtime TURN, Metered Open Relay.
- **Out of memory (app restarts):** use a bigger machine, e.g. `MACHINE=e2-standard-2`.
- **Dealer call does not start:** check `PLIVO_*` in `/opt/dukaandost/.env`; on a Plivo trial account the dealer's number must be verified.
- **Google 403/404 errors in the logs:** the three APIs or the Vertex AI User role are missing on the key's project.
