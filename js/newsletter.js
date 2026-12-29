/* The issue list is written into the page by tools/build.py. This script only adds an issue that is already
   in the live feed but does not have its page here yet. If the feed is down, the written list stays as it is.
   Containers: [data-nl-feed][data-limit][data-heading]. Buttons: [data-nl-subscribe]. */
(function () {
  'use strict';
  var FEED = 'https://vividha-command-centre.vercel.app/api/newsletter/issues?limit=';
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

  function safe(u) { return typeof u === 'string' && /^https?:\/\//i.test(u); }
  function fmt(d) { // "2026-12-26" -> "26 December 2026"
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d);
    return parseInt(m[3], 10) + ' ' + MONTHS[parseInt(m[2], 10) - 1] + ' ' + m[1];
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function card(it, heading) {
    var a = el('a', 'nl-card');
    a.href = it.url; a.target = '_blank'; a.rel = 'noopener noreferrer';
    a.setAttribute('data-date', it.date);
    var t = el('time', 'nl-date', fmt(it.date));
    t.setAttribute('datetime', it.date);
    a.appendChild(t);
    a.appendChild(el(heading, 'nl-title', String(it.title || '')));
    var topics = Array.isArray(it.topics) ? it.topics.slice(0, 3) : [];
    if (topics.length) {
      var ul = el('ul', 'nl-topics');
      topics.forEach(function (x) { ul.appendChild(el('li', '', String(x))); });
      a.appendChild(ul);
    }
    return a;
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-nl-feed]'), function (box) {
    var limit = parseInt(box.getAttribute('data-limit'), 10) || 50;
    var heading = box.getAttribute('data-heading') === 'h3' ? 'h3' : 'h2';
    var newest = box.querySelector('[data-date]');
    newest = newest ? newest.getAttribute('data-date') : '';
    fetch(FEED + limit, { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (d) {
        if (safe(d.subscribe)) Array.prototype.forEach.call(document.querySelectorAll('[data-nl-subscribe]'), function (n) { n.href = d.subscribe; });
        var first = box.firstChild;
        (d.issues || []).filter(function (x) {
          return x && safe(x.url) && /^\d{4}-\d{2}-\d{2}$/.test(x.date) && x.date > newest;
        }).forEach(function (it) { box.insertBefore(card(it, heading), first); });
        while (box.children.length > limit) box.removeChild(box.lastElementChild);
      })
      .catch(function () { /* the written list is already on the page */ });
  });
})();
