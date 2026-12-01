from io import BytesIO
from html import escape as html_escape

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Sum, Avg, Count, Q
from .forms import RegisterForm, FoodForm
from .models import Cart, Food, Order, OrderItem, Wishlist,Review
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from django.http import HttpResponse
import csv
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404


def home(request):
    featured_foods = Food.objects.filter(available=True).order_by('-id')[:4]
    return render(request, 'home.html', {
        'featured_foods': featured_foods,
    })


def register(request):
    return login_view(request)


def login_view(request, mode=None):
    from .forms import RegisterForm

    register_form = RegisterForm()
    active_mode = mode or request.GET.get("mode", "login")

    if request.method == "POST":
        action = request.POST.get("auth_action", "login")

        if action == "register":
            register_form = RegisterForm(request.POST)
            active_mode = "register"

            if register_form.is_valid():
                user = register_form.save()
                user.backend = "django.contrib.auth.backends.ModelBackend"
                login(request, user)
                messages.success(request, "Welcome to FoodHub! Your account has been created.")
                return redirect("home")
        else:
            username = request.POST.get("username", "").strip()
            password = request.POST.get("password", "")
            user = authenticate(request, username=username, password=password)

            if user:
                login(request, user)
                next_url = request.POST.get("next") or request.GET.get("next")
                if next_url:
                    from django.utils.http import url_has_allowed_host_and_scheme
                    if url_has_allowed_host_and_scheme(
                        next_url,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        return redirect(next_url)
                return redirect("home")

            active_mode = "login"
            return render(request, "login.html", {
                "error": "Invalid username or password. Please try again.",
                "register_form": register_form,
                "active_mode": active_mode,
                "next": request.GET.get("next", ""),
            })

    return render(request, "login.html", {
        "register_form": register_form,
        "active_mode": active_mode,
        "next": request.GET.get("next", ""),
    })


def logout_view(request):
    logout(request)
    return redirect('home')

@user_passes_test(lambda u: u.is_staff)
def food_list(request):
    foods = Food.objects.all()
    return render(request, 'food_list.html', {'foods': foods})


@user_passes_test(lambda u: u.is_staff)
def add_food(request):
    if request.method == "POST":
        form = FoodForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('food_list')
    else:
        form = FoodForm()

    return render(request, 'add_food.html', {'form': form})

@user_passes_test(lambda u: u.is_staff)
def edit_food(request, id):
    food = get_object_or_404(Food, id=id)

    if request.method == "POST":
        form = FoodForm(request.POST, request.FILES, instance=food)
        if form.is_valid():
            form.save()
            return redirect('food_list')
    else:
        form = FoodForm(instance=food)

    return render(request, 'edit_food.html', {'form': form})


@login_required
@user_passes_test(lambda u: u.is_staff)
def delete_food(request, id):
    food = get_object_or_404(Food, id=id)

    if request.method == "POST":
        food.delete()
        return redirect('food_list')

    return render(request, 'delete_food.html', {'food': food}) 


@login_required(login_url='login')
def add_to_cart(request, id):
    food = get_object_or_404(Food, id=id)

    cart_item, created = Cart.objects.get_or_create(
        user=request.user,
        food=food
    )

    if not created:
        cart_item.quantity += 1
        cart_item.save()

    return redirect('cart')


def menu(request):
    search = request.GET.get('search', '')
    category = request.GET.get('category', '')

    foods = Food.objects.filter(available=True)

    if search:
        foods = foods.filter(name__icontains=search)

    if category:
        foods = foods.filter(category=category)

    categories = Food.objects.values_list(
        'category', flat=True
    ).distinct()

    return render(request, 'menu.html', {
        'foods': foods,
        'search': search,
        'category': category,
        'categories': categories,
    })


@login_required
def cart(request):
    cart_items = Cart.objects.filter(user=request.user)

    grand_total = 0

    for item in cart_items:
        item.total_price = item.food.price * item.quantity
        grand_total += item.total_price

    return render(request, "cart.html", {
        "cart_items": cart_items,
        "grand_total": grand_total,
    })


@login_required
def increase_quantity(request, id):
    cart_item = get_object_or_404(Cart, id=id, user=request.user)
    cart_item.quantity += 1
    cart_item.save()
    return redirect('cart')


@login_required
def decrease_quantity(request, id):
    cart_item = get_object_or_404(Cart, id=id, user=request.user)

    if cart_item.quantity > 1:
        cart_item.quantity -= 1
        cart_item.save()
    else:
        cart_item.delete()

    return redirect('cart')


@login_required
def remove_cart(request, id):
    cart_item = get_object_or_404(Cart, id=id, user=request.user)
    cart_item.delete()
    return redirect('cart')


@login_required
def checkout(request):
    cart_items = Cart.objects.filter(user=request.user)
    total = sum(item.food.price * item.quantity for item in cart_items)

    if request.method == "POST":
        address = request.POST.get("address")

        order = Order.objects.create(
            user=request.user,
            total_amount=total,
            address=address,
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                food=item.food,
                quantity=item.quantity,
                price=item.food.price,
            )

        subject = f"FoodHub | Order confirmation #{order.id}"
        safe_name = html_escape(request.user.get_full_name() or request.user.username)
        safe_address = html_escape(order.address or "Not provided")
        item_rows = order.orderitem_set.select_related("food").all()
        email_items = "".join(
            f"""<tr>
                <td style="padding:12px 10px;border-bottom:1px solid #eee;color:#332820;">{html_escape(row.food.name)}</td>
                <td style="padding:12px 10px;border-bottom:1px solid #eee;text-align:center;color:#66584f;">{row.quantity}</td>
                <td style="padding:12px 10px;border-bottom:1px solid #eee;text-align:right;color:#332820;">INR {row.price:.2f}</td>
                <td style="padding:12px 10px;border-bottom:1px solid #eee;text-align:right;font-weight:700;color:#332820;">INR {row.price * row.quantity:.2f}</td>
            </tr>"""
            for row in item_rows
        )

        text_content = (
            f"Hello {request.user.username},\\n\\n"
            f"Thank you for ordering with FoodHub. Your order #{order.id} has been received.\\n"
            f"Order date: {order.order_date.strftime('%d %b %Y, %I:%M %p')}\\n"
            f"Status: {order.status}\\n"
            f"Delivery address: {order.address}\\n"
            f"Total: INR {order.total_amount:.2f}\\n\\n"
            "Your detailed invoice is attached as a PDF.\\n"
            "Thank you for choosing FoodHub."
        )

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<body style="margin:0;padding:28px 12px;background:#f5f3f1;font-family:Arial,Helvetica,sans-serif;color:#30251f;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:650px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #eee7e1;">
    <tr><td style="padding:27px 32px;background:#25201d;color:#fff;">
      <div style="font-size:25px;font-weight:800;letter-spacing:.5px;">FOODHUB</div>
      <div style="margin-top:7px;color:#ffd7c8;font-size:12px;letter-spacing:1.5px;">ORDER CONFIRMATION</div>
    </td></tr>
    <tr><td style="padding:30px 32px 12px;">
      <p style="margin:0 0 8px;font-size:19px;font-weight:700;">Thanks for your order, {safe_name}!</p>
      <p style="margin:0;color:#756a63;font-size:13px;line-height:1.7;">We've received your order. Your invoice is attached to this email for your records.</p>
    </td></tr>
    <tr><td style="padding:18px 32px;">
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#fff6f0;border:1px solid #f5e2d7;border-radius:12px;">
        <tr>
          <td style="padding:15px;"><div style="font-size:10px;color:#9a8073;text-transform:uppercase;letter-spacing:1px;">Order number</div><div style="margin-top:5px;font-size:17px;font-weight:700;">#{order.id}</div></td>
          <td style="padding:15px;text-align:right;"><div style="font-size:10px;color:#9a8073;text-transform:uppercase;letter-spacing:1px;">Order status</div><div style="margin-top:5px;font-size:14px;font-weight:700;color:#e65b32;">{html_escape(order.status)}</div></td>
        </tr>
      </table>
    </td></tr>
    <tr><td style="padding:8px 32px 22px;">
      <div style="font-size:14px;font-weight:700;margin-bottom:10px;">Order summary</div>
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse;font-size:12px;">
        <thead><tr style="background:#faf7f4;color:#8a7b70;"><th align="left" style="padding:10px;">ITEM</th><th align="center" style="padding:10px;">QTY</th><th align="right" style="padding:10px;">PRICE</th><th align="right" style="padding:10px;">TOTAL</th></tr></thead>
        <tbody>{email_items}</tbody>
      </table>
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:14px;"><tr>
        <td style="padding:12px 0;color:#66584f;font-size:13px;">Order total</td>
        <td align="right" style="padding:12px 0;color:#e9572e;font-size:20px;font-weight:800;">INR {order.total_amount:.2f}</td>
      </tr></table>
    </td></tr>
    <tr><td style="padding:0 32px 25px;">
      <div style="font-size:13px;font-weight:700;margin-bottom:7px;">Delivery address</div>
      <div style="font-size:12px;line-height:1.7;color:#756a63;">{safe_address}</div>
    </td></tr>
    <tr><td style="padding:20px 32px;background:#faf7f4;color:#8a7b70;font-size:11px;line-height:1.7;">
      Thank you for choosing FoodHub.<br>Fresh food • Fast delivery • Best quality<br>
      <span style="color:#aaa;">This is an automated order email. Please keep the attached invoice for your records.</span>
    </td></tr>
  </table>
</body></html>"""

        # Email is optional: never let a missing/invalid email prevent checkout.
        recipient = (request.user.email or "").strip()
        recipient_is_valid = False
        if recipient:
            try:
                validate_email(recipient)
                recipient_is_valid = True
            except ValidationError:
                logger.warning(
                    "Skipping FoodHub order email for user_id=%s: invalid email address",
                    request.user.id,
                )

        if recipient_is_valid:
            try:
                message = EmailMultiAlternatives(
                    subject,
                    text_content,
                    settings.DEFAULT_FROM_EMAIL,
                    [recipient],
                )
                message.attach_alternative(html_content, "text/html")

                invoice_buffer = build_invoice_pdf(order, request.user)
                message.attach(
                    f"FoodHub_Invoice_{order.id}.pdf",
                    invoice_buffer.getvalue(),
                    "application/pdf",
                )
                # SMTP outages must not roll back a successfully created order.
                sent_count = message.send(fail_silently=True)
                if not sent_count:
                    messages.warning(
                        request,
                        "Your order was placed successfully, but the confirmation email could not be sent. "
                        "You can still download your invoice from My Orders.",
                    )
            except Exception:
                logger.exception(
                    "FoodHub order #%s was saved, but its confirmation email could not be sent",
                    order.id,
                )
                messages.warning(
                    request,
                    "Your order was placed successfully, but the confirmation email could not be sent. "
                    "You can still download your invoice from My Orders.",
                )
        else:
            messages.info(
                request,
                "Your order was placed successfully. Add a valid email address to your account "
                "to receive confirmation emails.",
            )

        cart_items.delete()

        return redirect("order_history")

    return render(request, "checkout.html", {
        "cart_items": cart_items,
        "total": total,
    })

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('orderitem_set__food').order_by('-order_date')
    return render(request, 'history.html', {'orders': orders})

@login_required
def food_detail(request, id):
    food = get_object_or_404(Food, id=id)

    if request.method == "POST":
        rating = request.POST.get("rating")
        comment = request.POST.get("comment", "").strip()

        if rating not in {"1", "2", "3", "4", "5"} or not comment:
            from django.contrib import messages
            messages.error(request, "Please choose a star rating and write a short review.")
            return redirect("food_detail", id=id)

        Review.objects.update_or_create(
            food=food,
            user=request.user,
            defaults={"rating": int(rating), "comment": comment}
        )
        from django.contrib import messages
        messages.success(request, "Thank you! Your review has been saved.")
        return redirect("food_detail", id=id)

    reviews = Review.objects.filter(food=food).select_related("user").order_by("-created_at")
    user_review = reviews.filter(user=request.user).first()

    average = reviews.aggregate(
        Avg("rating")
    )["rating__avg"]

    return render(request, "food_detail.html", {
        "food": food,
        "reviews": reviews,
        "average": average,
        "user_review": user_review,
    })



@login_required
@user_passes_test(lambda u: u.is_staff)
def admin_dashboard(request):
    total_users = User.objects.count()
    total_foods = Food.objects.count()
    total_orders = Order.objects.count()

    revenue = Order.objects.aggregate(
        total=Sum('total_amount')
    )['total'] or 0

    recent_orders = list(
        Order.objects.select_related('user').order_by('-order_date')[:5]
    )
    chart_orders = list(
        Order.objects.order_by('-order_date')[:7]
    )
    max_order_value = max(
        [float(order.total_amount) for order in chart_orders] or [1]
    ) or 1
    recent_order_bars = [
        {
            'id': order.id,
            'amount': order.total_amount,
            'width': max(8, round(float(order.total_amount) / max_order_value * 100)),
            'date': order.order_date.strftime('%d %b'),
        }
        for order in reversed(chart_orders)
    ]

    pending_orders = Order.objects.filter(status='Pending').count()
    preparing_orders = Order.objects.filter(status='Preparing').count()
    delivered_orders = Order.objects.filter(status='Delivered').count()
    cancelled_orders = Order.objects.filter(status='Cancelled').count()
    total_reviews = Review.objects.count()
    average_rating = Review.objects.aggregate(value=Avg('rating'))['value'] or 0
    active_foods = Food.objects.filter(available=True).count()
    unavailable_foods = Food.objects.filter(available=False).count()
    today_orders = Order.objects.filter(order_date__date=timezone.localdate()).count()

    context = {
        'pending_orders': pending_orders,
        'preparing_orders': preparing_orders,
        'delivered_orders': delivered_orders,
        'cancelled_orders': cancelled_orders,
        'total_reviews': total_reviews,
        'average_rating': average_rating,
        'active_foods': active_foods,
        'unavailable_foods': unavailable_foods,
        'today_orders': today_orders,
        'total_users': total_users,
        'total_foods': total_foods,
        'total_orders': total_orders,
        'revenue': revenue,
        'recent_orders': recent_orders,
        'recent_order_bars': recent_order_bars,
    }
    return render(request, 'dashboard.html', context)

@login_required
def wishlist(request):
    items = Wishlist.objects.filter(user=request.user)

    return render(request, 'wishlist.html', {
        'items': items
    })


@login_required
def add_to_wishlist(request, id):
    food = get_object_or_404(Food, id=id)

    Wishlist.objects.get_or_create(
        user=request.user,
        food=food
    )

    return redirect('wishlist')


@login_required
def remove_wishlist(request, id):
    item = get_object_or_404(
        Wishlist,
        id=id,
        user=request.user
    )

    item.delete()

    return redirect('wishlist')

def build_invoice_pdf(order, customer):
    """Create a clean, printable FoodHub invoice PDF in memory."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=18 * mm,
        title=f"FoodHub Invoice #{order.id}",
        author="FoodHub",
    )

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="Brand", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=23, leading=27, textColor=colors.HexColor("#f15b35"),
        alignment=0, spaceAfter=3,
    ))
    styles.add(ParagraphStyle(
        name="MutedSmall", parent=styles["Normal"], fontSize=8.5,
        leading=12, textColor=colors.HexColor("#756a63"),
    ))
    styles.add(ParagraphStyle(
        name="SectionHead", parent=styles["Heading2"], fontSize=11,
        leading=14, textColor=colors.HexColor("#30251f"),
        spaceBefore=15, spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        name="Cell", parent=styles["Normal"], fontSize=9,
        leading=13, textColor=colors.HexColor("#3b332e"),
    ))
    styles.add(ParagraphStyle(
        name="CellRight", parent=styles["Cell"], alignment=TA_RIGHT,
    ))

    story = []
    invoice_date = order.order_date.strftime("%d %B %Y, %I:%M %p")
    customer_name = customer.get_full_name() or customer.username
    safe_customer = html_escape(customer_name)
    safe_address = html_escape(order.address or "Not provided").replace("\\n", "<br/>")

    brand_table = Table([
        [Paragraph("FOODHUB", styles["Brand"]),
         Paragraph("<b>INVOICE</b><br/><font size='9' color='#756a63'>ORDER RECEIPT</font>", styles["CellRight"])]
    ], colWidths=[95 * mm, 75 * mm])
    brand_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LINEBELOW", (0, 0), (-1, -1), 2, colors.HexColor("#f15b35")),
    ]))
    story.extend([brand_table, Spacer(1, 10)])

    meta = [
        [Paragraph("<b>Invoice number</b><br/>FH-%05d" % order.id, styles["Cell"]),
         Paragraph("<b>Order date</b><br/>%s" % html_escape(invoice_date), styles["Cell"]),
         Paragraph("<b>Payment / order status</b><br/>%s" % html_escape(order.status), styles["Cell"])],
    ]
    meta_table = Table(meta, colWidths=[56 * mm, 57 * mm, 57 * mm])
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff5ef")),
        ("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#f1dfd4")),
        ("INNERGRID", (0, 0), (-1, -1), .4, colors.HexColor("#f1dfd4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
    ]))
    story.extend([meta_table, Spacer(1, 15)])

    customer_table = Table([
        [Paragraph("<b>BILLED TO</b><br/>%s<br/><font color='#756a63'>%s</font>" % (
            safe_customer, html_escape(customer.email or "Email not provided")), styles["Cell"]),
         Paragraph("<b>DELIVER TO</b><br/>%s" % safe_address, styles["Cell"])]
    ], colWidths=[85 * mm, 85 * mm])
    customer_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.extend([customer_table, Paragraph("Order details", styles["SectionHead"])])

    rows = [[
        Paragraph("<b>ITEM DESCRIPTION</b>", styles["Cell"]),
        Paragraph("<b>QTY</b>", styles["CellRight"]),
        Paragraph("<b>UNIT PRICE</b>", styles["CellRight"]),
        Paragraph("<b>LINE TOTAL</b>", styles["CellRight"]),
    ]]
    for item in order.orderitem_set.select_related("food").all():
        item_name = html_escape(item.food.name)
        unit = item.price
        line_total = unit * item.quantity
        rows.append([
            Paragraph(item_name, styles["Cell"]),
            Paragraph(str(item.quantity), styles["CellRight"]),
            Paragraph(f"INR {unit:,.2f}", styles["CellRight"]),
            Paragraph(f"INR {line_total:,.2f}", styles["CellRight"]),
        ])

    items_table = Table(rows, colWidths=[78 * mm, 18 * mm, 36 * mm, 38 * mm], repeatRows=1)
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#30251f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fcf8f5")]),
        ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#30251f")),
        ("LINEBELOW", (0, 1), (-1, -1), .35, colors.HexColor("#eee5df")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(items_table)

    total_table = Table([
        [Paragraph("<b>GRAND TOTAL</b>", styles["Cell"]),
         Paragraph(f"<b>INR {order.total_amount:,.2f}</b>", styles["CellRight"])]
    ], colWidths=[132 * mm, 38 * mm])
    total_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff1e9")),
        ("BOX", (0, 0), (-1, -1), .8, colors.HexColor("#f1d5c6")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#e9572e")),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 13),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
    ]))
    story.extend([Spacer(1, 12), total_table, Spacer(1, 28)])
    story.append(HRFlowable(width="100%", thickness=.6, color=colors.HexColor("#e9ded7")))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<b>Thank you for ordering with FoodHub.</b><br/>"
        "We appreciate your order. Please keep this invoice for your records.<br/>"
        "<font color='#8b7e75' size='8'>FoodHub | Fresh Food • Fast Delivery • Best Quality</font>",
        ParagraphStyle("Thanks", parent=styles["Normal"], alignment=1,
                       fontSize=9, leading=15, textColor=colors.HexColor("#51443c"))
    ))

    doc.build(story)
    buffer.seek(0)
    return buffer


