import os
import uuid
import secrets
import base64
import io
<<<<<<< HEAD
import sqlite3
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
from functools import wraps
from urllib.parse import urlparse, quote
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta

load_dotenv()
<<<<<<< HEAD

from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.exceptions import HTTPException
=======
from werkzeug.middleware.proxy_fix import ProxyFix
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a

from flask import (
    Flask, render_template, request, redirect,
    url_for, abort, jsonify, session, flash
)

from pymongo import MongoClient, ReturnDocument, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError
from bson import ObjectId
import qrcode


# =====================================================
# CONFIGURACIÓN DE FLASK
# =====================================================

app = Flask(__name__)

# En local se permite ejecutar la tienda sin Atlas ni archivo .env. En Render,
# la ausencia de MONGO_URI sigue siendo un error de configuración explícito.
MONGO_URI = os.getenv("MONGO_URI", "").strip()
DATABASE_MODE = os.getenv("DATABASE_MODE", "auto").strip().lower()
IS_RENDER = bool(os.getenv("RENDER") or os.getenv("RENDER_SERVICE_ID") or os.getenv("RENDER_EXTERNAL_URL"))
PLACEHOLDER_URI = any(token in MONGO_URI.lower() for token in ("usuario", "contrasena", "cluster.mongodb.net", "<password>"))

if DATABASE_MODE not in {"auto", "local", "mongo"}:
    raise RuntimeError("DATABASE_MODE debe ser auto, local o mongo.")

if DATABASE_MODE == "mongo" and (not MONGO_URI or PLACEHOLDER_URI):
    raise RuntimeError("DATABASE_MODE=mongo requiere una MONGO_URI real de MongoDB Atlas.")

if DATABASE_MODE == "local":
    LOCAL_MODE = True
elif DATABASE_MODE == "mongo":
    LOCAL_MODE = False
elif IS_RENDER and MONGO_URI and not PLACEHOLDER_URI:
    LOCAL_MODE = False
else:
<<<<<<< HEAD
    # En una computadora local, auto significa SQLite aunque exista una URI de
    # Atlas en un .env antiguo. Para probar Atlas explícitamente usa DATABASE_MODE=mongo.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if IS_RENDER and (not MONGO_URI or PLACEHOLDER_URI):
        raise RuntimeError("Render no tiene MONGO_URI real. Configura Atlas y DATABASE_MODE=mongo.")
    LOCAL_MODE = True

secret_key = os.getenv("SECRET_KEY", "").strip()
if not secret_key:
    if LOCAL_MODE:
<<<<<<< HEAD
        # Clave de desarrollo fija para que las sesiones locales sobrevivan reinicios.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
        secret_key = "ecostore-local-only-secret-change-before-deploy-2026"
    else:
        raise RuntimeError("Falta SECRET_KEY en Render. Genera una clave privada y agrégala a Environment.")

app.secret_key = secret_key
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(not LOCAL_MODE and os.getenv("COOKIE_SECURE", "false").lower() == "true"),
)

# =====================================================
# BASE DE DATOS: ATLAS EN PRODUCCIÓN / SQLITE LOCAL PARA PROBAR
# =====================================================

if LOCAL_MODE:
    from local_store import LocalMongoClient

    cliente = LocalMongoClient(os.getenv("LOCAL_DB_PATH") or None)
    modo_base_datos = "LOCAL · SQLite de pruebas"
    app.logger.warning("Sneaker Store está en MODO LOCAL. Los datos se guardan en SQLite, no en MongoDB Atlas.")
else:
    cliente = MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=10000,
        tz_aware=True
    )
    modo_base_datos = "MongoDB Atlas"

base_datos = cliente[os.getenv("MONGO_DB", "tienda_tenis").strip() or "tienda_tenis"]

productos = base_datos["productos"]
reservas = base_datos["reservas"]
qr_campanas = base_datos["qr_campanas"]
ordenes = base_datos["ordenes"]

DURACION_RESERVA_MINUTOS = 5
<<<<<<< HEAD
APP_BASE_URL = (os.getenv("APP_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL", "")).strip().rstrip("/")
=======
DURACION_QR_TEMPORAL_MINUTOS = 2  # Tiempo de reserva temporal para el QR
APP_BASE_URL = os.getenv("APP_BASE_URL", "").strip().rstrip("/")
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a


# =====================================================
# ÍNDICES DE MONGODB
# =====================================================

try:
    reservas.create_index(
        [("reserva_id", 1), ("producto_id", 1)],
        unique=True
    )

    reservas.create_index("vence_en")

<<<<<<< HEAD
    # Los tokens promocionales pertenecen a qr_campanas, no a productos.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    qr_campanas.create_index("token", unique=True, name="qr_campaign_token_unique")
    qr_campanas.create_index([("created_at", DESCENDING)], name="qr_campaign_created_idx")
    ordenes.create_index("ticket_token", unique=True, name="order_ticket_token_unique")
    ordenes.create_index([("created_at", DESCENDING)], name="order_created_idx")

except PyMongoError:
    app.logger.exception("No se pudieron crear los índices.")

if LOCAL_MODE and productos.count_documents({}) == 0:
    productos_demo = [
        {"nombre": "Air Force 1 '07", "categoria": "Lifestyle", "estado": "Disponible", "existencias": 8, "precio": 2199.00, "imagen": "", "edicion_limitada": False, "reservadas": 0},
        {"nombre": "Adidas Samba OG", "categoria": "Clásicos", "estado": "Disponible", "existencias": 6, "precio": 2499.00, "imagen": "", "edicion_limitada": False, "reservadas": 0},
        {"nombre": "New Balance 550", "categoria": "Lifestyle", "estado": "Disponible", "existencias": 5, "precio": 2299.00, "imagen": "", "edicion_limitada": False, "reservadas": 0},
        {"nombre": "Jordan 1 Retro High · Limited", "categoria": "Edición limitada", "estado": "Disponible", "existencias": 2, "precio": 4299.00, "imagen": "", "edicion_limitada": True, "reservadas": 0},
        {"nombre": "Forum Low Special Drop", "categoria": "Edición limitada", "estado": "Disponible", "existencias": 3, "precio": 2899.00, "imagen": "", "edicion_limitada": True, "reservadas": 0},
    ]
    for producto_demo in productos_demo:
        productos.insert_one(producto_demo)


