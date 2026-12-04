<<<<<<< HEAD
=======
<<<<<<< HEAD
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
# PAOLA SNEAKERS · Storefront + Limited Drops + QR Tickets

Aplicación de tienda de tenis con Flask, inventario, promociones QR administradas, carrito lateral, reservas temporales exclusivas para ediciones limitadas y tickets de compra con QR.

## Qué incluye esta versión

- Catálogo rediseñado, con búsqueda rápida y filtro de ediciones limitadas.
- Se eliminó la sección introductoria «Inicio / Cómo funciona» de la portada y el enlace «Ayuda» de la navegación.
- Acceso directo al administrador desde el botón de corona del encabezado; el panel conserva sus funciones de productos y promociones QR.
- Botón de modo claro / oscuro visible desde la tienda y el administrador. La preferencia se conserva en el navegador.
- Carrito lateral sin desenfoque de fondo, con control deslizante para ajustar su ancho (320–760 px); el tamaño elegido se conserva en el navegador.
- Usuario admin predeterminado: `paolaloli`.
- Contraseña solicitada: `9` (muy débil; se recomienda cambiarla por una contraseña larga antes de hacer público el sitio).
- Precios en MXN al crear o editar modelos. Productos antiguos sin precio usan $1,299 MXN como valor de transición hasta que el admin los edite.
- Carrito lateral en la esquina, con contador, modelos agregados, subtotal y acceso a «Finalizar compra».
- Carrito completo con nombre del cliente, resumen y confirmación del pedido.
- Ticket digital con código de orden y QR verificable mediante una URL pública `/ticket/<token>`.
- Las ediciones limitadas apartan existencias durante cinco minutos. Si no se confirma dentro de ese tiempo, la reserva se elimina y se libera stock.
- Los modelos normales se agregan al carrito sin temporizador ni reserva temporal. Su stock se valida y descuenta al confirmar el pedido.
- El QR de ticket es distinto de los QR promocionales que administra el panel de campañas.
- El pedido se almacena en MongoDB Atlas en la colección `ordenes`; en local, se guarda junto con los demás documentos SQLite del almacén local.

## 1. Probar en Visual Studio Code (SQLite local)

No necesitas Atlas para probar la tienda. En Windows haz doble clic en `INICIAR_LOCAL.bat`, o ejecuta en PowerShell desde esta carpeta:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
$env:DATABASE_MODE="local"
$env:COOKIE_SECURE="false"
py app.py
```

Abre `http://127.0.0.1:5000`.

**Acceso admin local:**

- Usuario: `paolaloli`
- Contraseña: `9`
- Panel de QR: `/admin/qr`

Los productos, las reservas, las campañas QR y las órdenes se conservan en `instance/tienda_tenis.local.sqlite3`. Para iniciar con una base vacía, detén Flask y elimina ese archivo.

## 2. Cómo funciona el carrito

### Modelos normales

Al pulsar el botón `+`, el producto aparece en el carrito lateral. No se aparta físicamente ni comienza un temporizador. Permanece en el carrito hasta quitarlo o confirmar el pedido. En el checkout se valida que todavía exista stock y se descuenta al confirmar.

### Ediciones limitadas

Al pulsar `+`, se aparta una unidad y aumenta el contador de `reservadas`. El carrito y el panel lateral muestran la cuenta atrás de cinco minutos. Puedes confirmar el pedido antes de que llegue a cero. Cuando vence, la aplicación elimina esa línea y devuelve la unidad a existencias disponibles. La limpieza se ejecuta al consultar la aplicación, el carrito o el inventario; no requiere un cron externo.

### Confirmación y ticket

El botón `Finalizar compra` abre `/carrito`. Ahí se revisan los pares y el subtotal, se escribe el nombre para el ticket y se pulsa `Confirmar pedido`. La operación comprueba el stock dentro de una transacción, descuenta las existencias, elimina las reservas y crea una orden. Después abre un ticket con código `SNK-XXXXXXXX` y un QR que lleva a su página de validación.

