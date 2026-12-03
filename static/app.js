document.addEventListener('DOMContentLoaded', () => {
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
                // Si tienes un cajón de carrito abierto, opcionalmente puedes refrescarlo aquí
            } else {
                alert(datos.message || "No se pudo agregar el producto.");
            }
        } catch (error) {
            alert("Ocurrió un error al conectar con el servidor.");
        }
    });

    // Control de tema claro / oscuro (si aplica en tu interfaz)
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