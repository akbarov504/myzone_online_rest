# ============================================================
# GEVENT MONKEY PATCH — ENG MUHIM (1-QATORDA BO‘LISHI SHART)
# ============================================================
from gevent import monkey
monkey.patch_all()

# psycopg2 ni gevent bilan hamkor qilish (aks holda DB so'rovi butun serverni bloklaydi)
from psycogreen.gevent import patch_psycopg
patch_psycopg()

# ============================================================
# STANDARD IMPORTS
# ============================================================
import os
import logging
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS
from flasgger import Swagger
from flask_socketio import SocketIO

# ============================================================
# APP EXTENSIONS
# ============================================================
load_dotenv()

from models import db, bcrypt, jwt, migrate, limiter
from utils.utils import super_admin_create

# ============================================================
# ROUTES (BLUEPRINTS)
# ============================================================
from routes.auth_route import auth_bp
from routes.user_route import user_bp
from routes.type_route import type_bp
from routes.news_route import news_bp
from routes.course_route import course_bp
from routes.lesson_route import lesson_bp
from routes.language_route import language_bp
from routes.module_test_route import module_test_bp
from routes.lesson_test_route import lesson_test_bp
from routes.course_save_route import course_save_bp
from routes.certificate_route import certificate_bp
from routes.notification_route import notification_bp
from routes.course_module_route import course_module_bp
from routes.support_ticket_route import support_ticket_bp
from routes.meeting_lesson_route import meeting_lesson_bp
from routes.course_content_route import course_content_bp
from routes.lesson_material_route import lesson_material_bp
from routes.notification_user_route import notification_user_bp
from routes.user_payment_route import user_payment_bp
from routes.payment_route import payment_bp
from routes.analytics_route import analytics_bp

# ============================================================
# CREATE FLASK APP
# ============================================================
app = Flask(__name__)

# Nginx orqasida haqiqiy klient IP sini X-Forwarded-For dan olish.
# Busiz rate limit hamma foydalanuvchini bitta IP (127.0.0.1) deb hisoblaydi.
from werkzeug.middleware.proxy_fix import ProxyFix
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# ============================================================
# CONFIGURATION
# ============================================================
def _env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")

def _env_required(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Environment variable {name} is required (see .env.example)")
    return value

DEBUG = _env_bool("DEBUG", False)

app.config.update(
    DEBUG=DEBUG,

    # Flask-RESTful JWT xatolarini 500 ga aylantirmasligi uchun (yaroqsiz/eski token -> 401)
    PROPAGATE_EXCEPTIONS=True,

    # Security (hammasi environment orqali)
    SECRET_KEY=_env_required("SECRET_KEY"),
    JWT_SECRET_KEY=_env_required("JWT_SECRET_KEY"),
    JWT_ACCESS_TOKEN_EXPIRES=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", "10800")),

    # Database
    SQLALCHEMY_DATABASE_URI=_env_required("DATABASE_URL"),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SQLALCHEMY_ECHO=_env_bool("SQLALCHEMY_ECHO", False),
    SQLALCHEMY_ENGINE_OPTIONS={
        "pool_pre_ping": True,   # o'lgan ulanishni so'rovdan oldin tekshiradi
        "pool_recycle": 280,     # eskirgan ulanishlarni yangilaydi
        "pool_size": int(os.getenv("DB_POOL_SIZE", "10")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "20")),
        "pool_timeout": 30,
    },

    # Rate limit
    RATELIMIT_HEADERS_ENABLED=True,
    RATELIMIT_STRATEGY="moving-window",
)

if app.config["SQLALCHEMY_DATABASE_URI"].startswith("postgres"):
    # DB ulanishi/so'rovi osilib qolsa butun serverni ushlab turmasligi uchun
    app.config["SQLALCHEMY_ENGINE_OPTIONS"]["connect_args"] = {
        "connect_timeout": 10,
        "options": "-c statement_timeout=30000 -c idle_in_transaction_session_timeout=60000",
    }

CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

# ============================================================
# LOGGING
# ============================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
app.logger.setLevel(logging.INFO)

# ============================================================
# SWAGGER
# ============================================================
Swagger(app, template={
    "info": {
        "title": "My Zone Online API",
        "description": "API documentation for My Zone Online platform",
        "version": "1.1.0"
    }
})

# ============================================================
# CORS (SOCKET + API)
# ============================================================
CORS(
    app,
    resources={r"/*": {"origins": CORS_ORIGINS}},
    supports_credentials=True
)

# ============================================================
# RATE LIMITER
# ============================================================
limiter.init_app(app)

