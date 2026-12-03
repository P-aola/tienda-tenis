document.addEventListener('DOMContentLoaded', () => {
    const cartDrawer = document.getElementById('cartDrawer');
    const cartBackdrop = document.getElementById('cartBackdrop');
    const cartTrigger = document.getElementById('cartTrigger');
    const cartClose = document.getElementById('cartClose');

    function abrirCarrito() {
        if (cartDrawer) {
            cartDrawer.classList.add('open');
            cartDrawer.setAttribute('aria-hidden', 'false');
        }
        if (cartBackdrop) {
            cartBackdrop.removeAttribute('hidden');
        }
    }

    function cerrarCarrito() {
        if (cartDrawer) {
            cartDrawer.classList.remove('open');
            cartDrawer.setAttribute('aria-hidden', 'true');
        }
        if (cartBackdrop) {
            cartBackdrop.setAttribute('hidden', '');
        }
    }

    if (cartTrigger) {
        cartTrigger.addEventListener('click', abrirCarrito);
    }
    if (cartClose) {
        cartClose.addEventListener('click', cerrarCarrito);
    }
    if (cartBackdrop) {
        cartBackdrop.addEventListener('click', cerrarCarrito);
    }

    // Manejador para agregar productos al carrito desde los botones del catálogo
    document.addEventListener('click', async function(e) {
        const btn = e.target.closest('[data-add-cart]');
        if (!btn) return;
        
        const productoId = btn.getAttribute('data-add-cart');
        try {
            const respuesta = await fetch(`/carrito/agregar/${productoId}`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });
            const datos = await respuesta.json();
            
            if (datos.success) {
                const cartCountElem = document.getElementById('cartCount');
                if (cartCountElem) {
                    cartCountElem.textContent = datos.count;
                }
                const drawerCount = document.getElementById('drawerCount');
                if (drawerCount) {
                    drawerCount.textContent = datos.count;
                }
                const drawerSubtotal = document.getElementById('drawerSubtotal');
                if (drawerSubtotal && datos.subtotal !== undefined) {
                    drawerSubtotal.textContent = `$${datos.subtotal.toFixed(2)} MXN`;
                }

                // Abrir el carrito automáticamente al agregar el producto
                abrirCarrito();
            } else {
                alert(datos.message || "No se pudo agregar el producto.");
            }
        } catch (error) {
            alert("Ocurrió un error al conectar con el servidor.");
        }
    });

    // Control de tema claro / oscuro
    const themeToggle = document.getElementById('themeToggle');
    if (themeToggle) {
        themeToggle.addEventListener('click', () => {
            const html = document.documentElement;
            const currentTheme = html.getAttribute('data-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            html.setAttribute('data-theme', newTheme);
        });
    }
});