/* Local original-image viewer. Normal links remain functional without JS. */
(() => {
  if (typeof HTMLDialogElement === 'undefined' || !HTMLDialogElement.prototype.showModal) return;
  const links = [...document.querySelectorAll('.sk-stage a[href],.skolary-shot a[href]')].filter(a => /^\/assets\/previews\/skolary-stable\/[a-z0-9-]+\.png$/.test(a.getAttribute('href')));
  let active = null;
  links.forEach(a => {
    a.setAttribute('aria-haspopup','dialog');
    a.addEventListener('click', e => {
      if (e.button !== 0 || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || active) return;
      e.preventDefault();
      const dialog = document.createElement('dialog');
      dialog.className = 'sk-lightbox';
      dialog.setAttribute('aria-labelledby','sk-lightbox-title');
      dialog.innerHTML = '<div class="sk-lightbox-bar"><p class="sk-lightbox-title" id="sk-lightbox-title"></p><a class="sk-lightbox-original" target="_blank" rel="noopener">Open original ↗</a><button type="button" class="sk-lightbox-close" aria-label="Close image viewer">×</button></div><div class="sk-lightbox-body"><img class="sk-lightbox-image" alt=""></div>';
      const preview = a.querySelector('img') || a.closest('figure')?.querySelector('img');
      const title = preview?.alt || 'Skolary – original screenshot';
      dialog.querySelector('p').textContent = (a.getAttribute('aria-label') || a.closest('figure')?.querySelector('strong')?.textContent || 'Skolary').split(' – ')[0];
      const img = dialog.querySelector('img');
      img.alt = title;
      img.src = a.href;
      dialog.querySelector('a').href = a.href;
      const close = dialog.querySelector('button');
      close.addEventListener('click', () => dialog.close());
      dialog.addEventListener('click', e => {
        if (e.target !== dialog) return;
        const r = dialog.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dialog.close();
      });
      dialog.addEventListener('close', () => {
        dialog.remove();
        active = null;
        a.focus({preventScroll:true});
      }, {once:true});
      document.body.append(dialog);
      active = dialog;
      dialog.showModal();
      close.focus();
    });
  });
})();
