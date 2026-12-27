/* Loads newsletter issues from the live feed every time a page opens. Nothing is typed in by hand.
   Containers: [data-nl-feed][data-limit]. Buttons: [data-nl-subscribe] gets the feed's "subscribe" link. */
(function () {
  'use strict';
  var BASE = 'https://vividha-command-centre.vercel.app';
  var FEED = BASE + '/api/newsletter/issues?limit=';
  var ARCHIVE = BASE + '/newsletter';
  var SUBSCRIBE = BASE + '/subscribe';
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  function safe(u) { return typeof u === 'string' && /^https?:\/\//i.test(u); }
  function fmt(d) { // "2026-12-26" -> "26 December 2026"
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(d || ''));
    return m ? (parseInt(m[3], 10) + ' ' + MONTHS[parseInt(m[2], 10) - 1] + ' ' + m[1]) : String(d || '');
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function setLinks(attr, url) {
    var n = document.querySelectorAll('[' + attr + ']');
    for (var i = 0; i < n.length; i++) n[i].href = url;
  }
  function fail(box, archive) {
    box.textContent = '';
    var p = el('p', 'nl-note');
    var a = el('a', '', 'See all past issues');
    a.href = safe(archive) ? archive : ARCHIVE;
    a.target = '_blank'; a.rel = 'noopener noreferrer';
    p.appendChild(a);
    box.appendChild(p);
  }
  function card(it) {
    var a = el('a', 'nl-card');
    a.href = it.url; a.target = '_blank'; a.rel = 'noopener noreferrer';
    var t = el('time', 'nl-date', fmt(it.date));
    t.setAttribute('datetime', String(it.date || ''));
    a.appendChild(t);
    a.appendChild(el('span', 'nl-title', String(it.title || '')));
    var topics = Array.isArray(it.topics) ? it.topics.slice(0, 3) : [];
    if (topics.length) {
      var ul = el('ul', 'nl-topics');
      topics.forEach(function (x) { ul.appendChild(el('li', '', String(x))); });
      a.appendChild(ul);
    }
    return a;
  }

  setLinks('data-nl-subscribe', SUBSCRIBE); // works even if the feed is down
  var boxes = document.querySelectorAll('[data-nl-feed]');
  for (var i = 0; i < boxes.length; i++) (function (box) {
    var limit = parseInt(box.getAttribute('data-limit'), 10) || 50;
    box.textContent = 'Loading issues...';
    fetch(FEED + limit, { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) {
        if (safe(d.subscribe)) setLinks('data-nl-subscribe', d.subscribe);
        var issues = (d.issues || []).filter(function (x) { return x && safe(x.url); });
        if (!issues.length) return fail(box, d.archive);
        box.textContent = '';
        issues.slice(0, limit).forEach(function (it) { box.appendChild(card(it)); });
      })
      .catch(function () { fail(box, null); });
  })(boxes[i]);
})();
