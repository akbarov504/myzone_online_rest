# My Zone Online Rest

Flask + Socket.IO (gevent) backend. PostgreSQL loyihadan tashqarida turadi.

## Docker bilan ishga tushirish
```bash
cp .env.example .env            # qiymatlarni to'ldiring (SECRET_KEY, JWT_SECRET_KEY, DATABASE_URL)
# service_account.json va transcoder_service_account.json fayllarini loyiha papkasiga qo'ying
docker compose up -d --build
docker compose logs -f app
```
Server: `http://localhost:8080`, health: `/health`, Swagger: `/apidocs`.

Konteyner `network_mode: host` bilan ishlaydi, shuning uchun serverdagi PostgreSQL ga
`DATABASE_URL` da `127.0.0.1` orqali ulaning (Docker tarmog'i uchun maxsus sozlash shart emas).

## Kunlik cron (active_term kamaytirish)
```bash
0 0 * * * cd /path/to/my_zone_rest && docker compose exec -T app python utils/decrease_active_term.py
```

## Docker'siz
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env && python app.py
```
