/* ============================================================================
   ShopSwift — Motion layer (Motion One, the vanilla sibling of Framer Motion)
   Place in <head> as: <script src="assets/motion.js"></script>
   - Reveals [data-reveal] elements as they enter the viewport.
   - Staggers the children of [data-stagger] containers (grids).
   - Handles content injected later (header/footer fetch, async cards) via a
     MutationObserver.
   - Respects prefers-reduced-motion. If the CDN module fails, everything is
     revealed so nothing is ever permanently hidden.
   ============================================================================ */
(function () {
  var prefersReduced = window.matchMedia &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReduced) return;                       // leave everything visible

  document.documentElement.classList.add('anim');   // CSS hides reveal targets

  var ready = false;
  var REVEAL = { duration: 0.6, easing: [0.22, 1, 0.36, 1] };
  var KEYS = { opacity: [0, 1], transform: ['translateY(22px)', 'translateY(0)'] };
  var KEYS_S = { opacity: [0, 1], transform: ['translateY(24px)', 'translateY(0)'] };

  function whenReady(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
    else fn();
  }

  import('https://cdn.jsdelivr.net/npm/motion@11.11.17/+esm')
    .then(function (M) {
      ready = true;
      whenReady(function () { init(M.inView, M.animate, M.stagger); });
    })
    .catch(function () {
      document.documentElement.classList.remove('anim');   // offline fallback
    });

  function init(inView, animate, stagger) {
    function revealEl(el) {
      inView(el, function () { animate(el, KEYS, REVEAL); }, { amount: 0.12 });
    }
    function revealGroup(group) {
      inView(group, function () {
        var kids = Array.prototype.slice.call(group.children);   // HTMLCollection -> array
        animate(kids, KEYS_S, Object.assign({ delay: stagger(0.06) }, REVEAL));
      }, { amount: 0.08 });
    }

    function process(scope) {
      var root = scope && scope.querySelectorAll ? scope : document;
      root.querySelectorAll('[data-reveal]:not([data-seen])').forEach(function (el) {
        el.setAttribute('data-seen', '1'); revealEl(el);
      });
      root.querySelectorAll('[data-stagger]:not([data-seen])').forEach(function (g) {
        g.setAttribute('data-seen', '1'); revealGroup(g);
      });
    }

    process(document);
    window.dsReveal = process;

    // Catch content injected later (header/footer fetch, async product cards).
    var pending = false;
    var mo = new MutationObserver(function () {
      if (pending) return;
      pending = true;
      requestAnimationFrame(function () { pending = false; process(document); });
    });
    mo.observe(document.documentElement, { childList: true, subtree: true });
  }

  // Hard safety net: if the module never initialised, reveal everything.
  window.addEventListener('load', function () {
    setTimeout(function () { if (!ready) document.documentElement.classList.remove('anim'); }, 2500);
  });
})();