**Importante sobre pagos:** esta versión registra y confirma el pedido, pero no cobra tarjetas ni integra una pasarela de pago. El ticket indica que el pago se coordina directamente con la tienda. Para cobrar en línea habría que integrar Stripe, Mercado Pago u otro proveedor con sus claves privadas.

## 3. Panel admin y tema

Pulsa el botón con la corona en el encabezado para entrar a `/admin/login` con `paolaloli` / `9` en modo local (o con las variables `ADMIN_USERNAME` / `ADMIN_PASSWORD` en Render). Tras iniciar sesión, la misma corona abre el panel de administración. Desde ahí puedes agregar/editar/eliminar modelos y gestionar promociones QR, sus descuentos y límites de canje. El botón de tema claro/oscuro está disponible tanto en la tienda como en el panel; la preferencia es local al navegador.

El admin puede agregar modelos, establecer precio, existencias, imagen y marcar «edición limitada». Desde «Promociones QR» puede crear campañas con descuento y máximo de canjes, ver contadores y administrar los QR promocionales.

## 4. Variables para Render + MongoDB Atlas

<<<<<<< HEAD
El archivo `.env.example` incluye la variable `MONGO_URI` con una URI de ejemplo. Para pruebas manuales, copia `.env.example` a `.env` y reemplaza `USUARIO`, `CONTRASENA` y `CLUSTER` por los datos reales de MongoDB Atlas. No subas el archivo `.env` real a GitHub.

En local, `DATABASE_MODE=auto` usa SQLite si no estás en Render; también puedes forzar `DATABASE_MODE=local`. Para conectar esta computadora a Atlas, usa `DATABASE_MODE=mongo` con una URI real.

=======
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
En Render crea un Web Service desde GitHub con:

| Configuración | Valor |
|---|---|
| Runtime | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:app --workers 2 --threads 4 --timeout 120` |
<<<<<<< HEAD
| Health check path | `/health` |
=======
| Health check path | `/` |
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a

En **Environment** configura estas variables:

| Key | Value |
|---|---|
| `DATABASE_MODE` | `mongo` |
<<<<<<< HEAD
| `MONGO_URI` | Tu cadena de conexión real de MongoDB Atlas (no la URI de ejemplo) |
=======
| `MONGO_URI` | Tu cadena de conexión real de MongoDB Atlas |
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
| `MONGO_DB` | `tienda_tenis` |
| `SECRET_KEY` | Una clave aleatoria larga y privada (Render puede generarla desde `render.yaml`) |
| `ADMIN_USERNAME` | `paolaloli` |
| `ADMIN_PASSWORD` | `9` (valor solicitado; muy débil, cámbialo por una contraseña larga al publicar) |
| `APP_BASE_URL` | `https://TU-SERVICIO.onrender.com` |
| `COOKIE_SECURE` | `true` |

<<<<<<< HEAD
`render.yaml` ya prepara el servicio, instala dependencias, genera `SECRET_KEY` automáticamente y solicita los secretos `MONGO_URI`, `ADMIN_PASSWORD` y `APP_BASE_URL`. El endpoint `/health` comprueba la disponibilidad de la base de datos y no expone credenciales. Completa esos valores en Render. La URI de Atlas no se incluye en este ZIP.
=======
`render.yaml` ya prepara el servicio, instala dependencias, genera `SECRET_KEY` automáticamente y solicita los secretos `MONGO_URI`, `ADMIN_PASSWORD` y `APP_BASE_URL`. Completa esos valores en Render. La URI de Atlas no se incluye en este ZIP.
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a

### Obtener MONGO_URI

En MongoDB Atlas abre tu clúster → **Connect** → **Drivers** → copia la URI de Python. Reemplaza usuario, contraseña y clúster por los datos reales. En Atlas configura un usuario de base de datos y Network Access para el servicio.