@login_required
def download_invoice(request, id):
    order = get_object_or_404(Order, id=id, user=request.user)
    invoice_buffer = build_invoice_pdf(order, request.user)
    response = HttpResponse(invoice_buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="FoodHub_Invoice_{order.id}.pdf"'
    return response


@login_required
@user_passes_test(lambda u: u.is_staff)
def order_management(request):
    orders = Order.objects.select_related('user').prefetch_related(
        'orderitem_set__food'
    ).order_by('-order_date')

    search = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()
    if search:
        query = Q(user__username__icontains=search) | Q(user__email__icontains=search)
        if search.isdigit():
            query |= Q(id=int(search))
        orders = orders.filter(query)
    valid_statuses = dict(Order._meta.get_field('status').choices)
    if status in valid_statuses:
        orders = orders.filter(status=status)

    counts = {
        'all': Order.objects.count(),
        'pending': Order.objects.filter(status='Pending').count(),
        'preparing': Order.objects.filter(status='Preparing').count(),
        'delivery': Order.objects.filter(status='Out for Delivery').count(),
        'delivered': Order.objects.filter(status='Delivered').count(),
        'cancelled': Order.objects.filter(status='Cancelled').count(),
    }
    return render(request, 'order_management.html', {
        'orders': orders,
        'status_choices': Order._meta.get_field('status').choices,
        'search': search,
        'selected_status': status,
        'counts': counts,
    })


@login_required
@user_passes_test(lambda u: u.is_staff)
def export_orders_csv(request):
    orders = Order.objects.select_related('user').prefetch_related(
        'orderitem_set__food'
    ).order_by('-order_date')
    status = request.GET.get('status', '').strip()
    search = request.GET.get('q', '').strip()
    if status in dict(Order._meta.get_field('status').choices):
        orders = orders.filter(status=status)
    if search:
        query = Q(user__username__icontains=search) | Q(user__email__icontains=search)
        if search.isdigit():
            query |= Q(id=int(search))
        orders = orders.filter(query)

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="foodhub_orders_report.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(['Order ID', 'Customer', 'Email', 'Order Date', 'Status',
                     'Delivery Address', 'Items', 'Total (INR)'])
    for order in orders:
        item_summary = '; '.join(
            f'{item.food.name} x {item.quantity}'
            for item in order.orderitem_set.all()
        )
        writer.writerow([
            order.id, order.user.username, order.user.email,
            timezone.localtime(order.order_date).strftime('%d-%m-%Y %I:%M %p'),
            order.status, order.address, item_summary, str(order.total_amount)
        ])
    return response


