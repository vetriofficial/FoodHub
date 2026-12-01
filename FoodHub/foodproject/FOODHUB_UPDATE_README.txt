FOODHUB – FULL INTERACTIVE UPDATE
=================================

WHAT'S UPDATED
--------------
- New homepage with dynamic popular dishes pulled from the Food table.
- New menu layout with live text filtering, category selection and sorting.
- Animated food cards, add-to-cart feedback and wishlist hover states.
- Responsive mobile navigation.
- Extra sample menu foods command.
- Existing Django models, URLs, cart, checkout, wishlist, reviews and order pages are retained.

ADD THE EXTRA FOODS
-------------------
Open a terminal in the folder containing manage.py and run:

    python manage.py migrate
    python manage.py seed_foods

The seed command is safe to run more than once. It adds the sample items only when
a food with the same name does not already exist.

IMPORTANT
---------
The sample menu uses image files already included in media/food_images.
If you already have your own database, keep it and make a backup before replacing
any project files. Do not delete your existing database or media folder.

RUN THE PROJECT
---------------
    python manage.py runserver

Open http://127.0.0.1:8000/ in your browser and refresh with Ctrl + Shift + R.

NOTES
-----
- No new database fields were added, so no new model migration is required for
  the interface changes.
- Existing food records and user data are not deleted or overwritten.
- The sample foods are illustrative menu entries; adjust prices and descriptions
  from the Django admin before using the site commercially.


FULL WEBSITE UI UPGRADE (NOV 16, 2026)
-------------------------------------
Redesigned screens:
- Login and Register: split-screen layouts, field focus states and show/hide password.
- Cart: item cards, quantity controls, remove actions, empty-cart state and order summary.
- Manage Food: responsive inventory cards, live search, price sorting, availability labels,
  add-food shortcut and improved edit/delete actions.
- Admin Dashboard: animated KPI counters, quick-action links, recent-order value bars
  calculated from real order records, and recent order list.
- Add/Edit Food, Delete Food and Checkout: matching styled forms and confirmation screens.
- Responsive layouts and motion preferences are included.

No database model fields were changed. The dashboard only reads existing Order records.
