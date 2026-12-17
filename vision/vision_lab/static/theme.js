'use strict';

// Apply the preference before styles load, without exposing inline scripts.
(() => {
  let saved;
  try {saved = localStorage.getItem('vision-lab-theme');} catch (_) {}
  document.documentElement.dataset.theme = saved === 'dark' || saved === 'light'
    ? saved : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
})();
