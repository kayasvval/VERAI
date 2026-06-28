# VERAI Premium - VDS Deployment

This project runs as a FastAPI web app and can be deployed to a Linux VDS with `gunicorn + uvicorn worker + nginx`.

## 1) Server setup

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx
```

## 2) Project setup

```bash
sudo mkdir -p /var/www/verai
sudo chown -R $USER:$USER /var/www/verai
# copy project files into /var/www/verai
cd /var/www/verai
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with real values:
- `OPENAI_API_KEY`
- `JWT_SECRET`
- `ALLOWED_ORIGINS`
- `ALLOWED_HOSTS`

## 3) Run app (manual test)

```bash
source /var/www/verai/venv/bin/activate
gunicorn -k uvicorn.workers.UvicornWorker -w 2 -b 127.0.0.1:8001 main:app
```

Check:
- `http://SERVER_IP/healthz` (after nginx setup) or `http://127.0.0.1:8001/healthz` locally on server

## 4) Systemd service

```bash
sudo cp deploy/verai.service /etc/systemd/system/verai.service
sudo systemctl daemon-reload
sudo systemctl enable verai
sudo systemctl start verai
sudo systemctl status verai
```

## 5) Nginx reverse proxy

```bash
sudo cp deploy/nginx-verai.conf /etc/nginx/sites-available/verai
sudo ln -s /etc/nginx/sites-available/verai /etc/nginx/sites-enabled/verai
sudo nginx -t
sudo systemctl restart nginx
```

Then point your domain DNS A record to the VDS IP.

## 6) HTTPS (recommended)

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

## Notes

- App now uses env-based production settings from `app/core/config.py`.
- CORS and trusted hosts are controlled by `.env`.
- Uploaded images are stored in `/var/www/verai/uploads`.
