"""
URL configuration for config project.
"""
from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect

def home_redirect(request):
    """Redirect root URL to payment page"""
    return redirect('subscription_page')

urlpatterns = [
    path('', home_redirect, name='home'),  
    path('admin/', admin.site.urls),
    path('payment/', include('payment.urls')), 
]
