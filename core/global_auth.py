# views.py
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.models import User
from .forms import CIDAMLoginForm, CIDAMSetPasswordForm
from .models import UserProfile

def login_page(request):
    """Single page login view with password reset functionality"""
    if request.user.is_authenticated:
        return redirect_based_on_role(request.user)
    
    context = {}
    
    # Handle AJAX login
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        action = request.POST.get('action')
        
        if action == 'login':
            return handle_login_ajax(request)
        elif action == 'reset_request':
            return handle_password_reset_request(request)
        elif action == 'reset_confirm':
            return handle_password_reset_confirm(request)
    
    # Handle normal GET request
    elif request.method == 'GET':
        reset_token = request.GET.get('token', '')
        reset_uid = request.GET.get('uid', '')
        
        if reset_token and reset_uid:
            try:
                uid = force_str(urlsafe_base64_decode(reset_uid))
                user = User.objects.get(pk=uid)
                
                if default_token_generator.check_token(user, reset_token):
                    context['reset_mode'] = True
                    context['reset_uid'] = reset_uid
                    context['reset_token'] = reset_token
                    context['reset_email'] = user.email
                else:
                    messages.error(request, 'Invalid or expired reset link.')
            except (User.DoesNotExist, ValueError, TypeError):
                messages.error(request, 'Invalid reset link.')
    
    return render(request, 'auth/login.html', context)

def handle_login_ajax(request):
    """Handle AJAX login request"""
    username = request.POST.get('username')
    password = request.POST.get('password')
    remember_me = request.POST.get('remember_me') == 'true'
    
    if not username or not password:
        return JsonResponse({
            'success': False,
            'message': 'Please enter both username and password.'
        })
    
    user = authenticate(username=username, password=password)
    
    if user is not None:
        if not user.is_active:
            return JsonResponse({
                'success': False,
                'message': 'Your account is inactive.'
            })
        
        login(request, user)
        
        if not remember_me:
            request.session.set_expiry(0)  # Session expires when browser closes
        
        return JsonResponse({
            'success': True,
            'redirect_url': get_redirect_url(user)
        })
    else:
        return JsonResponse({
            'success': False,
            'message': 'Invalid username or password.'
        })

def handle_password_reset_request(request):
    """Handle AJAX password reset request"""
    email = request.POST.get('email')
    
    if not email:
        return JsonResponse({
            'success': False,
            'message': 'Please enter your email address.'
        })
    
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'No account found with this email address.'
        })
    
    # Generate reset token
    token = default_token_generator.make_token(user)
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    
    # Build reset URL
    reset_url = f"{request.scheme}://{request.get_host()}/login?uid={uid}&token={token}"
    
    # Send email
    subject = 'Password Reset Request - CIDAM'
    message = render_to_string('auth/reset_email.txt', {
        'user': user,
        'reset_url': reset_url,
        'domain': request.get_host(),
    })
    
    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Password reset instructions have been sent to your email.'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': 'Failed to send reset email. Please try again later.'
        })

def handle_password_reset_confirm(request):
    """Handle AJAX password reset confirmation"""
    uid = request.POST.get('uid')
    token = request.POST.get('token')
    password1 = request.POST.get('password1')
    password2 = request.POST.get('password2')
    
    if not all([uid, token, password1, password2]):
        return JsonResponse({
            'success': False,
            'message': 'All fields are required.'
        })
    
    if password1 != password2:
        return JsonResponse({
            'success': False,
            'message': 'Passwords do not match.'
        })
    
    try:
        uid_decoded = force_str(urlsafe_base64_decode(uid))
        user = User.objects.get(pk=uid_decoded)
    except (User.DoesNotExist, ValueError, TypeError):
        return JsonResponse({
            'success': False,
            'message': 'Invalid reset link.'
        })
    
    if not default_token_generator.check_token(user, token):
        return JsonResponse({
            'success': False,
            'message': 'Invalid or expired reset token.'
        })
    
    # Set new password
    user.set_password(password1)
    user.save()
    
    # Auto login after password reset
    login(request, user)
    
    return JsonResponse({
        'success': True,
        'message': 'Your password has been reset successfully!',
        'redirect_url': get_redirect_url(user)
    })

def get_redirect_url(user):
    """Get redirect URL based on user role"""
    try:
        profile = user.profile
        if profile.role == 'student':
            return '/student/dashboard/'
        elif profile.role == 'instructor':
            return '/instructor/dashboard/'
        elif profile.role == 'admin':
            return '/cdam/admin/'
    except UserProfile.DoesNotExist:
        # Create profile if it doesn't exist
        UserProfile.objects.create(user=user, role='student')
    
    return '/'

def redirect_based_on_role(user):
    """Redirect user based on role"""
    return redirect(get_redirect_url(user))

@login_required
def logout_view(request):
    """Handle logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')