<<<<<<< HEAD
Nunca subas el archivo `.env` real, una URI con credenciales reales ni la base local a GitHub. El `.gitignore` excluye `.env` y otros archivos de entorno privados, pero conserva `.env.example`; también excluye `instance/` y SQLite.
=======
Nunca subas el archivo `.env`, la URI de Atlas ni la base local a GitHub. El `.gitignore` excluye `.env`, `instance/` y SQLite.
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a

## 5. Colecciones de MongoDB

La aplicación utiliza:

- `productos`: modelos, precios, existencias, reservado y marca de edición limitada.
- `reservas`: artículos del carrito; los limitados tienen `estado=activa`, `vence_en` y `stock_reservado=true`; los regulares tienen `estado=carrito` y `stock_reservado=false`.
- `qr_campanas`: promociones generadas por el administrador.
- `ordenes`: pedidos confirmados, detalle histórico, total, código y token del ticket QR.

Los índices se crean automáticamente al iniciar la aplicación.

## 6. Comprobaciones sugeridas

1. Agrega un modelo normal y comprueba que entra al mini carrito sin temporizador.
2. Agrega una edición limitada y comprueba que comienza en 05:00.
3. Entra al carrito completo y confirma el pedido antes de que expire.
4. Comprueba que aparece el ticket con QR y que se puede abrir su página de validación.
5. Agrega otra edición limitada y deja vencer el temporizador; comprueba que desaparezca y se libere stock.
6. Intenta comprar un modelo regular después de que otro navegador agote el inventario; el checkout debe rechazarlo por falta de stock.
7. Entra como `paolaloli`, cambia el tema claro/oscuro y recarga; debe recordar la elección.
<<<<<<< HEAD
8. Entra como administrador y pulsa «＋ Agregar nuevos tenis» desde el panel QR. Llena modelo, categoría, precio y existencias; guarda y verifica que aparezca en el catálogo.
9. Crea una campaña promocional QR desde el panel y confirma que sigue teniendo su contador de canjes independiente del QR del ticket.
=======
8. Crea una campaña promocional QR desde el panel y confirma que sigue teniendo su contador de canjes independiente del QR del ticket.
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a

## Seguridad

La contraseña `9` se implementó porque fue solicitada, pero no es segura para una tienda publicada. Antes de difundir la URL, cambia `ADMIN_PASSWORD` en Render por una contraseña larga, única y no reutilizada. Los QR de tickets contienen tokens aleatorios de alta entropía; trátalos como enlaces privados del pedido.
<<<<<<< HEAD


## Correcciones de estabilidad

- Se corrigieron referencias antiguas a `url_for('inicio')`; la ruta de catálogo real se llama `index`.
- El checkout ahora captura errores de MongoDB y SQLite, registra el detalle técnico en el log del servidor y conserva el carrito para reintentar.
- El ticket permanece visible aunque falle la generación de la imagen QR después de que el pedido ya quedó guardado.
- Se añadió `/health` como comprobación de disponibilidad de la base de datos para Render.


## Corrección del error al mostrar el ticket

Se corrigió una incompatibilidad de Jinja con diccionarios en `templates/ticket.html`: el acceso `pedido.items` podía resolver el método `dict.items` en lugar de la clave de artículos. Ahora se usa `pedido["items"]`. Como el pedido se inserta antes de cargar la página del ticket, revisa la colección `ordenes` antes de repetir compras que previamente mostraron un 500.

También se corrigieron referencias antiguas de navegación, se añadieron manejadores de errores para SQLite/MongoDB y una comprobación de base de datos en `/health`.
=======
=======
# Demostracion QR con Flask y MongoDB Atlas

Proyecto para mostrar como un codigo QR abre la ficha de un registro guardado en MongoDB Atlas. Esta version esta preparada para ejecutarse en Visual Studio Code, subirse a GitHub y desplegarse en Render.

## Lo unico que debes cambiar

Cada equipo debe colocar su propia cadena de conexion en la variable `MONGO_URI`.

```env
MONGO_URI=mongodb+srv://USUARIO:CONTRASENA@CLUSTER.mongodb.net/?retryWrites=true&w=majority
```

