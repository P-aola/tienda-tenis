<<<<<<< HEAD
(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const money = value => new Intl.NumberFormat('es-MX', { style: 'currency', currency: 'MXN' }).format(Number(value || 0));
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));

  const drawer = $('#cartDrawer');
  const backdrop = $('#cartBackdrop');
  const trigger = $('#cartTrigger');

  function openCart() {
    if (!drawer || !backdrop) return;
    drawer.classList.add('open');
    drawer.setAttribute('aria-hidden', 'false');
    backdrop.hidden = false;
    trigger?.setAttribute('aria-expanded', 'true');
    document.body.classList.add('drawer-open');
    loadCart();
  }
  function closeCart() {
    if (!drawer || !backdrop) return;
    drawer.classList.remove('open');
    drawer.setAttribute('aria-hidden', 'true');
    backdrop.hidden = true;
    trigger?.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('drawer-open');
  }

  let drawerTimer = null;
  function startDrawerTimers() {
    if (drawerTimer) clearInterval(drawerTimer);
    const nodes = $$('[data-drawer-expiry]');
    if (!nodes.length) return;
    const update = () => {
      let needsRefresh = false;
      nodes.forEach(node => {
        const distance = new Date(node.dataset.drawerExpiry).getTime() - Date.now();
        if (distance <= 0) { node.textContent = 'EXPIRÓ'; needsRefresh = true; return; }
        const mm = Math.floor(distance / 60000), ss = Math.floor((distance % 60000) / 1000);
        node.textContent = `${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}`;
        node.classList.toggle('urgent', distance < 60000);
      });
      if (needsRefresh) setTimeout(loadCart, 1000);
    };
    update();
    drawerTimer = setInterval(update, 1000);
  }

  function renderDrawer(data) {
    const count = Number(data.count || 0);
    const countNode = $('#cartCount'), drawerCount = $('#drawerCount'), total = $('#drawerSubtotal'), container = $('#drawerItems');
    if (countNode) { countNode.textContent = count; countNode.classList.toggle('has-items', count > 0); }
    if (drawerCount) drawerCount.textContent = count;
    if (total) total.textContent = money(data.subtotal);
    if (!container) return;
    if (!data.items?.length) {
      container.innerHTML = `<div class="drawer-empty"><span>⌑</span><b>Tu carrito está esperando.</b><small>Agrega tu próximo par favorito.</small></div>`;
      return;
    }
    container.innerHTML = data.items.map(item => `
      <article class="drawer-item">
        <div class="drawer-item-visual">${item.imagen ? `<img src="${escapeHtml(item.imagen)}" alt="">` : '<span>👟</span>'}</div>
        <div class="drawer-item-copy"><b>${escapeHtml(item.nombre)}</b><small>${item.cantidad} × ${money(item.precio)}</small>
          ${item.stock_reservado && item.vence_iso ? `<span class="drawer-expiry">⏱ Apartado · <b data-drawer-expiry="${escapeHtml(item.vence_iso)}">05:00</b></span>` : '<span class="drawer-no-expiry">✓ Sin temporizador</span>'}
        </div><strong>${money(item.total)}</strong>
      </article>`).join('');
    startDrawerTimers();
  }

  async function loadCart() {
    try {
      const response = await fetch('/api/carrito', { headers: { 'Accept': 'application/json' }, cache: 'no-store' });
      if (!response.ok) return;
      renderDrawer(await response.json());
    } catch (error) { console.warn('No se pudo actualizar el carrito', error); }
  }

  async function addToCart(id, button) {
    if (!id || button?.disabled) return;
    if (button) { button.disabled = true; button.classList.add('is-loading'); }
    try {
      const response = await fetch(`/carrito/agregar/${encodeURIComponent(id)}`, {
        method: 'POST', headers: { 'Accept': 'application/json', 'X-Requested-With': 'fetch' }
      });
      const data = await response.json();
      if (!response.ok || !data.success) throw new Error(data.message || 'No se pudo agregar el producto.');
      renderDrawer(data);
      openCart();
      showToast(data.message, 'success');
    } catch (error) {
      showToast(error.message, 'error');
    } finally {
      if (button) { button.disabled = false; button.classList.remove('is-loading'); }
    }
  }

  function showToast(message, type = 'success') {
    let host = $('#toastHost');
    if (!host) { host = document.createElement('div'); host.id = 'toastHost'; host.className = 'toast-host'; document.body.appendChild(host); }
    const node = document.createElement('div'); node.className = `store-toast ${type}`; node.textContent = message;
    host.appendChild(node);
    requestAnimationFrame(() => node.classList.add('show'));
    setTimeout(() => { node.classList.remove('show'); setTimeout(() => node.remove(), 300); }, 3600);
  }

  // Light/dark appearance is an admin preference stored on this device.
  function setTheme(theme) {
    const next = theme === 'dark' ? 'dark' : 'light';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('paola-sneakers-theme', next); } catch (_) {}
    const icon = $('.theme-icon'), label = $('.theme-label'), toggle = $('#themeToggle');
    if (icon) icon.textContent = next === 'dark' ? '☀' : '☾';
    if (label) label.textContent = next === 'dark' ? 'Modo claro' : 'Modo oscuro';
    toggle?.setAttribute('aria-pressed', String(next === 'dark'));
    const metaTheme = $('meta[name="theme-color"]');
    if (metaTheme) metaTheme.setAttribute('content', next === 'dark' ? '#0d0e0e' : '#f4f1ea');
  }

  // The customer can resize the side cart; keep the chosen width on this device.
  const drawerWidth = $('#drawerWidth');
  const drawerWidthValue = $('#drawerWidthValue');
  function setDrawerWidth(value, persist = true) {
    if (!drawer) return;
    const min = Number(drawerWidth?.min || 320);
    const max = Number(drawerWidth?.max || 760);
    const width = Math.min(max, Math.max(min, Number(value) || 440));
    drawer.style.setProperty('--cart-drawer-width', `${width}px`);
    if (drawerWidth) drawerWidth.value = String(width);
    if (drawerWidthValue) drawerWidthValue.value = `${width} px`;
    if (persist) {
      try { localStorage.setItem('paola-sneakers-cart-width', String(width)); } catch (_) {}
    }
  }
  let savedDrawerWidth = 440;
  try { savedDrawerWidth = Number(localStorage.getItem('paola-sneakers-cart-width')) || 440; } catch (_) {}
  setDrawerWidth(savedDrawerWidth, false);
  drawerWidth?.addEventListener('input', event => setDrawerWidth(event.target.value));

  trigger?.addEventListener('click', openCart);
  $('#cartClose')?.addEventListener('click', closeCart);
  backdrop?.addEventListener('click', closeCart);
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeCart(); });

  document.addEventListener('click', event => {
    const addButton = event.target.closest('[data-add-cart]');
    if (addButton) { event.preventDefault(); addToCart(addButton.dataset.addCart, addButton); }
  });

  $('#themeToggle')?.addEventListener('click', () => {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
  });
  let savedTheme = 'light';
  try { savedTheme = localStorage.getItem('paola-sneakers-theme') || 'light'; } catch (_) {}
  setTheme(savedTheme);

  // Catalog search and limited-drop quick filter.
  const search = $('#productSearch');
  let limitedOnly = false;
  const limitedTab = $('.limited-tab');
  function filterProducts() {
    const query = (search?.value || '').trim().toLocaleLowerCase('es-MX');
    let visible = 0;
    $$('[data-product-card]').forEach(card => {
      const matches = (!query || card.dataset.name.includes(query)) && (!limitedOnly || card.dataset.limited === '1');
      card.hidden = !matches;
      if (matches) visible++;
    });
    const noResults = $('#noResults'); if (noResults) noResults.hidden = visible !== 0;
  }
  search?.addEventListener('input', filterProducts);
  limitedTab?.addEventListener('click', () => {
    limitedOnly = !limitedOnly;
    limitedTab.classList.toggle('active', limitedOnly);
    $('.catalog-tab:not(.limited-tab)')?.classList.toggle('active', !limitedOnly);
    filterProducts();
  });
  $('.catalog-tab:not(.limited-tab)')?.addEventListener('click', () => {
    limitedOnly = false; limitedTab?.classList.remove('active'); $('.catalog-tab:not(.limited-tab)')?.classList.add('active'); filterProducts();
  });

  loadCart();
})();
=======
document.querySelectorAll(".copiar").forEach((boton) => {
    boton.addEventListener("click", async () => {
        const textoOriginal = boton.textContent;
        try {
            await navigator.clipboard.writeText(boton.dataset.enlace);
            boton.textContent = "Dirección copiada";
        } catch (_error) {
            boton.textContent = "No se pudo copiar";
        }
        setTimeout(() => {
            boton.textContent = textoOriginal;
        }, 1800);
    });
});
>>>>>>> 150d60bed925ca25b454baac690115d27c5f4675
