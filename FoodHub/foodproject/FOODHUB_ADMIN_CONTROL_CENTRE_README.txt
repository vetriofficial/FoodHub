FOODHUB ADMIN CONTROL CENTRE UPDATE
====================================

Included admin-only improvements
--------------------------------
1. Order operations:
   - Order queue cards instead of a plain table
   - Status summary cards
   - Search by order ID, username or email
   - Filter by Pending, Preparing, Out for Delivery, Delivered or Cancelled
   - Expandable delivery address and itemised order details
   - Update order status from each order card
   - Export the current filtered order list to CSV

2. Customer directory:
   - Search by customer name, username or email
   - Filter customers, active customers, inactive customers and staff
   - View account join date, order count and total order value
   - Activate or deactivate customer accounts
   - Staff and superuser accounts are protected from customer deactivation
   - A staff member cannot deactivate their own account

3. Admin dashboard:
   - Today's order count
   - Pending orders needing attention
   - Average customer rating and review count
   - Available / unavailable food counts
   - Quick links to order operations, customer accounts, CSV export and menu management

Access control
--------------
The new admin pages use Django's is_staff permission check. Only authenticated staff
accounts can access these pages. Create or promote a trusted admin account using
Django's built-in admin site or the createsuperuser command.

Run
---
From the directory containing manage.py:

    python manage.py runserver

No new database fields were added. No migrations are required for these additions.
The existing MySQL database configuration, food records, customers, orders, reviews,
wishlist and media files are retained.

Before replacing your local project, back up your database and media directory.


ROUTE FIX
---------
Custom staff tools use /staff/ URLs so they do not conflict with Django's
built-in /admin/ URL namespace. Customer management is available at:

    http://127.0.0.1:8000/staff/customers/

Order CSV export:

    http://127.0.0.1:8000/staff/reports/orders.csv

Use the Customers link in the FoodHub navigation when signed in as staff.