@login_required
@user_passes_test(lambda u: u.is_staff)
def customer_management(request):
    customers = User.objects.annotate(
        order_count=Count('order', distinct=True),
        customer_spend=Sum('order__total_amount'),
    ).order_by('-date_joined')
    search = request.GET.get('q', '').strip()
    account_type = request.GET.get('type', 'customers')
    if search:
        customers = customers.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )
    if account_type == 'staff':
        customers = customers.filter(is_staff=True)
    elif account_type == 'active':
        customers = customers.filter(is_active=True, is_staff=False)
    elif account_type == 'inactive':
        customers = customers.filter(is_active=False)
    else:
        customers = customers.filter(is_staff=False)

    return render(request, 'customer_management.html', {
        'customers': customers,
        'search': search,
        'account_type': account_type,
        'total_customers': User.objects.filter(is_staff=False).count(),
        'active_customers': User.objects.filter(is_staff=False, is_active=True).count(),
        'inactive_customers': User.objects.filter(is_staff=False, is_active=False).count(),
    })


@login_required
@user_passes_test(lambda u: u.is_staff)
@require_POST
def toggle_customer_status(request, id):
    customer = get_object_or_404(User, id=id, is_staff=False, is_superuser=False)
    if customer.id == request.user.id:
        messages.error(request, "You cannot change your own account status here.")
    else:
        customer.is_active = not customer.is_active
        customer.save(update_fields=['is_active'])
        state = "activated" if customer.is_active else "deactivated"
        messages.success(request, f"Customer {customer.username} has been {state}.")
    return redirect('customer_management')


@login_required
@user_passes_test(lambda u: u.is_staff)
@require_POST
def update_order_status(request, id):
    order = get_object_or_404(Order, id=id)

    new_status = request.POST.get('status')
    valid_statuses = dict(
        Order._meta.get_field('status').choices
    )

    if new_status not in valid_statuses:
        messages.error(request, "Invalid order status.")
        return redirect('order_management')

    order.status = new_status
    order.save(update_fields=['status'])

    messages.success(request, f"Order #{order.id} status updated.")

    return redirect('order_management')

