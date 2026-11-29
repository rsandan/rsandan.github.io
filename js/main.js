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

  // Header photo slideshow
  var banner = document.querySelector('.banner');
  if (banner) {
    var slides = banner.querySelectorAll('.banner__slide');
    var dots = banner.querySelectorAll('.banner__dot');
    var current = 0, timer = null;
    var show = function (i) {
      current = (i + slides.length) % slides.length;
      slides.forEach(function (s, k) {
        s.classList.toggle('is-active', k === current);
        if (k === current) { s.removeAttribute('aria-hidden'); s.loading = 'eager'; } else s.setAttribute('aria-hidden', 'true');
      });
      dots.forEach(function (d, k) { if (k === current) d.setAttribute('aria-current', 'true'); else d.removeAttribute('aria-current'); });
    };
    var stop = function () { clearInterval(timer); timer = null; };
    var start = function () {
      if (reduceMotion || slides.length < 2 || timer) return;
      timer = setInterval(function () { show(current + 1); }, 1500);
    };
    dots.forEach(function (d, k) { d.addEventListener('click', function () { stop(); show(k); start(); }); });
    banner.addEventListener('mouseenter', stop);
    banner.addEventListener('mouseleave', start);
    document.addEventListener('visibilitychange', function () { if (document.hidden) stop(); else start(); });
    // warm the next images after load so fades never show a blank
    window.addEventListener('load', function () { slides.forEach(function (s) { s.loading = 'eager'; }); });
    start();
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
