import os
import uuid
import secrets
import base64
import io
from functools import wraps
from urllib.parse import urlparse, quote
from dotenv import load_dotenv
from datetime import datetime, timezone, timedelta

load_dotenv()
from werkzeug.middleware.proxy_fix import ProxyFix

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
    if IS_RENDER and (not MONGO_URI or PLACEHOLDER_URI):
        raise RuntimeError("Render no tiene MONGO_URI real. Configura Atlas y DATABASE_MODE=mongo.")
    LOCAL_MODE = True

secret_key = os.getenv("SECRET_KEY", "").strip()
if not secret_key:
    if LOCAL_MODE:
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
DURACION_QR_TEMPORAL_MINUTOS = 2  # Tiempo de reserva temporal para el QR
APP_BASE_URL = os.getenv("APP_BASE_URL", "").strip().rstrip("/")


# =====================================================
# ÍNDICES DE MONGODB
# =====================================================

try:
    reservas.create_index(
        [("reserva_id", 1), ("producto_id", 1)],
        unique=True
    )

    reservas.create_index("vence_en")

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
        "admin_usuario_configurado": os.getenv("ADMIN_USERNAME", "paolaa").strip(),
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
    return session["reserva_id"]


def asegurar_identidad_visitante():
    if not session.get("qr_visitante_id"):
        session["qr_visitante_id"] = uuid.uuid4().hex
        session.permanent = True
    return session["qr_visitante_id"]


def obtener_csrf_qr():
    if not session.get("csrf_qr"):
        session["csrf_qr"] = secrets.token_urlsafe(32)
        session.permanent = True
    return session["csrf_qr"]


def es_tenis_limitado(producto):
    if bool((producto or {}).get("edicion_limitada", False)):
        return True
    categoria = str((producto or {}).get("categoria", "")).strip().lower()
    return "limitad" in categoria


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
    ruta = url_for("qr_publico", token=token)
    if not LOCAL_MODE and APP_BASE_URL:
        return f"{APP_BASE_URL}{ruta}"
    return request.url_root.rstrip("/") + ruta


def validar_url_imagen(url):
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
    return url


def liberar_reservas_vencidas():
    ahora = ahora_utc()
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
        with cliente.start_session() as mongo_session:
            with mongo_session.start_transaction():
                eliminada = reservas.find_one_and_delete(
                    {
                        "_id": candidata["_id"],
                        "estado": "activa",
                        "vence_en": {"$lte": ahora_utc()}
                    },
                    session=mongo_session
                )
                if eliminada:
                    productos.update_one(
                        {"_id": eliminada["producto_id"]},
                        {"$inc": {"reservadas": -eliminada["cantidad"]}},
                        session=mongo_session
                    )


def reservar_unidad(producto_id, reserva_id):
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

    extra_quantity = 0 if limitado or hold_legacy else cantidad_actual
    if disponibles - extra_quantity <= 0:
        return False, "No quedan unidades disponibles para agregar."

    if limitado:
        vence = ahora + timedelta(minutes=DURACION_RESERVA_MINUTOS)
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
    reserva_id = obtener_reserva_id()
    items = obtener_items_carrito(reserva_id)
    return {
        "productos": items,
        "items": items,
        "count": sum(item["cantidad"] for item in items),
        "subtotal": round(sum(item["total"] for item in items), 2),
        "limited_count": sum(item["cantidad"] for item in items if item["es_limitado"])
    }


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
    if datos is None:
        datos = request.form

    campos = ("nombre", "categoria", "estado")
    if any(not isinstance(datos.get(c, ""), str) for c in campos):
        abort(400, description="Los campos deben contener texto.")

    nombre = datos.get("nombre", "").strip()
    categoria = datos.get("categoria", "").strip()
    estado = datos.get("estado", "").strip()

    if not nombre or not categoria or not estado:
        abort(400, description="Completa nombre, categoría y estado.")

    if len(nombre) > 80 or len(categoria) > 20:
        abort(400, description="Máximo: nombre 80 y categoría 20.")

    if estado not in ["Disponible", "Agotado"]:
        abort(400, description="Selecciona un estado válido.")

    try:
        existencias = int(datos.get("existencias", 10))
    except (ValueError, TypeError):
        abort(400, description="Las existencias deben ser un número.")

    if existencias < 0:
        abort(400, description="Las existencias no pueden ser negativas.")

    imagen = datos.get("imagen", "")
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
    if not ObjectId.is_valid(id):
        abort(404, description="La clave del producto no es válida.")

    prod = productos.find_one({"_id": ObjectId(id)})
    if prod is None:
        abort(404, description="Este producto ya no existe.")
    return prod