# ============================================================
# SOCKET.IO INITIALIZATION (YAGONA INSTANCE)
# ============================================================
socketio = SocketIO(
    app,
    cors_allowed_origins=CORS_ORIGINS if CORS_ORIGINS != ["*"] else "*",
    async_mode="gevent",
    logger=False,
    engineio_logger=False,
    ping_interval=25,
    ping_timeout=60,
)

# ============================================================
# INIT EXTENSIONS
# ============================================================
db.init_app(app)
bcrypt.init_app(app)
jwt.init_app(app)

# Yaroqsiz / eskirgan / yo'q token -> doim 401 (frontend login sahifasiga yo'naltirishi uchun)
@jwt.invalid_token_loader
def _invalid_token(reason):
    return {"message": "Invalid token", "result": None, "status_code": 401}, 401

@jwt.unauthorized_loader
def _missing_token(reason):
    return {"message": "Authorization token is missing", "result": None, "status_code": 401}, 401

@jwt.expired_token_loader
def _expired_token(jwt_header, jwt_payload):
    return {"message": "Token has expired", "result": None, "status_code": 401}, 401
migrate.init_app(app, db)

# ============================================================
# REGISTER BLUEPRINTS
# ============================================================
app.register_blueprint(auth_bp)
app.register_blueprint(user_bp)
app.register_blueprint(type_bp)
app.register_blueprint(news_bp)
app.register_blueprint(course_bp)
app.register_blueprint(lesson_bp)
app.register_blueprint(language_bp)
app.register_blueprint(module_test_bp)
app.register_blueprint(lesson_test_bp)
app.register_blueprint(course_save_bp)
app.register_blueprint(certificate_bp)
app.register_blueprint(notification_bp)
app.register_blueprint(course_module_bp)
app.register_blueprint(support_ticket_bp)
app.register_blueprint(meeting_lesson_bp)
app.register_blueprint(course_content_bp)
app.register_blueprint(lesson_material_bp)
app.register_blueprint(notification_user_bp)
app.register_blueprint(user_payment_bp)
app.register_blueprint(payment_bp)
app.register_blueprint(analytics_bp)

# ============================================================
# SOCKET HANDLERS (ALOHIDA FAYLDAN)
# ============================================================
from sockets.support_chat import register_socket_handlers
register_socket_handlers(socketio)

# ============================================================
# DB INIT + SUPER ADMIN
# ============================================================
with app.app_context():
    db.create_all()
    super_admin_create()

# ============================================================
# DIAGNOSTIKA: osilib qolgan so'rovlarni va event loop bloklanishini topish
# ============================================================
import time
import itertools
import gevent
from flask import g, request

_inflight = {}
_rid_counter = itertools.count(1)
SLOW_REQUEST_SECONDS = float(os.getenv("SLOW_REQUEST_SECONDS", "3"))

@app.before_request
def _track_request_start():
    g._rid = next(_rid_counter)
    _inflight[g._rid] = (time.time(), request.method, request.path)

@app.teardown_request
def _track_request_end(exc):
    started = _inflight.pop(getattr(g, "_rid", None), None)
    if started:
        duration = time.time() - started[0]
        if duration >= SLOW_REQUEST_SECONDS:
            app.logger.warning("SLOW REQUEST %.1fs %s %s", duration, started[1], started[2])

def _watchdog():
    """Har 5 soniyada: event loop kechikishi, 15s dan uzoq davom etayotgan so'rovlar, DB pool holati."""
    while True:
        t0 = time.monotonic()
        gevent.sleep(5)
        lag = time.monotonic() - t0 - 5
        if lag > 1:
            app.logger.warning("EVENT LOOP BLOCKED for %.1fs", lag)

        now = time.time()
        stuck = [(round(now - t), m, p) for t, m, p in list(_inflight.values()) if now - t > 15]
        if stuck:
            try:
                with app.app_context():
                    pool = db.engine.pool.status()
            except Exception as e:
                pool = f"pool status error: {e}"
            app.logger.warning("STUCK REQUESTS (%d): %s | DB pool: %s", len(stuck), stuck[:10], pool)

# ============================================================
# HEALTH CHECK
# ============================================================
@app.route("/health")
def health():
    return {
        "status": "ok",
        "service": "my-zone-online-backend"
    }, 200

# ============================================================
# MAIN ENTRY POINT
# ============================================================
if __name__ == "__main__":
    from pollings.transcoder_polling import resume_pending_transcodes
    resume_pending_transcodes(app)
    gevent.spawn(_watchdog)

    port = int(os.getenv("PORT", "8080"))
    app.logger.info("My Zone Online backend starting on 0.0.0.0:%s", port)

    socketio.run(
        app,
        host="0.0.0.0",
        port=port,
        debug=DEBUG,
        use_reloader=False,   # SHART (aks holda DB yozilmay qoladi)
    )
