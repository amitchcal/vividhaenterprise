/* Contact page form. contact.php (PHP mail on Hostinger) sends the enquiry to info@vividhaenterprise.com. */
(function () {
  'use strict';
  var form = document.getElementById('contact-form');
  var status = document.getElementById('c-status');
  if (!form) return;
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    if (document.getElementById('c-botcheck').checked) return;
    var v = function (id) { return document.getElementById(id).value.trim(); };
    var button = form.querySelector('button[type=submit]');
    button.disabled = true;
    status.className = '';
    status.textContent = 'Sending...';
    fetch('/contact.php', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ name: v('c-name'), email: v('c-email'), topic: v('c-topic'), message: v('c-message') })
    }).then(function (r) { return r.json(); }).then(function (d) {
      if (!d.success) throw new Error('rejected');
      form.reset();
      status.textContent = 'Thank you. We have your enquiry and will reply by email.';
    }).catch(function () {
      status.className = 'pg-bad';
      status.textContent = 'Your enquiry could not be sent. Please email info@vividhaenterprise.com.';
    }).then(function () { button.disabled = false; });
  });
})();
