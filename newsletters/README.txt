HOW TO ADD A NEWSLETTER (weekly, takes about two minutes)

1. Save the edition as an HTML (or PDF) file in this folder. Name it by date: 2026-12-20.html
2. Open newsletters.json in this folder and add one line to the list, newest first:

   {"date": "2026-12-20", "title": "AI brief this week", "summary": "One line about this edition (optional).", "url": "newsletters/2026-12-20.html"}

   - date: Year-Month-Day, always 4-2-2 digits, for example 2026-12-20
   - url: the file you saved in step 1, or a link to the edition on another site
   - Put a comma between entries. The last entry has no comma.
3. Open /newsletters.html to check. The page sorts by date, newest first. An empty list shows "First edition coming soon".

Do not delete this folder when you upload a new version of the site. Upload only the files that changed.
