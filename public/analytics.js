/* SchoolGuru analytics. Fill in IDs to switch each tool on; empty = off. */
(function () {
  var GA4_ID = 'G-8N7BHLQ3XG';      // Google Analytics 4 Measurement ID, e.g. 'G-ABC123XYZ'
  var CLARITY_ID = '';  // Microsoft Clarity project ID, e.g. 'abcd1234ef'

  function load(src) {
    var s = document.createElement('script');
    s.async = true; s.src = src;
    document.head.appendChild(s);
  }

  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { dataLayer.push(arguments); };

  if (GA4_ID) {
    load('https://www.googletagmanager.com/gtag/js?id=' + GA4_ID);
    gtag('js', new Date());
    gtag('config', GA4_ID, { send_page_view: true });
  }
  if (CLARITY_ID) {
    window.clarity = window.clarity || function () { (clarity.q = clarity.q || []).push(arguments); };
    load('https://www.clarity.ms/tag/' + CLARITY_ID);
  }

  function track(name, params) {
    try {
      if (GA4_ID) gtag('event', name, params || {});
      if (CLARITY_ID) {
        clarity('event', name);
        if (params) for (var k in params) clarity('set', name + '_' + k, String(params[k]).slice(0, 100));
      }
    } catch (e) {}
  }
  window.sgTrack = track;

  // Search terms: what people are looking for (debounced, plus Enter).
  var timers = new WeakMap(), lastTerm = new WeakMap();
  function sendSearch(el, how) {
    var term = (el.value || '').trim().toLowerCase();
    if (term.length < 2 || lastTerm.get(el) === term) return;
    lastTerm.set(el, term);
    var kind = el.id === 'q' ? 'secondary_list' : el.id === 'pq' ? 'primary_list' : 'smart_search';
    track('search', { search_term: term.slice(0, 100), search_box: kind, trigger: how });
  }
  document.addEventListener('input', function (e) {
    var el = e.target;
    if (!el.matches || !el.matches('input#q, input#pq, input.sinput')) return;
    clearTimeout(timers.get(el));
    timers.set(el, setTimeout(function () { sendSearch(el, 'typing'); }, 1500));
  }, true);
  document.addEventListener('keydown', function (e) {
    var el = e.target;
    if (e.key === 'Enter' && el.matches && el.matches('input#q, input#pq, input.sinput')) sendSearch(el, 'enter');
  }, true);

  // Filters and sorting.
  document.addEventListener('change', function (e) {
    var el = e.target;
    if (el.tagName !== 'SELECT' && el.type !== 'checkbox' && el.type !== 'radio') return;
    var label = el.id || el.name || el.getAttribute('aria-label') || 'filter';
    track('filter_change', { filter: label, value: el.type === 'checkbox' ? String(el.checked) : String(el.value).slice(0, 60) });
  }, true);

  document.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target : null;
    if (!t) return;
    // Outbound links: school websites, My School, sources.
    var a = t.closest('a[href]');
    if (a && a.host && a.host !== location.host) {
      track('outbound_click', { link_domain: a.host, link_url: a.href.slice(0, 200) });
      return;
    }
    // School opened from a list or map.
    var card = t.closest('[data-id]');
    if (card) {
      var name = (card.getAttribute('data-name') || card.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 80);
      track('select_school', { school_id: card.getAttribute('data-id'), school_name: name });
      return;
    }
    // Filter chips, tabs and other buttons.
    var b = t.closest('button');
    if (b) {
      var txt = (b.getAttribute('aria-label') || b.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 60);
      if (txt) track('ui_click', { control: txt });
    }
  }, true);

  // Section changes inside the single-page app (#/primary, #/secondary).
  addEventListener('hashchange', function () {
    if (GA4_ID) gtag('event', 'page_view', { page_location: location.href, page_title: document.title });
  });
})();
