(function () {
  var root = document.documentElement;

  // Theme toggle (initial theme is set inline in <head> to avoid a flash)
  function setTheme(theme) {
    root.setAttribute('data-theme', theme);
    try { localStorage.setItem('theme', theme); } catch (e) {}
  }
  document.querySelectorAll('.theme-toggle').forEach(function (btn) {
    btn.addEventListener('click', function () {
      setTheme(root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
    });
  });

  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Waving hand
  var hand = document.querySelector('.emoji.wave-hand');
  if (hand && !reduceMotion) {
    setTimeout(function () {
      hand.classList.add('wave');
      setTimeout(function () { hand.classList.remove('wave'); }, 2000);
    }, 800);
    hand.addEventListener('mouseenter', function () { hand.classList.add('wave'); });
    hand.addEventListener('mouseleave', function () { hand.classList.remove('wave'); });
  }

  // Nav shadow + back-to-top button
  var nav = document.querySelector('.nav');
  var topButton = document.getElementById('top-button');
  function onScroll() {
    var y = window.scrollY;
    if (nav) nav.classList.toggle('nav--scrolled', y > 8);
    if (topButton) topButton.classList.toggle('top-button--visible', y > window.innerHeight * 0.8);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  if (topButton) {
    topButton.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: reduceMotion ? 'auto' : 'smooth' });
    });
  }

  // Project videos: play only while on screen, never with reduced motion
  var videos = document.querySelectorAll('video[data-autoplay]');
  if (videos.length && !reduceMotion && 'IntersectionObserver' in window) {
    var vio = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        var v = entry.target;
        if (entry.isIntersecting) {
          if (v.preload === 'none') v.preload = 'auto';
          var p = v.play();
          if (p && p.catch) p.catch(function () {});
        } else {
          v.pause();
        }
      });
    }, { threshold: 0.35 });
    videos.forEach(function (v) { vio.observe(v); });
  }

  // Reveal on scroll
  var items = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window) || reduceMotion) {
    items.forEach(function (el) { el.classList.add('is-visible'); });
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        io.unobserve(entry.target);
      }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
  items.forEach(function (el) { io.observe(el); });
})();
