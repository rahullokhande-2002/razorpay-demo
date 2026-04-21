from django.db import models

class Payment(models.Model):
    """
    Model to store payment information
    """
    PLAN_CHOICES = [
        ('basic', 'Basic Plan - ₹500'),
        ('premium', 'Premium Plan - ₹1000'),
        ('custom', 'Custom Plan'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
    ]

    # User Information
    name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=15, blank=True)

    # Payment Details
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES)
    amount = models.IntegerField()  # Amount in paise (e.g., 50000 = ₹500)
    currency = models.CharField(max_length=5, default='INR')
    
    # Razorpay Details
    razorpay_order_id = models.CharField(max_length=100, unique=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=256, blank=True, null=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'

    def __str__(self):
        return f"{self.name} - {self.plan} - {self.status}"
