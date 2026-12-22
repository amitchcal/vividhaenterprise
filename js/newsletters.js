/* Renders newsletters/newsletters.json, newest first, grouped by year. Dates are YYYY-MM-DD. */
(function () {
  'use strict';
  var list = document.getElementById('nl-list'), empty = document.getElementById('nl-empty');
  var tYear = document.getElementById('nl-year'), tItem = document.getElementById('nl-item');
  function show(items) {
    items = (Array.isArray(items) ? items : []).filter(function (n) { return n && n.title && n.url; });
    items.sort(function (a, b) { return String(b.date || '').localeCompare(String(a.date || '')); });
    if (!items.length) { empty.hidden = false; return; }
    var year = null, ul = null;
    items.forEach(function (n) {
      var y = String(n.date || '').slice(0, 4) || 'Other';
      if (y !== year) {
        var s = tYear.content.cloneNode(true); s.querySelector('h2').textContent = y;
        ul = s.querySelector('ul'); list.appendChild(s); year = y;
      }
      var li = tItem.content.cloneNode(true), a = li.querySelector('a');
      a.href = n.url;
      if (/^https?:/.test(n.url)) { a.target = '_blank'; a.rel = 'noopener noreferrer'; }
      li.querySelector('time').textContent = n.date || '';
      li.querySelector('time').setAttribute('datetime', n.date || '');
      var sp = li.querySelectorAll('span'); sp[0].textContent = n.title; sp[1].textContent = n.summary || ''; if (!n.summary) sp[1].remove();
      ul.appendChild(li);
    });
  }
  fetch('newsletters/newsletters.json', { cache: 'no-cache' }).then(function (r) { return r.json(); }).then(show).catch(function () { empty.hidden = false; });
})();
