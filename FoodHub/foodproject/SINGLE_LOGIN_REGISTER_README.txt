FOODHUB SINGLE LOGIN / REGISTER PAGE
====================================

Login and registration now share one page: /login/

- The Login and Create account tabs switch forms without navigating to another page.
- The old /register/ URL remains as a compatibility route and opens the same page
  with the Create account tab selected.
- The navigation has one Account link instead of separate Login and Register links.
- Google sign-in remains available from the same page.
- Existing username/password login and Django allauth Google OAuth are retained.
- New local registrations are logged in immediately after successful account creation.

Run:
    python manage.py runserver

No database model changes or new migrations are needed for this UI/auth-flow update.
Keep the existing database and media directory.