El proyecto ya utiliza:

- Base de datos: `catalogo_qr`
- Coleccion: `productos`
- Comando de Render: `gunicorn app:app`
- Variable del puerto: `PORT`

## 1. Preparar MongoDB Atlas

1. Entra a MongoDB Atlas.
2. Abre tu proyecto y tu cluster.
3. En **Database Access**, crea o revisa un usuario con contrasena.
4. En **Network Access**, agrega las direcciones de salida de Render o el acceso autorizado por el docente.
5. En el cluster, presiona **Connect**.
6. Selecciona **Drivers** o **Connect your application**.
7. Selecciona Python y copia la cadena completa.
8. Sustituye `<password>` por la contrasena real del usuario.

No compartas la cadena de conexion y no la publiques en GitHub.

## 2. Ejecutar en Visual Studio Code

Abre la carpeta del proyecto y abre **Terminal > Nueva terminal**.

### macOS o Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
cp .env.example .env
```

### Windows

```bash
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Abre el archivo `.env` y reemplaza solamente el valor de `MONGO_URI`.

Despues ejecuta:

```bash
python3 app.py
```

En Windows tambien puedes usar:

```bash
python app.py
```

Abre en el navegador:

```text
http://127.0.0.1:5000
```

La primera vez, la aplicacion crea automaticamente cuatro documentos en la coleccion `productos`.

## 3. Demostracion

1. Abre una ficha desde el catalogo.
2. Regresa y cambia la disponibilidad.
3. Abre nuevamente la misma ficha.
4. Comprueba que el QR conserva la direccion, pero la ficha muestra el dato actualizado.
5. Agrega un nuevo registro.
6. Revisa en Atlas que el documento aparezca en `catalogo_qr > productos`.
7. Prueba una direccion inexistente para observar el mensaje de control.

## 4. Subir a GitHub

Sube todos los archivos excepto `.env`. El archivo `.gitignore` ya evita que las credenciales se agreguen por accidente.

## 5. Desplegar en Render

En Render crea un **Web Service** desde el repositorio de GitHub.

| Configuracion | Valor |
|---|---|
| Language | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn app:app` |

En **Environment** agrega:

| Variable | Valor |
|---|---|
| `MONGO_URI` | Cadena completa de MongoDB Atlas |
| `MONGO_DB` | `catalogo_qr` |
| `SECRET_KEY` | Una frase larga y privada |

Guarda los cambios y realiza el despliegue.

## 6. QR en el celular

En la computadora, `localhost` solamente funciona en esa misma computadora. Para escanear el QR con un celular, utiliza la aplicacion publicada en Render.

Si el QR publicado no contiene la direccion correcta, agrega en Render:

```env
APP_BASE_URL=https://nombre-de-tu-aplicacion.onrender.com
```

## Como adaptarlo a otro proyecto

Los alumnos pueden cambiar los productos por:

- Libros.
- Equipos.
- Eventos.
- Habitaciones.
- Servicios.
- Pedidos.
- Reservaciones.

La idea se conserva: cada documento tiene un `_id`, ese identificador forma una direccion y el QR abre la ficha correspondiente.

## Errores frecuentes

### Aparece la pantalla "Agrega la conexion"

Falta crear el archivo `.env` o no se escribio `MONGO_URI`.

### Atlas no permite la conexion

Revisa usuario, contrasena y Network Access. Si la contrasena contiene caracteres especiales, utiliza una contrasena alfanumerica para la practica o codifica esos caracteres correctamente.

### Render inicia, pero la verificacion falla

Comprueba que `MONGO_URI` exista en **Environment** y que Atlas permita las direcciones de salida de Render.

### El QR no aparece

La imagen QR se obtiene de `api.qrserver.com`; se necesita conexion a Internet.
>>>>>>> 150d60bed925ca25b454baac690115d27c5f4675
>>>>>>> 5c84d768cba7ea0b05ffc97ff6d180659b057a2a
