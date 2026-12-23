// Show the scrambled email address (see build.py) as a normal link.
for (const el of document.querySelectorAll('[data-mail]')) {
  const address = [...atob(el.dataset.mail)].reverse().join('');
  const link = document.createElement('a');
  link.href = 'mailto:' + address;
  link.textContent = address;
  el.replaceWith(link);
}
