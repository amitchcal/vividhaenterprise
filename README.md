# Vividha Enterprise website

Static site for vividhaenterprise.com. The files in the repository root are the site.

- **Deploy:** Hostinger deploys `main` to `public_html` automatically, about a minute after each push.
- **Home page:** edit `index.html`.
- **Other pages:** edit `tools/pages/*.html` (about, contact, privacy, 404), then run `python3 tools/build.py`. Do not edit the built files.
- **Newsletter:** `.github/workflows/newsletter.yml` publishes each new issue by itself. Only the introduction and Big Story are published; the rest stays behind the free sign-up.
- **Menu, footer, share tags, structured data and sitemap:** in `tools/build.py`.
- **Checks:** `.github/workflows/live-check.yml` tests the live site after each push.
- **Backup:** branch `backup-2026-12-29-before-seo` is the site before the SEO work.
- **Enquiry forms:** post to `contact.php` (PHP mail on Hostinger), which emails info@vividhaenterprise.com.
