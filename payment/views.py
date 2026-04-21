from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.mail import send_mail
from django.conf import settings
from django.contrib import messages

import razorpay
import json
import hmac
import hashlib

from .models import Payment

razorpay_client = razorpay.Client(
    auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
)

PLAN_PRICES = {
    'basic': 50000,
    'premium': 100000,
    'custom': 250000,
}


def subscription_page(request):
    plans = [
        {'name': 'Basic',   'key': 'basic',   'price': '₹500',  'features': ['Feature 1', 'Feature 2', 'Basic Support']},
        {'name': 'Premium', 'key': 'premium', 'price': '₹1000', 'features': ['All Basic Features', 'Feature 3', 'Feature 4', 'Priority Support']},
        {'name': 'Custom',  'key': 'custom',  'price': '₹2500', 'features': ['All Premium Features', 'Custom Support', 'Dedicated Account Manager', '24/7 Support']},
    ]
    return render(request, 'payment/subscription.html', {'plans': plans})


def create_order(request):
    if request.method == 'POST':
        name  = request.POST.get('name')
        email = request.POST.get('email')
        plan  = request.POST.get('plan')
        phone = request.POST.get('phone', '')

        if not all([name, email, plan]):
            messages.error(request, 'Please fill all required fields')
            return redirect('subscription_page')

        if plan not in PLAN_PRICES:
            messages.error(request, 'Invalid plan selected')
            return redirect('subscription_page')

        amount = PLAN_PRICES[plan]

        try:
            # ✅ FIXED: pass a dict to order.create()
            razorpay_order = razorpay_client.order.create(dict(
                amount=amount,
                currency='INR',
                payment_capture=1
            ))

            order_id = razorpay_order['id']

            Payment.objects.create(
                name=name,
                email=email,
                phone=phone,
                plan=plan,
                amount=amount,
                currency='INR',
                razorpay_order_id=order_id,
                status='pending'
            )

            context = {
                'order_id':         order_id,
                'amount':           amount,
                'amount_in_rupees': amount // 100,
                'name':             name,
                'email':            email,
                'plan':             plan,
                'razorpay_key_id':  settings.RAZORPAY_KEY_ID,
            }
            return render(request, 'payment/payment.html', context)

        except Exception as e:
            messages.error(request, f'Error creating order: {str(e)}')
            return redirect('subscription_page')

    return redirect('subscription_page')


@csrf_exempt
def verify_payment(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            razorpay_payment_id = data.get('razorpay_payment_id')
            razorpay_order_id   = data.get('razorpay_order_id')
            razorpay_signature  = data.get('razorpay_signature')

            payment = Payment.objects.get(razorpay_order_id=razorpay_order_id)

            # ✅ FIXED: hmac.new → hmac.new (correct usage)
            signature_data = f"{razorpay_order_id}|{razorpay_payment_id}"
            generated_sig  = hmac.new(
                settings.RAZORPAY_KEY_SECRET.encode(),
                signature_data.encode(),
                hashlib.sha256
            ).hexdigest()

            if generated_sig == razorpay_signature:
                payment.razorpay_payment_id = razorpay_payment_id
                payment.razorpay_signature  = razorpay_signature
                payment.status              = 'success'
                payment.save()

                send_confirmation_email(payment)

                return JsonResponse({
                    'status':       'success',
                    'message':      'Payment verified successfully',
                    'redirect_url': '/payment/payment-success/'
                })
            else:
                payment.status = 'failed'
                payment.save()
                return JsonResponse({
                    'status':       'failed',
                    'message':      'Signature verification failed',
                    'redirect_url': '/payment/payment-failure/'
                }, status=400)

        except Payment.DoesNotExist:
            return JsonResponse({'status': 'error', 'message': 'Payment record not found'}, status=400)
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


def send_confirmation_email(payment):
    subject = 'Payment Confirmation - Subscription Activated'
    message = f"""
Dear {payment.name},

Thank you for your subscription!

PAYMENT DETAILS
---------------
Plan       : {payment.plan.upper()}
Amount Paid: Rs.{payment.amount // 100}
Payment ID : {payment.razorpay_payment_id}
Order ID   : {payment.razorpay_order_id}
Status     : SUCCESS

Thank you for choosing us!

Best regards,
Payment Team
    """
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[payment.email],
            fail_silently=False,
        )
        print(f'Email sent to {payment.email}')
    except Exception as e:
        print(f'Email failed: {e}')


def payment_success(request):
    return render(request, 'payment/success.html')


def payment_failure(request):
    return render(request, 'payment/failure.html')