# =====================================================
# RUTAS PRINCIPALES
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


# =====================================================
# AGREGAR PRODUCTOS
# =====================================================

@app.route("/agregar", methods=["GET", "POST"])
@admin_required
def agregar():
    if request.method == "GET":
        return render_template("agregar.html", csrf_token=obtener_csrf_admin())
    validar_csrf_admin()
    datos = leer_formulario()
    productos.insert_one(datos)
    flash("Producto agregado correctamente. Para crear un QR promocional, entra al panel de administración.", "success")
    return redirect(url_for("index"))


# =====================================================
# EDITAR PRODUCTOS
# =====================================================

@app.route("/editar/<id>", methods=["GET", "POST"])
@admin_required
def editar(id):
    prod = buscar_producto_tienda(id)
    prod["edicion_limitada"] = es_tenis_limitado(prod)

    if request.method == "POST":
        validar_csrf_admin()
        datos = leer_formulario()
        datos["existencias"] = max(prod.get("existencias", 0), datos["existencias"])
        datos["reservadas"] = prod.get("reservadas", 0)
        productos.update_one({"_id": prod["_id"]}, {"$set": datos})
        flash("Producto actualizado correctamente.", "success")
        return redirect(url_for("index"))

    return render_template("editar.html", producto=prod, csrf_token=obtener_csrf_admin())


# =====================================================
# ELIMINAR PRODUCTOS
# =====================================================

@app.route("/eliminar/<id>", methods=["POST"])
@admin_required
def eliminar(id):
    validar_csrf_admin()
    prod = buscar_producto_tienda(id)
    if prod.get("reservadas", 0) > 0:
        flash("No puedes eliminar un producto que tiene reservas activas.", "error")
        return redirect(url_for("index"))

    productos.delete_one({"_id": prod["_id"]})
    flash("Producto eliminado correctamente.", "success")
    return redirect(url_for("index"))


# =====================================================
# RESERVAR PRODUCTOS Y CARRITO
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
    if request.method == "POST":
        return carrito_agregar(id)
    if not ObjectId.is_valid(id):
        abort(404)
    ok, message = reservar_unidad(id, obtener_reserva_id())
    flash(message, "success" if ok else "error")
    return redirect(url_for("ver_carrito" if ok else "index"))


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
# =====================================================

@app.get("/qr/<token>")
def qr_publico(token):
    liberar_qr_temporales_vencidos()
    campana = qr_campanas.find_one({"token": token})
    if not campana or not campana.get("activa", True):
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404

    producto = productos.find_one({"_id": campana["producto_id"]})
    if not producto:
        return render_template("qr_no_valido.html", inicio_url=url_for("index")), 404

    visitante_id = asegurar_identidad_visitante()
    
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


@app.post("/qr/<token>/canjear")
def canjear_qr(token):
    csrf_enviado = request.form.get("csrf_token", "")
    csrf_guardado = session.get("csrf_qr", "")
    if not csrf_enviado or not csrf_guardado or not secrets.compare_digest(csrf_enviado, csrf_guardado):
        abort(400, description="La sesión del canje expiró. Vuelve a escanear el QR.")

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
# =====================================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if es_admin():
        return redirect(url_for("admin_qr"))
    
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
@admin_required
def admin_logout():
    validar_csrf_admin()
    session.pop("admin_authenticated", None)
    session.pop("admin_user", None)
    flash("Has cerrado sesión como administrador.", "success")
    return redirect(url_for("index"))


@app.route("/admin/qr", methods=["GET", "POST"])
@admin_required
def admin_qr():
    if request.method == "POST":
        validar_csrf_admin()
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