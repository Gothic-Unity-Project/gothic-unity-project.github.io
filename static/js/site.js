// Remember the language somebody picks; the start page uses it on the next visit.
for (const a of document.querySelectorAll('.langs a')) {
  a.addEventListener('click', () => {
    try { localStorage.setItem('lang', a.lang); } catch { /* storage is blocked */ }
  });
}

// Menu button on phones and small windows.
const burger = document.querySelector('.burger');
const menu = document.getElementById('menu');
const openMenu = (open) => {
  menu.dataset.open = String(open);
  burger.setAttribute('aria-expanded', String(open));
};
burger.addEventListener('click', () => openMenu(menu.dataset.open !== 'true'));
menu.addEventListener('click', (e) => { if (e.target.closest('a')) openMenu(false); });

// Phones only: open or close a shortened block.
for (const b of document.querySelectorAll('.more, .all')) {
  b.addEventListener('click', () => {
    const box = b.closest('[data-fold]');
    const open = box.dataset.fold !== 'open';
    box.dataset.fold = open ? 'open' : '';
    b.setAttribute('aria-expanded', String(open));
  });
}

// Changelog: show one release at a time.
const slots = document.querySelectorAll('.slots button');
for (const b of slots) {
  b.addEventListener('click', () => {
    for (const s of slots) s.setAttribute('aria-pressed', String(s === b));
    for (const p of document.querySelectorAll('.page')) p.hidden = p.dataset.release !== b.dataset.release;
  });
}

// Banner clips: load when a banner comes into view, stop when it is covered or gone.
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const hushButtons = document.querySelectorAll('.hush');
let still = false;
let wait = 0;
function clips() {
  const off = still || calm.matches || document.hidden || navigator.connection?.saveData;
  for (const v of document.querySelectorAll('video.clip')) {
    const banner = v.parentElement;
    const box = banner.getBoundingClientRect();
    const cover = banner.parentElement.lastElementChild.getBoundingClientRect().top;
    const seen = box.top < innerHeight - 60 && Math.min(box.bottom, cover + 140) > 120;
    if (off || !seen) { if (!v.paused) v.pause(); continue; }
    if (!v.getAttribute('src')) {
      v.muted = true;
      v.addEventListener('playing', () => { v.dataset.on = '1'; }, { once: true });
      v.src = innerWidth > 900 ? v.dataset.l : v.dataset.s;
    }
    if (v.paused) v.play().catch(() => {});
  }
}

// Menu: mark the section that is being read. Parts without a menu entry count to the one above them,
// only from the team on nothing is marked.
// The address stays as it is: it only changes when somebody follows a link.
const places = [...menu.querySelectorAll(':scope > a[href^="#"]')]
  .map((link) => ({ link, part: document.querySelector(link.hash) }));
places.push({ link: null, part: document.getElementById('team') });
function mark() {
  const end = scrollY > 0 && scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
  const line = end ? Infinity : Math.min(innerHeight * .25, 240);
  let now = null;
  let nearest = -Infinity;
  for (const { link, part } of places) {
    const top = part.getBoundingClientRect().top;
    if (top <= line && top > nearest) { now = link; nearest = top; }
  }
  for (const { link } of places) {
    if (!link) continue;
    if (link === now) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  }
}
const queue = () => { wait ||= setTimeout(() => { wait = 0; clips(); mark(); }, 120); };
for (const b of hushButtons) {
  b.addEventListener('click', () => {
    still = !still;
    for (const h of hushButtons) {
      h.setAttribute('aria-pressed', String(still));
      h.textContent = still ? h.dataset.play : h.dataset.pause;
    }
    clips();
  });
}
addEventListener('scroll', queue, { passive: true });
addEventListener('resize', queue);
document.addEventListener('visibilitychange', queue);
calm.addEventListener('change', queue);
queue();
