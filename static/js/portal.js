/* Presentation only: authorization and every business mutation remain on the server. */
(() => {
  document.documentElement.classList.add('portal-enhanced');
  // Native summary supplies keyboard/no-script behavior. Expand the hit area without
  // hijacking links, financial actions, form controls, or selecting/copying text.
  document.addEventListener('click', event => {
    const card = event.target.closest('[data-bill-card]');
    if (!card || event.defaultPrevented || event.button !== 0) return;
    if (event.detail !== 0 && getSelection()?.toString()) {
      if (event.target.closest('summary')) event.preventDefault();
      return;
    }
    if (event.target.closest('summary,a,button,input,select,textarea,label,form,[role="button"],[contenteditable]')) return;
    card.open = !card.open;
  });
  const sidebar = document.querySelector('#portal-sidebar');
  const menuButtons = [...document.querySelectorAll('.portal-menu')];
  const mobile = matchMedia('(max-width:900px)');
  let lastTrigger = null;
  const sync = () => {
    if (!sidebar) return;
    sidebar.inert = mobile.matches && !sidebar.classList.contains('open');
    if (sidebar.inert) sidebar.setAttribute('aria-hidden', 'true');
    else sidebar.removeAttribute('aria-hidden');
  };
  const close = () => {
    sidebar?.classList.remove('open');
    menuButtons.forEach(item => item.setAttribute('aria-expanded', 'false'));
    sync();
  };
  menuButtons.forEach(button => button.addEventListener('click', () => {
    const open = sidebar?.classList.toggle('open');
    lastTrigger = button;
    menuButtons.forEach(item => item.setAttribute('aria-expanded', String(Boolean(open))));
    sync();
    if (open) sidebar?.querySelector('a')?.focus();
  }));
  mobile.addEventListener('change', close); sync();
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && sidebar?.classList.contains('open')) { close(); lastTrigger?.focus(); }
    if (e.key === 'Tab' && mobile.matches && sidebar?.classList.contains('open')) {
      const focusable = [...sidebar.querySelectorAll('a[href],button')];
      const first = focusable[0], last = focusable.at(-1);
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  });
  document.addEventListener('click', e => {
    if (sidebar?.classList.contains('open') && !sidebar.contains(e.target) && !menuButtons.some(button => button.contains(e.target))) close();
  });
  document.querySelectorAll('.location-image img, .person-image img').forEach(img => {
    const failed = () => { img.hidden = true; };
    img.addEventListener('error', failed);
    if (img.complete && img.naturalWidth === 0) failed();
  });
  const picker = document.querySelector('.location-picker');
  // Native navigation cancels older loads; no asynchronous filter fragments can arrive stale.
  document.querySelectorAll('[data-auto-filters]').forEach(form => {
    // Browsers can restore a pre-submit select value onto the previous results page.
    // The HTML defaults represent that page's URL and server-side result set.
    addEventListener('pageshow', () => requestAnimationFrame(() => form.reset()));
    form.addEventListener('change', event => {
      if (event.target.tagName === 'SELECT') form.requestSubmit();
    });
  });
  const phone = matchMedia('(max-width:800px)');
  if (picker) { const resize = () => { picker.open = !phone.matches; }; resize(); phone.addEventListener('change', resize); }
  // Only navigation coordinates, never form contents or tenant data, enter browser storage.
  const key = () => `rhp:scroll:${location.pathname}${location.search}`;
  try {
    const saved = sessionStorage.getItem(key());
    if (saved && !location.hash) requestAnimationFrame(() => scrollTo(0, Number(saved)));
    addEventListener('pagehide', () => sessionStorage.setItem(key(), String(scrollY)));
  } catch { /* Native browser history works when storage is disabled. */ }
})();

