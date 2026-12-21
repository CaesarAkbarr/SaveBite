const role = document.querySelector('#role');
const shop = document.querySelector('#mitra-id');

if (role && shop) {
  const shopField = document.querySelector('#mitra-field');

  function syncShopField() {
    const isMitra = role.value === 'mitra';
    shopField.hidden = !isMitra;
    shop.disabled = !isMitra;
    shop.required = isMitra;
  }

  role.addEventListener('change', syncShopField);
  syncShopField();
}

for (const image of document.querySelectorAll('.product-photo img')) {
  const placeholder = image.previousElementSibling;

  function showPhoto() {
    image.removeAttribute('data-pending');
    placeholder.hidden = true;
  }

  function tryFallback() {
    const fallback = new URL(image.dataset.fallback, document.baseURI).href;
    if (image.src !== fallback) {
      image.src = fallback;
    }
  }

  image.addEventListener('load', showPhoto);
  image.addEventListener('error', tryFallback);

  if (image.complete) {
    if (image.naturalWidth) {
      showPhoto();
    } else {
      tryFallback();
    }
  }
}

for (const card of document.querySelectorAll('.product-card')) {
  const dialog = card.querySelector('.product-dialog');
  if (!dialog.showModal) continue;

  const open = card.querySelector('.product-open');
  open.hidden = false;
  card.addEventListener('click', (event) => {
    if (event.target.closest('form, dialog') || dialog.open) return;
    open.focus({ preventScroll: true });
    dialog.showModal();
  });
  dialog.querySelector('.product-close').addEventListener('click', () => dialog.close());
}

if (window.AOS && document.querySelector('[data-aos]')) {
  window.AOS.init({
    disable: window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    once: true,
    duration: 400,
    offset: 24
  });
}

// Cegah double-submit saat pembeli memesan produk
for (const form of document.querySelectorAll('form[action*="/book/"]')) {
  form.addEventListener('submit', function (event) {
    const btn = form.querySelector('button[type="submit"]');
    if (!btn) return;
    if (btn.disabled) {
      event.preventDefault();
      return;
    }
    btn.disabled = true;
    btn.textContent = 'Memproses...';
  });
}