def es_admin():
    admin_username = os.getenv("ADMIN_USERNAME", "paolaloli").strip()
    return bool(session.get("admin_authenticated")) and session.get("admin_user") == admin_username


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not es_admin():
            flash("Inicia sesión como administrador para acceder a esta sección.", "error")
            return redirect(url_for("admin_login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def obtener_csrf_admin():
    if not session.get("csrf_admin"):
        session["csrf_admin"] = secrets.token_urlsafe(32)
    return session["csrf_admin"]


def obtener_csrf_login():
    if not session.get("csrf_admin_login"):
        session["csrf_admin_login"] = secrets.token_urlsafe(32)
    return session["csrf_admin_login"]


def validar_csrf_admin():
    enviado = request.form.get("csrf_token", "")
    guardado = session.get("csrf_admin", "")
    if not enviado or not guardado or not secrets.compare_digest(enviado, guardado):
        abort(400, description="La sesión administrativa expiró. Recarga el formulario e inténtalo de nuevo.")


@app.context_processor
def inyectar_estado_admin():
    conectado = es_admin()
    return {
        "es_admin": conectado,
        "csrf_admin_global": obtener_csrf_admin() if conectado else "",
        "modo_base_datos": modo_base_datos,
        "modo_local": LOCAL_MODE,
<<<<<<< HEAD
        "admin_usuario_configurado": os.getenv("ADMIN_USERNAME", "paolaloli").strip(),
=======
        "admin_usuario_configurado": os.getenv("ADMIN_USERNAME", "paolaa").strip(),
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
        "admin_password_local_default": LOCAL_MODE and os.getenv("ADMIN_PASSWORD", "9") == "9",
        "cart_count": cantidad_carrito_actual(),
    }


@app.after_request
def no_cache_qr_pages(response):
    if request.path.startswith(("/qr/", "/ticket/")):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    return response


# =====================================================
# FUNCIONES GENERALES
# =====================================================

def ahora_utc():
    return datetime.now(timezone.utc)


def obtener_reserva_id():
    if not session.get("reserva_id"):
        session["reserva_id"] = uuid.uuid4().hex
<<<<<<< HEAD

=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    return session["reserva_id"]


def asegurar_identidad_visitante():
<<<<<<< HEAD
    """Identificador anónimo de sesión para registrar quién ganó el canje."""
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if not session.get("qr_visitante_id"):
        session["qr_visitante_id"] = uuid.uuid4().hex
        session.permanent = True
    return session["qr_visitante_id"]


def obtener_csrf_qr():
<<<<<<< HEAD
    """Token CSRF para que un sitio externo no pueda consumir el QR por el visitante."""
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if not session.get("csrf_qr"):
        session["csrf_qr"] = secrets.token_urlsafe(32)
        session.permanent = True
    return session["csrf_qr"]


def es_tenis_limitado(producto):
<<<<<<< HEAD
    """Reconoce el nuevo campo y categorías antiguas que ya decían 'limitado'."""
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if bool((producto or {}).get("edicion_limitada", False)):
        return True
    categoria = str((producto or {}).get("categoria", "")).strip().lower()
    return "limitad" in categoria


<<<<<<< HEAD
def campana_agotada(campana):
    return (not campana) or (not campana.get("activa", True)) or int(campana.get("canjeos", 0)) >= int(campana.get("max_canjeos", 1))


def url_publica_qr(token):
    """En local usa el host de pruebas; en producción respeta APP_BASE_URL."""
=======
def liberar_qr_temporales_vencidos():
    ahora = ahora_utc()
    qr_campanas.update_many(
        {"qr_reservas_temporales.vence_en": {"$lte": ahora}},
        {"$pull": {"qr_reservas_temporales": {"vence_en": {"$lte": ahora}}}}
    )


def campana_agotada(campana):
    liberar_qr_temporales_vencidos()
    campana_actual = qr_campanas.find_one({"_id": campana["_id"]}) if "_id" in campana else campana
    if not campana_actual or not campana_actual.get("activa", True):
        return True
    
    canjeos_realizados = int(campana_actual.get("canjeos", 0))
    reservas_activas = len(campana_actual.get("qr_reservas_temporales", []))
    max_cupos = int(campana_actual.get("max_canjeos", 1))
    
    return (canjeos_realizados + reservas_activas) >= max_cupos


def url_publica_qr(token):
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    ruta = url_for("qr_publico", token=token)
    if not LOCAL_MODE and APP_BASE_URL:
        return f"{APP_BASE_URL}{ruta}"
    return request.url_root.rstrip("/") + ruta


def validar_url_imagen(url):
<<<<<<< HEAD

    url = url.strip()

    if not url:
        return ""

    if len(url) > 1000:
        abort(400, description="La URL de la imagen es demasiado larga.")

    try:
        partes = urlparse(url)

        if partes.scheme not in ("http", "https") or not partes.netloc:
            abort(
                400,
                description="La imagen debe tener una URL válida que comience con http:// o https://."
            )

    except ValueError:
        abort(400, description="La URL de la imagen no es válida.")

=======
    url = url.strip()
    if not url:
        return ""
    if len(url) > 1000:
        abort(400, description="La URL de la imagen es demasiado larga.")
    try:
        partes = urlparse(url)
        if partes.scheme not in ("http", "https") or not partes.netloc:
            abort(400, description="La imagen debe tener una URL válida que comience con http:// o https://.")
    except ValueError:
        abort(400, description="La URL de la imagen no es válida.")
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    return url


def liberar_reservas_vencidas():
    ahora = ahora_utc()
<<<<<<< HEAD

    # One-time compatibility migration: in older releases every item had a
    # five-minute hold. Convert active holds for regular models into persistent
    # cart lines and release their stock. Limited editions keep the countdown.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    activas = list(reservas.find({"estado": "activa", "vence_en": {"$gt": ahora}}))
    for item in activas:
        producto = productos.find_one({"_id": item.get("producto_id")})
        if not producto:
            reservas.delete_one({"_id": item["_id"]})
            continue
        if not es_tenis_limitado(producto):
            cantidad = int(item.get("cantidad", 1))
            with cliente.start_session() as mongo_session:
                with mongo_session.start_transaction():
                    cambio = reservas.update_one(
                        {"_id": item["_id"], "estado": "activa"},
                        {"$set": {"estado": "carrito", "vence_en": None, "stock_reservado": False, "es_limitado": False}},
                        session=mongo_session
                    )
                    if cambio.matched_count:
                        productos.update_one(
                            {"_id": producto["_id"], "reservadas": {"$gte": cantidad}},
                            {"$inc": {"reservadas": -cantidad}},
                            session=mongo_session
                        )

    vencidas = list(reservas.find({
        "estado": "activa",
        "vence_en": {"$lte": ahora_utc()}
    }))

    for candidata in vencidas:
<<<<<<< HEAD

        with cliente.start_session() as mongo_session:

            with mongo_session.start_transaction():

=======
        with cliente.start_session() as mongo_session:
            with mongo_session.start_transaction():
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
                eliminada = reservas.find_one_and_delete(
                    {
                        "_id": candidata["_id"],
                        "estado": "activa",
                        "vence_en": {"$lte": ahora_utc()}
                    },
                    session=mongo_session
                )
<<<<<<< HEAD

                if eliminada:

                    productos.update_one(
                        {"_id": eliminada["producto_id"]},
                        {
                            "$inc": {
                                "reservadas": -eliminada["cantidad"]
                            }
                        },
=======
                if eliminada:
                    productos.update_one(
                        {"_id": eliminada["producto_id"]},
                        {"$inc": {"reservadas": -eliminada["cantidad"]}},
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
                        session=mongo_session
                    )


def reservar_unidad(producto_id, reserva_id):
<<<<<<< HEAD
    """Add one unit to cart. Only limited editions hold stock for five minutes."""
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    oid = ObjectId(producto_id)
    producto_actual = productos.find_one({"_id": oid})
    if not producto_actual:
        return False, "Este modelo ya no está disponible."
    if producto_actual.get("estado", "Disponible") != "Disponible":
        return False, "Este modelo está marcado como agotado por la tienda."

    ahora = ahora_utc()
    limitado = es_tenis_limitado(producto_actual)
    item_actual = reservas.find_one({"reserva_id": reserva_id, "producto_id": oid})
    cantidad_actual = int((item_actual or {}).get("cantidad", 0))
    disponibles = int(producto_actual.get("existencias", 0)) - int(producto_actual.get("reservadas", 0))
    hold_legacy = bool((item_actual or {}).get("stock_reservado", (item_actual or {}).get("estado") == "activa"))

<<<<<<< HEAD
    # For an old regular-model reservation, its own hold is included in `reservadas`.
    # It can be converted into a normal cart line without losing the user's place.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    extra_quantity = 0 if limitado or hold_legacy else cantidad_actual
    if disponibles - extra_quantity <= 0:
        return False, "No quedan unidades disponibles para agregar."

    if limitado:
        vence = ahora + timedelta(minutes=DURACION_RESERVA_MINUTOS)
<<<<<<< HEAD
        # If an item was already in the regular cart and the admin later marks it
        # limited, reserve its existing quantity plus the new unit in one atomic step.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
        unidades_a_apartar = 1 if hold_legacy else cantidad_actual + 1
        with cliente.start_session() as mongo_session:
            with mongo_session.start_transaction():
                reservado = productos.find_one_and_update(
                    {"_id": oid, "$expr": {"$gte": [
                        {"$subtract": [{"$ifNull": ["$existencias", 0]}, {"$ifNull": ["$reservadas", 0]}]}, unidades_a_apartar
                    ]}},
                    {"$inc": {"reservadas": unidades_a_apartar}},
                    return_document=ReturnDocument.AFTER,
                    session=mongo_session
                )
                if reservado is None:
                    return False, "No quedan suficientes unidades para apartar esta edición limitada."
                reservas.update_one(
                    {"reserva_id": reserva_id, "producto_id": oid},
                    {"$inc": {"cantidad": 1}, "$set": {
                        "estado": "activa", "vence_en": vence,
                        "stock_reservado": True, "es_limitado": True
                    }, "$setOnInsert": {"creada_en": ahora}},
                    upsert=True, session=mongo_session
                )
        return True, "Edición limitada apartada por 5 minutos. Confirma tu pedido antes de que termine el contador."

<<<<<<< HEAD
    # Convert any legacy five-minute hold for a now-regular model into a normal
    # cart line, returning its held quantity to the available inventory.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if item_actual and hold_legacy:
        with cliente.start_session() as mongo_session:
            with mongo_session.start_transaction():
                productos.update_one(
                    {"_id": oid, "reservadas": {"$gte": cantidad_actual}},
                    {"$inc": {"reservadas": -cantidad_actual}},
                    session=mongo_session
                )
                reservas.update_one(
                    {"_id": item_actual["_id"]},
                    {"$inc": {"cantidad": 1}, "$set": {"estado": "carrito", "vence_en": None, "stock_reservado": False, "es_limitado": False}},
                    session=mongo_session
                )
        return True, "El modelo ya no es limitado: se agregó sin temporizador."

<<<<<<< HEAD
    # Regular models stay in the cart without a temporary stock hold.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    reservas.update_one(
        {"reserva_id": reserva_id, "producto_id": oid},
        {"$inc": {"cantidad": 1}, "$set": {
            "estado": "carrito", "vence_en": None,
            "stock_reservado": False, "es_limitado": False
        }, "$setOnInsert": {"creada_en": ahora}},
        upsert=True
    )
    return True, "Agregado al carrito. Los tenis normales no tienen temporizador de cinco minutos."


def obtener_items_carrito(reserva_id):
    if not reserva_id:
        return []
    liberar_reservas_vencidas()
    documentos = list(reservas.find({
        "reserva_id": reserva_id,
        "estado": {"$in": ["activa", "carrito"]}
    }))
    salida = []
    for item in documentos:
        producto = productos.find_one({"_id": item["producto_id"]})
        if not producto:
<<<<<<< HEAD
            # An admin may remove a regular-stock model while it sits in a cart.
            # Clean the orphaned line so checkout cannot get stuck.
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
            reservas.delete_one({"_id": item["_id"]})
            continue
        precio = round(float(producto.get("precio", 1299.00)), 2)
        cantidad = int(item.get("cantidad", 1))
        reservado = bool(item.get("stock_reservado", item.get("estado") == "activa"))
        salida.append({
            "id": str(producto["_id"]), "nombre": producto.get("nombre", "Tenis"),
            "categoria": producto.get("categoria", "Sneakers"), "imagen": producto.get("imagen", ""),
            "cantidad": cantidad, "precio": precio, "total": round(precio * cantidad, 2),
            "es_limitado": es_tenis_limitado(producto), "stock_reservado": reservado,
            "vence_iso": item.get("vence_en").isoformat() if reservado and item.get("vence_en") else None,
        })
    return salida


def resumen_carrito_actual():
<<<<<<< HEAD
    items = obtener_items_carrito(session.get("reserva_id"))
    return {"items": items, "count": sum(item["cantidad"] for item in items),
            "subtotal": round(sum(item["total"] for item in items), 2),
            "limited_count": sum(item["cantidad"] for item in items if item["es_limitado"])}
=======
    reserva_id = obtener_reserva_id()
    items = obtener_items_carrito(reserva_id)
    return {
        "productos": items,
        "items": items,
        "count": sum(item["cantidad"] for item in items),
        "subtotal": round(sum(item["total"] for item in items), 2),
        "limited_count": sum(item["cantidad"] for item in items if item["es_limitado"])
    }
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a


def cantidad_carrito_actual():
    try:
        return resumen_carrito_actual()["count"]
    except Exception:
        return 0


def obtener_csrf_checkout():
    if not session.get("csrf_checkout"):
        session["csrf_checkout"] = secrets.token_urlsafe(32)
    return session["csrf_checkout"]


def generar_qr_data_url(contenido):
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=3)
    qr.add_data(contenido)
    qr.make(fit=True)
    imagen = qr.make_image(fill_color="#111827", back_color="#ffffff")
    buffer = io.BytesIO()
    imagen.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


# =====================================================
# LECTURA Y VALIDACIÓN DE FORMULARIOS
# =====================================================

def leer_formulario(datos=None):
<<<<<<< HEAD

=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if datos is None:
        datos = request.form

    campos = ("nombre", "categoria", "estado")
<<<<<<< HEAD

    if any(
        not isinstance(datos.get(c, ""), str)
        for c in campos
    ):
=======
    if any(not isinstance(datos.get(c, ""), str) for c in campos):
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
        abort(400, description="Los campos deben contener texto.")

    nombre = datos.get("nombre", "").strip()
    categoria = datos.get("categoria", "").strip()
    estado = datos.get("estado", "").strip()

    if not nombre or not categoria or not estado:
<<<<<<< HEAD
        abort(
            400,
            description="Completa nombre, categoría y estado."
        )

    if len(nombre) > 80 or len(categoria) > 20:
        abort(
            400,
            description="Máximo: nombre 80 y categoría 20."
        )
=======
        abort(400, description="Completa nombre, categoría y estado.")

    if len(nombre) > 80 or len(categoria) > 20:
        abort(400, description="Máximo: nombre 80 y categoría 20.")
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a

    if estado not in ["Disponible", "Agotado"]:
        abort(400, description="Selecciona un estado válido.")

    try:
        existencias = int(datos.get("existencias", 10))
    except (ValueError, TypeError):
        abort(400, description="Las existencias deben ser un número.")

    if existencias < 0:
        abort(400, description="Las existencias no pueden ser negativas.")

    imagen = datos.get("imagen", "")
<<<<<<< HEAD

=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if not isinstance(imagen, str):
        abort(400, description="La imagen debe ser una URL de texto.")

    imagen = validar_url_imagen(imagen)
    try:
        precio = round(float(datos.get("precio", 1299)), 2)
    except (TypeError, ValueError):
        abort(400, description="El precio debe ser un número válido.")
    if precio <= 0 or precio > 1000000:
        abort(400, description="El precio debe ser mayor a cero y menor a $1,000,000 MXN.")
    limitado_raw = datos.get("edicion_limitada", False)
    edicion_limitada = limitado_raw is True or str(limitado_raw).strip().lower() in {"1", "true", "on", "si", "sí", "yes"}

    return {
        "nombre": nombre,
        "categoria": categoria,
        "estado": estado,
        "existencias": existencias,
        "precio": precio,
        "imagen": imagen,
        "edicion_limitada": edicion_limitada,
        "reservadas": 0
    }


def buscar_producto_tienda(id):
<<<<<<< HEAD

    if not ObjectId.is_valid(id):
        abort(404, description="La clave del producto no es válida.")

    prod = productos.find_one({
        "_id": ObjectId(id)
    })

    if prod is None:
        abort(404, description="Este producto ya no existe.")

=======
    if not ObjectId.is_valid(id):
        abort(404, description="La clave del producto no es válida.")

    prod = productos.find_one({"_id": ObjectId(id)})
    if prod is None:
        abort(404, description="Este producto ya no existe.")
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    return prod


# =====================================================
<<<<<<< HEAD
# SALUD DEL SERVICIO (RENDER / MONITOREO)
# =====================================================

@app.get("/health")
def health_check():
    try:
        if LOCAL_MODE:
            # A lightweight SQLite query confirms the local store is reachable.
            productos.count_documents({})
            database_name = "sqlite"
        else:
            cliente.admin.command("ping")
            database_name = "mongodb"
        return jsonify({"status": "ok", "database": database_name}), 200
    except (PyMongoError, sqlite3.Error):
        app.logger.exception("Health check: no se pudo consultar la base de datos.")
        return jsonify({"status": "unavailable", "message": "Database unavailable"}), 503


# =====================================================
# CATÁLOGO PRINCIPAL (QR PROMOCIONALES ADMINISTRADOS POR SEPARADO)
=======
# RUTAS PRINCIPALES
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
# =====================================================

@app.route("/")
def index():
    liberar_reservas_vencidas()
    lista_productos = list(productos.find().sort("nombre", 1))
    for producto in lista_productos:
        producto["disponibles"] = 0 if producto.get("estado") == "Agotado" else max(
            0, int(producto.get("existencias", 0)) - int(producto.get("reservadas", 0))
        )
        producto["edicion_limitada"] = es_tenis_limitado(producto)
        producto["id_str"] = str(producto["_id"])
        producto["precio"] = round(float(producto.get("precio", 1299.00)), 2)
        producto["campanas_activas"] = qr_campanas.count_documents({
            "producto_id": producto["_id"], "activa": True
        })
    return render_template("index.html", productos=lista_productos)


<<<<<<< HEAD
=======
@app.route("/producto/<id>")
def ver_detalle(id):
    liberar_reservas_vencidas()
    producto = buscar_producto_tienda(id)
    producto["id_str"] = str(producto["_id"])
    producto["disponibles"] = 0 if producto.get("estado") == "Agotado" else max(
        0, int(producto.get("existencias", 0)) - int(producto.get("reservadas", 0))
    )
    producto["edicion_limitada"] = es_tenis_limitado(producto)
    producto["precio"] = round(float(producto.get("precio", 1299.00)), 2)
    return render_template("detalle.html", producto=producto)


@app.route("/carrito")
def ver_carrito():
    liberar_reservas_vencidas()
    resumen = resumen_carrito_actual()
    return render_template("carrito.html", **resumen, csrf_token=obtener_csrf_checkout())


@app.route("/ayuda")
def ayuda():
    return render_template("ayuda.html")


>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
# =====================================================
# AGREGAR PRODUCTOS
# =====================================================

@app.route("/agregar", methods=["GET", "POST"])
@admin_required
def agregar():
<<<<<<< HEAD
    """Crea un nuevo modelo y devuelve mensajes claros si falla la base de datos."""
    csrf_token = obtener_csrf_admin()

    if request.method == "GET":
        return render_template("agregar.html", csrf_token=csrf_token)

    validar_csrf_admin()

    try:
        datos = leer_formulario()
        # Normaliza los valores de inventario para que Atlas y SQLite reciban
        # exactamente el mismo documento.
        datos["nombre"] = datos["nombre"].strip()
        datos["categoria"] = datos["categoria"].strip()
        datos["precio"] = round(float(datos["precio"]), 2)
        datos["existencias"] = int(datos["existencias"])
        datos["reservadas"] = 0
        datos["edicion_limitada"] = bool(datos.get("edicion_limitada", False))

        resultado = productos.insert_one(datos)
        if not getattr(resultado, "inserted_id", None):
            raise RuntimeError("La base de datos no devolvió el identificador del producto nuevo.")

        # insert_one solo devuelve inserted_id cuando el guardado fue confirmado
        # por la base de datos; evitamos una consulta extra que podría fallar
        # después de que el producto ya quedó guardado.
        producto_guardado = datos

    except (PyMongoError, sqlite3.Error) as error:
        app.logger.exception("No se pudo agregar un nuevo tenis al inventario.")
        flash(
            "No se pudo guardar el tenis. Revisa la conexión/permisos de la base de datos "
            "y vuelve a intentarlo. El formulario no se guardó.",
            "error"
        )
        return render_template("agregar.html", csrf_token=csrf_token), 503
    except (TypeError, ValueError, RuntimeError) as error:
        app.logger.exception("Los datos del nuevo producto no pudieron guardarse.")
        flash(f"No se pudo agregar el tenis: {error}", "error")
        return render_template("agregar.html", csrf_token=csrf_token), 400

    flash(
        f'“{producto_guardado.get("nombre", "Tenis nuevo")}” se agregó correctamente al catálogo.',
        "success"
    )
=======
    if request.method == "GET":
        return render_template("agregar.html", csrf_token=obtener_csrf_admin())
    validar_csrf_admin()
    datos = leer_formulario()
    productos.insert_one(datos)
    flash("Producto agregado correctamente. Para crear un QR promocional, entra al panel de administración.", "success")
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    return redirect(url_for("index"))


# =====================================================
# EDITAR PRODUCTOS
# =====================================================

@app.route("/editar/<id>", methods=["GET", "POST"])
@admin_required
def editar(id):
<<<<<<< HEAD

=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    prod = buscar_producto_tienda(id)
    prod["edicion_limitada"] = es_tenis_limitado(prod)

    if request.method == "POST":
<<<<<<< HEAD

        validar_csrf_admin()
        datos = leer_formulario()

        datos["existencias"] = max(
            prod.get("existencias", 0),
            datos["existencias"]
        )

        datos["reservadas"] = prod.get("reservadas", 0)

        productos.update_one(
            {"_id": prod["_id"]},
            {"$set": datos}
        )

        flash("Producto actualizado correctamente.", "success")

        return redirect(url_for("index"))

    return render_template(
        "editar.html",
        producto=prod,
        csrf_token=obtener_csrf_admin()
    )
=======
        validar_csrf_admin()
        datos = leer_formulario()
        datos["existencias"] = max(prod.get("existencias", 0), datos["existencias"])
        datos["reservadas"] = prod.get("reservadas", 0)
        productos.update_one({"_id": prod["_id"]}, {"$set": datos})
        flash("Producto actualizado correctamente.", "success")
        return redirect(url_for("index"))

    return render_template("editar.html", producto=prod, csrf_token=obtener_csrf_admin())
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a


# =====================================================
# ELIMINAR PRODUCTOS
# =====================================================

@app.route("/eliminar/<id>", methods=["POST"])
@admin_required
def eliminar(id):
<<<<<<< HEAD

    validar_csrf_admin()
    prod = buscar_producto_tienda(id)

    if prod.get("reservadas", 0) > 0:
        flash(
            "No puedes eliminar un producto que tiene reservas activas.",
            "error"
        )
        return redirect(url_for("index"))

    productos.delete_one({
        "_id": prod["_id"]
    })

    flash("Producto eliminado correctamente.", "success")

=======
    validar_csrf_admin()
    prod = buscar_producto_tienda(id)
    if prod.get("reservadas", 0) > 0:
        flash("No puedes eliminar un producto que tiene reservas activas.", "error")
        return redirect(url_for("index"))

    productos.delete_one({"_id": prod["_id"]})
    flash("Producto eliminado correctamente.", "success")
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    return redirect(url_for("index"))


# =====================================================
<<<<<<< HEAD
# RESERVAR PRODUCTOS (SOPORTA GET Y POST)
=======
# RESERVAR PRODUCTOS Y CARRITO
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
# =====================================================

@app.post("/carrito/agregar/<id>")
def carrito_agregar(id):
    liberar_reservas_vencidas()
    if not ObjectId.is_valid(id):
        return jsonify({"success": False, "message": "Producto no válido."}), 404
    reserva_id = obtener_reserva_id()
    ok, message = reservar_unidad(id, reserva_id)
    if not ok:
        return jsonify({"success": False, "message": message}), 409
    return jsonify({"success": True, "message": message, **resumen_carrito_actual()}), 200


@app.get("/api/carrito")
def api_carrito():
    return jsonify(resumen_carrito_actual())


@app.route("/reservar/<id>", methods=["GET", "POST"])
def reservar(id):
<<<<<<< HEAD
    """Compatibilidad con botones anteriores; ahora todos agregan al carrito."""
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    if request.method == "POST":
        return carrito_agregar(id)
    if not ObjectId.is_valid(id):
        abort(404)
    ok, message = reservar_unidad(id, obtener_reserva_id())
    flash(message, "success" if ok else "error")
    return redirect(url_for("ver_carrito" if ok else "index"))


<<<<<<< HEAD
# =====================================================
# QR PROMOCIONALES CON CUPOS
=======
@app.post("/carrito/eliminar/<producto_id>")
def carrito_eliminar(producto_id):
    reserva_id = obtener_reserva_id()
    if ObjectId.is_valid(producto_id):
        item = reservas.find_one({"reserva_id": reserva_id, "producto_id": ObjectId(producto_id)})
        if item:
            if item.get("stock_reservado") or item.get("estado") == "activa":
                cantidad = int(item.get("cantidad", 1))
                productos.update_one(
                    {"_id": ObjectId(producto_id), "reservadas": {"$gte": cantidad}},
                    {"$inc": {"reservadas": -cantidad}}
                )
            reservas.delete_one({"_id": item["_id"]})
    flash("Producto eliminado del carrito.", "success")
    return redirect(url_for("ver_carrito"))


@app.post("/finalizar-compra")
def finalizar_compra():
    reserva_id = obtener_reserva_id()
    items = obtener_items_carrito(reserva_id)
    if not items:
        flash("Tu carrito está vacío.", "error")
        return redirect(url_for("ver_carrito"))
    
    nombre_cliente = request.form.get("nombre_cliente", "").strip()
    correo_cliente = request.form.get("correo_cliente", "").strip()
    
    if not nombre_cliente:
        flash("Por favor ingresa tu nombre para el ticket.", "error")
        return redirect(url_for("ver_carrito"))

    ticket_token = secrets.token_urlsafe(16)
    subtotal = sum(item["total"] for item in items)
    
    ordenes.insert_one({
        "ticket_token": ticket_token,
        "nombre_cliente": nombre_cliente,
        "correo_cliente": correo_cliente,
        "items": items,
        "subtotal": subtotal,
        "created_at": ahora_utc()
    })
    
    reservas.delete_many({"reserva_id": reserva_id})
    session.pop("reserva_id", None)
    
    flash("¡Pedido confirmado con éxito! Aquí tienes tu ticket digital.", "success")
    return redirect(url_for("ver_ticket", token=ticket_token))


@app.get("/ticket/<token>")
def ver_ticket(token):
    orden = ordenes.find_one({"ticket_token": token})
    if not orden:
        abort(404, description="El ticket no existe o ya expiró.")
    
    url_ticket = request.url
    qr_data = generar_qr_data_url(url_ticket)
    
    return render_template("ticket.html", orden=orden, qr_data=qr_data)


# =====================================================
# QR PROMOCIONALES CON CUPOS Y TEMPORIZADOR
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
# =====================================================

@app.get("/qr/<token>")
def qr_publico(token):
<<<<<<< HEAD
    """Muestra la promoción asociada al QR, si todavía tiene lugares de canje."""
=======
    liberar_qr_temporales_vencidos()
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    campana = qr_campanas.find_one({"token": token})
    if not campana or not campana.get("activa", True):
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404

    producto = productos.find_one({"_id": campana["producto_id"]})
    if not producto:
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404

    visitante_id = asegurar_identidad_visitante()
<<<<<<< HEAD
    canje_previo = next((
        canje for canje in campana.get("canjes", [])
        if canje.get("visitante_id") == visitante_id
    ), None)
    if canje_previo:
        return render_template(
            "qr_canjeado.html", producto=producto, campana=campana,
            canje=canje_previo, repetido=True
        )

    if campana_agotada(campana):
        return render_template(
            "qr_usado.html", inicio_url=url_for("index"), campana=campana
        ), 410

    producto["es_limitado"] = es_tenis_limitado(producto)
    producto["edicion_limitada"] = producto["es_limitado"]
    restantes = max(0, int(campana.get("max_canjeos", 1)) - int(campana.get("canjeos", 0)))
    csrf_token = obtener_csrf_qr()
    return render_template(
        "qr_canjear.html", producto=producto, campana=campana,
        token=token, csrf_token=csrf_token, restantes=restantes
    )
=======
    
    canje_previo = next((canje for canje in campana.get("canjes", []) if canje.get("visitante_id") == visitante_id), None)
    if canje_previo:
        return render_template("qr_canjeado.html", producto=producto, campana=campana, canje=canje_previo, repetido=True)

    reservas_temporales = campana.get("qr_reservas_temporales", [])
    reserva_existente = next((r for r in reservas_temporales if r.get("visitante_id") == visitante_id), None)
    
    ahora = ahora_utc()
    if not reserva_existente:
        if campana_agotada(campana):
            return render_template("qr_usado.html", inicio_url=url_for("index"), campana=campana), 410
        
        vence_reserva = ahora + timedelta(minutes=DURACION_QR_TEMPORAL_MINUTOS)
        reserva_existente = {
            "visitante_id": visitante_id,
            "vence_en": vence_reserva
        }
        qr_campanas.update_one(
            {"_id": campana["_id"]},
            {"$push": {"qr_reservas_temporales": reserva_existente}}
        )

    producto["es_limitado"] = es_tenis_limitado(producto)
    producto["edicion_limitada"] = producto["es_limitado"]
    
    campana_actualizada = qr_campanas.find_one({"_id": campana["_id"]})
    ocupados = int(campana_actualizada.get("canjeos", 0)) + len(campana_actualizada.get("qr_reservas_temporales", []))
    restantes = max(0, int(campana.get("max_canjeos", 1)) - ocupados + 1)
    
    csrf_token = obtener_csrf_qr()
    vence_iso = reserva_existente["vence_en"].isoformat()
    
    return render_template("qr_canjear.html", producto=producto, campana=campana, token=token, csrf_token=csrf_token, restantes=restantes, vence_iso=vence_iso)
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a


@app.post("/qr/<token>/canjear")
def canjear_qr(token):
<<<<<<< HEAD
    """Canje con contador global y límite atómico de personas en MongoDB."""
=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
    csrf_enviado = request.form.get("csrf_token", "")
    csrf_guardado = session.get("csrf_qr", "")
    if not csrf_enviado or not csrf_guardado or not secrets.compare_digest(csrf_enviado, csrf_guardado):
        abort(400, description="La sesión del canje expiró. Vuelve a escanear el QR.")

<<<<<<< HEAD
    campana = qr_campanas.find_one({"token": token, "activa": True})
    if not campana:
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404

    visitante_id = asegurar_identidad_visitante()
    canje_previo = next((
        canje for canje in campana.get("canjes", [])
        if canje.get("visitante_id") == visitante_id
    ), None)
    producto = productos.find_one({"_id": campana["producto_id"]})
    if not producto:
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404
    if canje_previo:
        return render_template("qr_canjeado.html", producto=producto, campana=campana,
                               canje=canje_previo, repetido=True)

    ahora = ahora_utc()
    codigo_descuento = "TENIS-" + secrets.token_hex(4).upper()
    max_canjeos = int(campana.get("max_canjeos", 1))
    # One atomic MongoDB update: only one visitor can take the last available slot.
    canje = qr_campanas.find_one_and_update(
        {
            "_id": campana["_id"],
            "token": token,
            "activa": True,
            "canjes.visitante_id": {"$ne": visitante_id},
            "$expr": {"$lt": [
                {"$ifNull": ["$canjeos", 0]},
                {"$ifNull": ["$max_canjeos", 1]}
            ]},
        },
        {
            "$inc": {"canjeos": 1},
            "$push": {"canjes": {
                "visitante_id": visitante_id,
                "codigo_descuento": codigo_descuento,
                "canjeado_en": ahora,
            }},
        },
        return_document=ReturnDocument.AFTER,
    )

    if canje is None:
        campana_actual = qr_campanas.find_one({"token": token}) or campana
        canje_previo = next((
            item for item in campana_actual.get("canjes", [])
            if item.get("visitante_id") == visitante_id
        ), None)
        if canje_previo:
            return render_template("qr_canjeado.html", producto=producto, campana=campana_actual,
                                   canje=canje_previo, repetido=True)
        return render_template("qr_usado.html", inicio_url=url_for("index"),
                               campana=campana_actual), 410

    canje_nuevo = next((
        item for item in canje.get("canjes", [])
        if item.get("visitante_id") == visitante_id
    ), {"codigo_descuento": codigo_descuento, "canjeado_en": ahora})
    return render_template(
        "qr_canjeado.html", producto=producto, campana=canje,
        canje=canje_nuevo, repetido=False
    )


# =====================================================
# ADMINISTRACIÓN Y QR PROMOCIONALES
=======
    liberar_qr_temporales_vencidos()
    campana = qr_campanas.find_one({"token": token})
    if not campana or not campana.get("activa", True):
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404

    producto = productos.find_one({"_id": campana["producto_id"]})
    if not producto:
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404

    visitante_id = asegurar_identidad_visitante()
    
    canjes = campana.get("canjes", [])
    canje_previo = next((c for c in canjes if c.get("visitante_id") == visitante_id), None)
    if canje_previo:
        return render_template("qr_canjeado.html", producto=producto, campana=campana, canje=canje_previo, repetido=True)

    codigo_descuento = f"DESC-{secrets.token_hex(3).upper()}"
    nuevo_canje = {
        "visitante_id": visitante_id,
        "codigo_descuento": codigo_descuento,
        "canjeado_en": ahora_utc()
    }

    resultado = qr_campanas.update_one(
        {"token": token, "activa": True},
        {
            "$inc": {"canjeos": 1},
            "$push": {"canjes": nuevo_canje},
            "$pull": {"qr_reservas_temporales": {"visitante_id": visitante_id}}
        }
    )

    if resultado.modified_count == 0:
        return render_template("qr_usado.html", inicio_url=url_for("index"), campana=campana), 410

    producto["es_limitado"] = es_tenis_limitado(producto)
    producto["edicion_limitada"] = producto["es_limitado"]
    
    return render_template("qr_canjeado.html", producto=producto, campana=campana, canje=nuevo_canje, repetido=False)


# =====================================================
# RUTAS DE ADMINISTRADOR (LOGIN / QR / LOGOUT)
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
# =====================================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if es_admin():
        return redirect(url_for("admin_qr"))
<<<<<<< HEAD
    if request.method == "POST":
        enviado = request.form.get("csrf_token", "")
        guardado = session.get("csrf_admin_login", "")
        if not enviado or not guardado or not secrets.compare_digest(enviado, guardado):
            abort(400, description="La sesión de acceso expiró. Recarga el formulario.")
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        expected_user = os.getenv("ADMIN_USERNAME", "paolaloli").strip()
        expected_password = os.getenv("ADMIN_PASSWORD", "9" if LOCAL_MODE else "")
        if not expected_password:
            flash("Configura ADMIN_PASSWORD en las variables de entorno antes de iniciar sesión.", "error")
        elif secrets.compare_digest(username, expected_user) and secrets.compare_digest(password, expected_password):
            session["admin_authenticated"] = True
            session["admin_user"] = expected_user
            session.permanent = True
            session["csrf_admin"] = secrets.token_urlsafe(32)
            session.pop("csrf_admin_login", None)
            flash("Sesión administrativa iniciada.", "success")
            destino = request.args.get("next", "")
            destino_permitido = (destino.startswith("/admin/") or destino.startswith("/editar/") or destino == "/agregar")
            if not destino_permitido or destino.startswith("//") or "\\" in destino:
                destino = url_for("admin_qr")
            return redirect(destino)
        else:
            flash("Usuario o contraseña de administrador incorrectos.", "error")
    return render_template("admin_login.html", csrf_token=obtener_csrf_login())


@app.post("/admin/logout")
=======
    
    if request.method == "POST":
        usuario = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        
        admin_username = os.getenv("ADMIN_USERNAME", "paolaloli").strip()
        admin_password = os.getenv("ADMIN_PASSWORD", "9").strip()
        
        if usuario == admin_username and password == admin_password:
            session["admin_authenticated"] = True
            session["admin_user"] = admin_username
            flash("Sesión de administrador iniciada correctamente.", "success")
            destino = request.args.get("next") or url_for("admin_qr")
            return redirect(destino)
        else:
            flash("Usuario o contraseña de administrador incorrectos.", "error")
            
    return render_template("admin_login.html", csrf_token=obtener_csrf_login())


@app.route("/admin/logout", methods=["POST"])
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
@admin_required
def admin_logout():
    validar_csrf_admin()
    session.pop("admin_authenticated", None)
    session.pop("admin_user", None)
<<<<<<< HEAD
    session.pop("csrf_admin", None)
    flash("Sesión administrativa cerrada.", "success")
    return redirect(url_for("index"))


def preparar_campanas_admin():
    lista = list(qr_campanas.find().sort("created_at", DESCENDING))
    for campana in lista:
        producto = productos.find_one({"_id": campana.get("producto_id")})
        campana["producto_nombre"] = producto.get("nombre", "Producto eliminado") if producto else "Producto eliminado"
        campana["es_limitado"] = es_tenis_limitado(producto) if producto else False
        campana["restantes"] = max(0, int(campana.get("max_canjeos", 1)) - int(campana.get("canjeos", 0)))
        campana["url_publica"] = url_publica_qr(campana["token"])
        campana["imagen_qr"] = "https://api.qrserver.com/v1/create-qr-code/?size=220x220&data=" + quote(campana["url_publica"], safe="")
        campana["creado_texto"] = campana.get("created_at", ahora_utc()).strftime("%d/%m/%Y %H:%M UTC")
    return lista


=======
    flash("Has cerrado sesión como administrador.", "success")
    return redirect(url_for("index"))


>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
@app.route("/admin/qr", methods=["GET", "POST"])
@admin_required
def admin_qr():
    if request.method == "POST":
        validar_csrf_admin()
<<<<<<< HEAD
        producto_id = request.form.get("producto_id", "").strip()
        try:
            max_canjeos = int(request.form.get("max_canjeos", "1"))
            descuento = int(request.form.get("descuento_porcentaje", "10"))
        except (TypeError, ValueError):
            abort(400, description="El límite de personas y descuento deben ser números enteros.")
        if not ObjectId.is_valid(producto_id):
            abort(400, description="Selecciona un modelo de tenis válido.")
        if not 1 <= max_canjeos <= 10000:
            abort(400, description="El QR debe permitir entre 1 y 10,000 personas.")
        if not 1 <= descuento <= 90:
            abort(400, description="El descuento debe estar entre 1% y 90%.")
        producto = buscar_producto_tienda(producto_id)
        token = secrets.token_urlsafe(32)
        qr_campanas.insert_one({
            "token": token,
            "producto_id": producto["_id"],
            "descuento_porcentaje": descuento,
            "max_canjeos": max_canjeos,
            "canjeos": 0,
            "canjes": [],
            "activa": True,
            "created_by": session.get("admin_user", "admin"),
            "created_at": ahora_utc(),
        })
        flash(f"QR creado para {producto['nombre']}: {descuento}% de descuento, válido para {max_canjeos} persona(s).", "success")
        return redirect(url_for("admin_qr"))

    lista_productos = list(productos.find().sort("nombre", ASCENDING))
    for producto in lista_productos:
        producto["edicion_limitada"] = es_tenis_limitado(producto)
    campanas = preparar_campanas_admin()
    return render_template("admin_qr.html", productos=lista_productos, campanas=campanas,
                           csrf_token=obtener_csrf_admin())


@app.post("/admin/qr/<campaign_id>/limite")
@admin_required
def admin_actualizar_limite_qr(campaign_id):
    validar_csrf_admin()
    try:
        nuevo_limite = int(request.form.get("max_canjeos", ""))
    except (TypeError, ValueError):
        abort(400, description="Escribe un límite de canjes válido.")
    if not 1 <= nuevo_limite <= 10000:
        abort(400, description="El límite debe estar entre 1 y 10,000 personas.")
    if not ObjectId.is_valid(campaign_id):
        abort(404)
    campana = qr_campanas.find_one({"_id": ObjectId(campaign_id)})
    if not campana:
        abort(404, description="No se encontró el QR promocional.")
    usados = int(campana.get("canjeos", 0))
    if nuevo_limite < usados:
        flash(f"No puedes bajar el límite de {usados}; ya hay {usados} canjes confirmados.", "error")
    else:
        resultado = qr_campanas.update_one(
            {"_id": campana["_id"], "canjeos": {"$lte": nuevo_limite}},
            {"$set": {"max_canjeos": nuevo_limite}}
        )
        if resultado.modified_count:
            flash(f"Límite actualizado a {nuevo_limite} personas.", "success")
        else:
            actual = qr_campanas.find_one({"_id": campana["_id"]}) or campana
            flash(f"El límite no puede ser menor que los {actual.get('canjeos', 0)} canjes ya confirmados.", "error")
    return redirect(url_for("admin_qr"))


@app.post("/admin/qr/<campaign_id>/estado")
@admin_required
def admin_estado_qr(campaign_id):
    validar_csrf_admin()
    if not ObjectId.is_valid(campaign_id):
        abort(404)
    campana = qr_campanas.find_one({"_id": ObjectId(campaign_id)})
    if not campana:
        abort(404)
    nuevo_estado = not bool(campana.get("activa", True))
    qr_campanas.update_one({"_id": campana["_id"]}, {"$set": {"activa": nuevo_estado}})
    flash("QR promocional activado." if nuevo_estado else "QR promocional desactivado.", "success")
    return redirect(url_for("admin_qr"))


# =====================================================
# PÁGINA INDIVIDUAL DEL PRODUCTO
# =====================================================

@app.route("/producto/<id>")
def ver_producto(id):
    """Compatibilidad con enlaces antiguos: abre la ficha pública sin crear QR."""
    buscar_producto_tienda(id)
    return redirect(url_for("ver_detalle", id=id))


@app.route("/detalle/<id>")
def ver_detalle(id):
    liberar_reservas_vencidas()
    producto = buscar_producto_tienda(id)
    producto["edicion_limitada"] = es_tenis_limitado(producto)
    producto["disponibles"] = 0 if producto.get("estado") == "Agotado" else max(
        0, int(producto.get("existencias", 0)) - int(producto.get("reservadas", 0))
    )
    producto["precio"] = round(float(producto.get("precio", 1299.00)), 2)
    return render_template("producto.html", producto=producto)


# =====================================================
# PÁGINA DE AYUDA
# =====================================================

@app.route("/ayuda")
def ayuda():

    fecha = datetime.now().strftime("%d/%m/%Y")

    return render_template(
        "ayuda.html",
        fecha=fecha
    )


# =====================================================
# API: CONVERTIR PRODUCTO A JSON
# =====================================================

def producto_json(producto):

    return {
        "id": str(producto["_id"]),
        "nombre": producto["nombre"],
        "categoria": producto["categoria"],
        "estado": producto["estado"],
        "existencias": producto.get("existencias", 0),
        "precio": round(float(producto.get("precio", 1299.00)), 2),
        "reservadas": producto.get("reservadas", 0),
        "disponibles": 0 if producto.get("estado") == "Agotado" else max(
            0, int(producto.get("existencias", 0)) - int(producto.get("reservadas", 0))
        ),
        "imagen": producto.get("imagen", ""),
        "edicion_limitada": es_tenis_limitado(producto)
    }


def leer_json():

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        abort(400, description="Envía un objeto JSON válido.")

    return leer_formulario(datos)


# =====================================================
# API: LISTAR Y AGREGAR PRODUCTOS
# =====================================================

@app.route("/api/productos", methods=["GET", "POST"])
def api_productos():

    liberar_reservas_vencidas()

    if request.method == "POST":
        if not es_admin():
            abort(403, description="Solo el administrador puede agregar productos.")
        datos = leer_json()
        resultado = productos.insert_one(datos)

        producto = buscar_producto_tienda(
            str(resultado.inserted_id)
        )

        return jsonify(producto_json(producto)), 201

    lista = productos.find().sort("nombre", 1)

    return jsonify([
        producto_json(p) for p in lista
    ])


# =====================================================
# API: CONSULTAR, EDITAR Y ELIMINAR UN PRODUCTO
# =====================================================

@app.route("/api/productos/<id>", methods=["GET", "PUT", "DELETE"])
def api_producto(id):

    prod = buscar_producto_tienda(id)

    if request.method in {"PUT", "DELETE"} and not es_admin():
        abort(403, description="Solo el administrador puede modificar o eliminar productos.")

    if request.method == "PUT":

        datos = leer_json()

        datos["existencias"] = max(
            prod.get("existencias", 0),
            datos["existencias"]
        )

        datos["reservadas"] = prod.get("reservadas", 0)

        productos.update_one(
            {"_id": prod["_id"]},
            {"$set": datos}
        )

        return jsonify(
            producto_json(buscar_producto_tienda(id))
        )

    if request.method == "DELETE":

        if prod.get("reservadas", 0) > 0:
            return jsonify({
                "error": "El producto tiene reservas activas."
            }), 409

        productos.delete_one({
            "_id": prod["_id"]
        })

        return "", 204

    return jsonify(producto_json(prod))


# =====================================================
# CARRITO DE RESERVAS
# =====================================================

@app.route("/carrito")
def ver_carrito():
    resumen = resumen_carrito_actual()
    return render_template(
        "carrito.html", productos=resumen["items"], subtotal=resumen["subtotal"],
        csrf_token=obtener_csrf_checkout(), ahora=ahora_utc()
    )


@app.post("/carrito/eliminar/<producto_id>")
def carrito_eliminar(producto_id):
    enviado = request.form.get("csrf_token", "")
    guardado = session.get("csrf_checkout", "")
    if not enviado or not guardado or not secrets.compare_digest(enviado, guardado):
        abort(400, description="La sesión del carrito expiró. Actualiza la página e inténtalo de nuevo.")
    if not ObjectId.is_valid(producto_id):
        abort(404)
    reserva_id = session.get("reserva_id")
    if not reserva_id:
        return redirect(url_for("ver_carrito"))
    oid = ObjectId(producto_id)
    with cliente.start_session() as mongo_session:
        with mongo_session.start_transaction():
            eliminada = reservas.find_one_and_delete(
                {"reserva_id": reserva_id, "producto_id": oid, "estado": {"$in": ["activa", "carrito"]}},
                session=mongo_session
            )
            if eliminada and eliminada.get("stock_reservado", eliminada.get("estado") == "activa"):
                productos.update_one(
                    {"_id": oid}, {"$inc": {"reservadas": -int(eliminada.get("cantidad", 1))}},
                    session=mongo_session
                )
    flash("Producto eliminado del carrito y stock liberado cuando correspondía.", "success")
    return redirect(url_for("ver_carrito"))


@app.post("/carrito/finalizar")
def finalizar_compra():
    csrf_enviado = request.form.get("csrf_token", "")
    csrf_guardado = session.get("csrf_checkout", "")
    if not csrf_enviado or not csrf_guardado or not secrets.compare_digest(csrf_enviado, csrf_guardado):
        abort(400, description="La sesión del carrito expiró. Actualiza la página e inténtalo de nuevo.")

    liberar_reservas_vencidas()
    reserva_id = session.get("reserva_id")
    items = list(reservas.find({"reserva_id": reserva_id, "estado": {"$in": ["activa", "carrito"]}})) if reserva_id else []
    if not items:
        flash("Tu carrito está vacío o las reservas limitadas vencieron.", "error")
        return redirect(url_for("ver_carrito"))

    nombre_cliente = request.form.get("nombre_cliente", "").strip()[:90]
    correo_cliente = request.form.get("correo_cliente", "").strip()[:140]
    if not nombre_cliente:
        flash("Escribe el nombre para emitir tu ticket.", "error")
        return redirect(url_for("ver_carrito"))

    order_token = secrets.token_urlsafe(30)
    order_code = "SNK-" + secrets.token_hex(4).upper()
    order_lines = []
    total = 0.0
    now = ahora_utc()

    class CheckoutConflict(Exception):
        pass

    try:
        with cliente.start_session() as mongo_session:
            with mongo_session.start_transaction():
                # Reload the cart while holding the DB transaction.
                current_items = list(reservas.find({"reserva_id": reserva_id, "estado": {"$in": ["activa", "carrito"]}}, session=mongo_session))
                if not current_items:
                    raise CheckoutConflict("Tu carrito está vacío o las reservas vencieron.")

                for item in current_items:
                    product = productos.find_one({"_id": item["producto_id"]}, session=mongo_session)
                    if not product:
                        raise CheckoutConflict("Uno de los modelos ya no existe. Actualiza tu carrito.")
                    if product.get("estado", "Disponible") != "Disponible":
                        raise CheckoutConflict(f"{product.get('nombre')} está marcado como agotado. Quita ese modelo del carrito.")
                    qty = int(item.get("cantidad", 1))
                    limited = es_tenis_limitado(product)
                    holds_stock = bool(item.get("stock_reservado", item.get("estado") == "activa"))
                    if limited:
                        if item.get("estado") != "activa" or not item.get("vence_en") or item["vence_en"] <= now:
                            raise CheckoutConflict(f"La reserva limitada de {product.get('nombre')} venció. Agrégala nuevamente si sigue disponible.")
                        updated = productos.update_one(
                            {"_id": product["_id"], "existencias": {"$gte": qty}, "reservadas": {"$gte": qty}},
                            {"$inc": {"existencias": -qty, "reservadas": -qty}}, session=mongo_session
                        )
                    elif holds_stock:
                        # Legacy reservation created before V3: consume its held inventory.
                        updated = productos.update_one(
                            {"_id": product["_id"], "existencias": {"$gte": qty}, "reservadas": {"$gte": qty}},
                            {"$inc": {"existencias": -qty, "reservadas": -qty}}, session=mongo_session
                        )
                    else:
                        updated = productos.update_one(
                            {"_id": product["_id"], "$expr": {"$gte": [
                                {"$subtract": [{"$ifNull": ["$existencias", 0]}, {"$ifNull": ["$reservadas", 0]}]}, qty
                            ]}},
                            {"$inc": {"existencias": -qty}}, session=mongo_session
                        )
                    if not updated.matched_count:
                        raise CheckoutConflict(f"No hay stock suficiente de {product.get('nombre')}. Quita ese modelo o ajusta la cantidad.")

                    price = round(float(product.get("precio", 1299.00)), 2)
                    line_total = round(price * qty, 2)
                    total = round(total + line_total, 2)
                    order_lines.append({
                        "producto_id": str(product["_id"]), "nombre": product.get("nombre", "Tenis"),
                        "categoria": product.get("categoria", "Sneakers"), "imagen": product.get("imagen", ""),
                        "cantidad": qty, "precio_unitario": price, "total": line_total,
                        "edicion_limitada": limited
                    })

                orders_doc = {
                    "ticket_token": order_token, "codigo_orden": order_code,
                    "cliente_nombre": nombre_cliente, "cliente_correo": correo_cliente,
                    "items": order_lines, "subtotal": total, "total": total,
                    "moneda": "MXN", "estado": "confirmado", "metodo_pago": "pago_al_recoger / demostración",
                    "created_at": now
                }
                ordenes.insert_one(orders_doc, session=mongo_session)
                for item in current_items:
                    reservas.delete_one({"_id": item["_id"]}, session=mongo_session)
    except CheckoutConflict as error:
        flash(str(error), "error")
        return redirect(url_for("ver_carrito"))
    except (PyMongoError, sqlite3.Error):
        app.logger.exception("Checkout: error de base de datos; la transacción fue cancelada.")
        flash(
            "No pudimos guardar tu pedido por un problema temporal de la base de datos. "
            "Tu carrito se conserva; inténtalo de nuevo en un momento.",
            "error"
        )
        return redirect(url_for("ver_carrito"))
    except Exception:
        app.logger.exception("Checkout: error inesperado al finalizar la compra.")
        flash(
            "No se pudo completar el pedido. No confirmes el pago todavía; "
            "tu carrito permanece disponible para volver a intentarlo.",
            "error"
        )
        return redirect(url_for("ver_carrito"))

    session.pop("reserva_id", None)
    session.pop("csrf_checkout", None)
    flash("Pedido confirmado. Tu ticket con QR está listo.", "success")
    return redirect(url_for("ticket_compra", token=order_token))


@app.get("/ticket/<token>")
def ticket_compra(token):
    pedido = ordenes.find_one({"ticket_token": token})
    if not pedido:
        abort(404, description="No encontramos ese ticket.")
    url_ticket = (APP_BASE_URL + url_for("ticket_compra", token=token)) if (not LOCAL_MODE and APP_BASE_URL) else request.url
    try:
        qr_data = generar_qr_data_url(url_ticket)
    except Exception:
        # The order is already saved. Keep the ticket accessible even if QR image rendering fails.
        app.logger.exception("Ticket %s guardado, pero falló la generación de su imagen QR.", pedido.get("codigo_orden", token))
        qr_data = ""
    return render_template("ticket.html", pedido=pedido, qr_data=qr_data, url_ticket=url_ticket)


# =====================================================
# MANEJO DE ERRORES
# =====================================================

@app.errorhandler(PyMongoError)
def error_mongo(error):

    app.logger.exception("Error de MongoDB")

    mensaje = "No fue posible conectar con la base de datos."

    if request.path.startswith("/api/"):
        return jsonify({"error": mensaje}), 503

    return render_template(
        "error.html",
        mensaje=mensaje
    ), 503


@app.errorhandler(sqlite3.Error)
def error_sqlite(error):
    app.logger.exception("Error de SQLite en %s", request.path)
    mensaje = "La base de datos local no pudo completar la operación. Cierra otras instancias e inténtalo de nuevo."
    if request.path.startswith("/api/"):
        return jsonify({"error": mensaje}), 503
    return render_template("error.html", mensaje=mensaje), 503


@app.errorhandler(500)
def error_interno(error):
    original = getattr(error, "original_exception", None)
    if original is not None:
        app.logger.error(
            "Error interno 500 en %s",
            request.path,
            exc_info=(type(original), original, original.__traceback__)
        )
    else:
        app.logger.error("Error interno 500 en %s: %s", request.path, error)
    mensaje = "Ocurrió un problema al procesar la solicitud. Vuelve al catálogo e inténtalo nuevamente."
    if request.path.startswith("/api/"):
        return jsonify({"error": mensaje}), 500
    return render_template("error.html", mensaje=mensaje), 500


@app.errorhandler(Exception)
def error_no_controlado(error):
    # Keep Flask's intentional 4xx responses intact; style unexpected failures.
    if isinstance(error, HTTPException):
        return error
    app.logger.exception("Excepción no controlada en %s", request.path)
    mensaje = "Ocurrió un problema inesperado. Tu pedido no se confirmó; vuelve al carrito e inténtalo nuevamente."
    if request.path.startswith("/api/"):
        return jsonify({"error": mensaje}), 500
    return render_template("error.html", mensaje=mensaje), 500


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(405)
def error_peticion(error):

    if request.path.startswith("/api/"):

        return jsonify({
            "error": error.description
        }), error.code

    return render_template(
        "error.html",
        mensaje=error.description
    ), error.code


# =====================================================
# INICIAR SERVIDOR
# =====================================================

if __name__ == "__main__":

    puerto = int(os.environ.get("PORT", 5000))
    if LOCAL_MODE:
        print("\n🧪 SNEAKER STORE - MODO LOCAL (SQLite)")
        print(f"Base local: {getattr(cliente, 'path', 'instance/tienda_tenis.local.sqlite3')}")
        print(f"Catálogo: http://127.0.0.1:{puerto}")
        print(f"Admin: http://127.0.0.1:{puerto}/admin/login | usuario: paolaloli | contraseña: 9\n")

    app.run(
        host="0.0.0.0",
        port=puerto,
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        use_reloader=False
    )
=======
        producto_id = request.form.get("producto_id")
        descuento_porcentaje = request.form.get("descuento_porcentaje")
        max_canjeos = request.form.get("max_canjeos")
        
        token = secrets.token_urlsafe(8)
        qr_campanas.insert_one({
            "token": token,
            "producto_id": ObjectId(producto_id) if ObjectId.is_valid(producto_id) else producto_id,
            "descuento_porcentaje": float(descuento_porcentaje) if descuento_porcentaje else 20,
            "max_canjeos": int(max_canjeos) if max_canjeos else 1,
            "canjeos": 0,
            "qr_reservas_temporales": [],
            "activa": True,
            "created_at": ahora_utc()
        })
        flash("¡Campaña QR creada con éxito!", "success")
        return redirect(url_for("admin_qr"))

    try:
        campanas = list(qr_campanas.find().sort("created_at", -1))
    except Exception:
        campanas = list(qr_campanas.find())

    for c in campanas:
        c["id_str"] = str(c["_id"])
        c["url_publica"] = url_publica_qr(c["token"])
        try:
            c["qr_data_url"] = generar_qr_data_url(c["url_publica"])
            c["imagen_qr"] = c["qr_data_url"]
        except Exception:
            c["qr_data_url"] = ""
            c["imagen_qr"] = ""
        
        c["es_limitado"] = es_tenis_limitado(productos.find_one({"_id": c.get("producto_id")}))
        prod_obj = productos.find_one({"_id": c.get("producto_id")})
        c["producto_nombre"] = prod_obj.get("nombre", "Tenis") if prod_obj else "Tenis"
        c["descuento_porcentaje"] = c.get("descuento_porcentaje", 20)
        c["restantes"] = max(0, int(c.get("max_canjeos", 1)) - int(c.get("canjeos", 0)))
        c["creado_texto"] = c.get("created_at").strftime("%d/%m/%Y") if c.get("created_at") else ""
    
    lista_productos = list(productos.find().sort("nombre", 1))
    for p in lista_productos:
        p["id_str"] = str(p["_id"])
        p["edicion_limitada"] = es_tenis_limitado(p)
        
    return render_template("admin_qr.html", campanas=campanas, productos=lista_productos, csrf_token=obtener_csrf_admin())


@app.post("/admin/qr/limite/<campaign_id>")
@admin_required
def admin_actualizar_limite_qr(campaign_id):
    validar_csrf_admin()
    nuevo_limite = request.form.get("max_canjeos")
    if nuevo_limite and nuevo_limite.isdigit():
        qr_campanas.update_one(
            {"_id": ObjectId(campaign_id) if ObjectId.is_valid(campaign_id) else campaign_id},
            {"$set": {"max_canjeos": int(nuevo_limite)}}
        )
        flash("Límite de canjes actualizado correctamente.", "success")
    else:
        flash("El límite ingresado no es válido.", "error")
    return redirect(url_for("admin_qr"))


@app.post("/admin/qr/estado/<campaign_id>")
@admin_required
def admin_estado_qr(campaign_id):
    validar_csrf_admin()
    campana = qr_campanas.find_one({"_id": ObjectId(campaign_id) if ObjectId.is_valid(campaign_id) else campaign_id})
    if campana:
        nuevo_estado = not campana.get("activa", True)
        qr_campanas.update_one(
            {"_id": campana["_id"]},
            {"$set": {"activa": nuevo_estado}}
        )
        flash("Estado de la campaña actualizado correctamente.", "success")
    else:
        flash("La campaña no existe.", "error")
    return redirect(url_for("admin_qr"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