// E23: the unit popout is a native dialog loaded through HTMX. The plain link
// still reaches the full unit workspace when JavaScript is unavailable.
(() => {
  let trigger = null;
  const root = () => document.getElementById('unit-popout');
  const dialog = () => root()?.querySelector('dialog.unit-popout');

  function openDialog() {
    const el = dialog();
    if (!el) return;
    if (typeof el.showModal === 'function' && !el.open) el.showModal();
    el.setAttribute('tabindex', '-1');
    el.focus();
  }

  function closeDialog() {
    const el = dialog();
    if (el) {
      if (el.open) el.close();
      root().replaceChildren();
    }
    if (trigger && document.body.contains(trigger)) trigger.focus();
    trigger = null;
  }

  document.addEventListener('click', (event) => {
    const opener = event.target.closest('[data-popout-trigger]');
    if (opener) trigger = opener;
    if (event.target.closest('[data-popout-close]')) {
      event.preventDefault();
      closeDialog();
    }
    const el = dialog();
    if (!el) return;
    const box = el.getBoundingClientRect();
    const outside =
      event.clientX < box.left ||
      event.clientX > box.right ||
      event.clientY < box.top ||
      event.clientY > box.bottom;
    if (outside) closeDialog();
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && dialog()) {
      event.preventDefault();
      closeDialog();
    }
  });

  document.body.addEventListener('htmx:afterSwap', (event) => {
    if (event.detail.target?.id === 'unit-popout') openDialog();
  });
})();

// Tenancy contact uses a native modal dialog. It anchors under the contact
// button, dims the page through ::backdrop, and closes on the backdrop, Escape,
// or its close control. Focus returns to the contact button.
(() => {
  const dialog = () => document.getElementById('tenancy-contact');
  let trigger = null;

  function place(el) {
    if (!trigger || !el) return;
    const rect = trigger.getBoundingClientRect();
    const margin = 8;
    const gap = 8;
    const width = el.offsetWidth;
    const height = el.offsetHeight;
    let left = rect.right - width;
    left = Math.max(margin, Math.min(left, innerWidth - width - margin));
    let top = rect.bottom + gap;
    if (top + height > innerHeight - margin) top = rect.top - height - gap;
    if (top < margin) top = Math.max(margin, Math.min(top, innerHeight - height - margin));
    el.style.left = `${left}px`;
    el.style.top = `${top}px`;
  }

  function closeContact() {
    const el = dialog();
    if (el?.open) el.close();
    if (trigger && document.body.contains(trigger)) trigger.focus();
    if (trigger) trigger.setAttribute('aria-expanded', 'false');
    trigger = null;
  }

  function openContact(button) {
    const el = dialog();
    if (!el) return;
    trigger = button;
    if (typeof el.showModal === 'function' && !el.open) el.showModal();
    el.setAttribute('tabindex', '-1');
    place(el);
    requestAnimationFrame(() => place(el));
    el.focus();
    trigger.setAttribute('aria-expanded', 'true');
  }

  document.addEventListener('click', (event) => {
    const opener = event.target.closest('[data-contact-dialog]');
    if (opener) {
      const el = dialog();
      if (el?.open) closeContact();
      else openContact(opener);
      return;
    }
    if (event.target.closest('[data-contact-close]')) {
      closeContact();
      return;
    }
    const el = dialog();
    if (!el?.open) return;
    const box = el.getBoundingClientRect();
    if (
      event.clientX < box.left ||
      event.clientX > box.right ||
      event.clientY < box.top ||
      event.clientY > box.bottom
    ) {
      closeContact();
    }
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && dialog()?.open) {
      event.preventDefault();
      closeContact();
    }
  });

  window.addEventListener('resize', () => {
    const el = dialog();
    if (el?.open) place(el);
  });
  window.addEventListener('scroll', () => {
    const el = dialog();
    if (el?.open) place(el);
  }, true);
})();

// Old tenancy deep links used to open a hidden subview. The section content is
// now shown together, so point the reader at the requested block and focus it.
(() => {
  const marker = document.querySelector('[data-tenancy-focus]');
  if (!marker) return;
  const targets = {
    terms: 'lease-terms',
    schedule: 'lease-schedule',
    tenants: 'lease-tenants',
    insurance: 'insurance',
    files: 'documents',
  };
  const target = document.getElementById(targets[marker.dataset.tenancyFocus] || marker.dataset.tenancyFocus);
  if (target) {
    target.scrollIntoView({ block: 'start' });
    target.focus({ preventScroll: true });
  }
})();
