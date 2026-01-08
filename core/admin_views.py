from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Count, Avg, Sum
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from rest_framework import viewsets, status, generics, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny, BasePermission
from rest_framework.views import APIView
from rest_framework.authtoken.models import Token
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.pagination import PageNumberPagination
from .models import *
from .serializers import *
import json
from datetime import datetime

# ============== Admin Views ==============

class IsAdminUser(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.user.is_staff or 
            (hasattr(request.user, 'profile') and request.user.profile.role == 'admin')
        )

@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_dashboard(request):
    """Admin dashboard data"""
    try:
        # Statistics
        total_users = User.objects.count()
        total_courses = Course.objects.count()
        total_content = Content.objects.count()
        active_users = User.objects.filter(is_active=True).count()
        
        # Recent enrollments
        recent_enrollments = Enrollment.objects.filter(
            is_active=True
        ).select_related('user', 'course').order_by('-enrolled_at')[:10]
        
        # Unread messages
        unread_messages = Message.objects.filter(is_read=False).count()
        
        # Recent content
        recent_content = Content.objects.order_by('-created_at')[:5]
        
        # User growth (last 30 days)
        thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
        new_users = User.objects.filter(date_joined__gte=thirty_days_ago).count()
        
        # Course enrollments
        course_enrollments = Enrollment.objects.filter(
            enrolled_at__gte=thirty_days_ago
        ).count()
        
        stats = {
            'total_users': total_users,
            'active_users': active_users,
            'new_users': new_users,
            'total_courses': total_courses,
            'total_content': total_content,
            'course_enrollments': course_enrollments,
            'unread_messages': unread_messages,
        }
        
        recent_activity = []
        
        # Add enrollment activities
        for enrollment in recent_enrollments:
            recent_activity.append({
                'title': f'New Enrollment',
                'description': f'{enrollment.user.username} enrolled in {enrollment.course.title}',
                'time': timezone.localtime(enrollment.enrolled_at).strftime('%b %d, %H:%M'),
                'icon': 'user-graduate'
            })
        
        # Add content activities
        for content in recent_content:
            recent_activity.append({
                'title': 'New Content Added',
                'description': f'{content.title} uploaded by {content.uploaded_by.username}',
                'time': timezone.localtime(content.created_at).strftime('%b %d, %H:%M'),
                'icon': 'file-upload'
            })
        
        return Response({
            'stats': stats,
            'recent_activity': recent_activity[:10]  # Limit to 10 activities
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_users_list(request):
    """List all users - accessible to admin and instructors"""
    # Check if user is admin or instructor
    if not (request.user.is_staff or 
            (hasattr(request.user, 'profile') and request.user.profile.role == 'instructor')):
        return Response({'error': 'Permission denied'}, status=403)
    
    # For instructors, only show students and admin
    if hasattr(request.user, 'profile') and request.user.profile.role == 'instructor':
        users = User.objects.filter(
            Q(profile__role='student') | Q(is_staff=True)
        ).select_related('profile')
    else:
        # For admin, show all users
        users = User.objects.all().select_related('profile')
    
    data = []
    
    for user in users:
        try:
            profile = user.profile
            role = profile.role
            profile_picture = profile.profile_picture.url if profile.profile_picture else None
        except UserProfile.DoesNotExist:
            role = 'student'
            profile_picture = None
        
        data.append({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'date_joined': user.date_joined.isoformat() if user.date_joined else None,
            'is_active': user.is_active,
            'is_staff': user.is_staff,
            'role': role,
            'profile_picture': profile_picture,
            'last_login': user.last_login.isoformat() if user.last_login else None
        })
    
    return Response(data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_details(request, user_id):
    """Get user details by ID - accessible to admin and instructors"""
    # Check if user is admin or instructor
    if not (request.user.is_staff or 
            (hasattr(request.user, 'profile') and request.user.profile.role == 'instructor')):
        return Response({'error': 'Permission denied'}, status=403)
    
    try:
        user = User.objects.get(id=user_id)
        
        # For instructors, only allow viewing students and admin
        if (hasattr(request.user, 'profile') and 
            request.user.profile.role == 'instructor' and
            hasattr(user, 'profile') and
            user.profile.role not in ['student', 'admin']):
            return Response({'error': 'Permission denied'}, status=403)
        
        try:
            profile = user.profile
            role = profile.role
            profile_picture = profile.profile_picture.url if profile.profile_picture else None
            bio = profile.bio
            phone = profile.phone
        except UserProfile.DoesNotExist:
            role = 'student'
            profile_picture = None
            bio = ''
            phone = ''
        
        data = {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'date_joined': user.date_joined.isoformat() if user.date_joined else None,
            'is_active': user.is_active,
            'is_staff': user.is_staff,
            'role': role,
            'profile_picture': profile_picture,
            'bio': bio,
            'phone': phone,
            'last_login': user.last_login.isoformat() if user.last_login else None
        }
        
        return Response(data)
        
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=404)
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_create_user(request):
    """Create a new user (admin only)"""
    try:
        username = request.data.get('username')
        email = request.data.get('email')
        password = request.data.get('password')
        role = request.data.get('role', 'student')
        
        if not username or not email or not password:
            return Response({'error': 'Username, email and password are required'}, status=400)
        
        if User.objects.filter(username=username).exists():
            return Response({'error': 'Username already exists'}, status=400)
        
        if User.objects.filter(email=email).exists():
            return Response({'error': 'Email already exists'}, status=400)
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            is_active=True
        )
        
        # Create or update profile
        try:
            profile = user.profile
            profile.role = role
            profile.save()
        except UserProfile.DoesNotExist:
            UserProfile.objects.create(user=user, role=role)
        
        return Response({
            'success': True,
            'message': f'User {username} created successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['DELETE'])
@permission_classes([IsAdminUser])
def admin_delete_user(request, user_id):
    """Delete a user (admin only)"""
    try:
        if request.user.id == user_id:
            return Response({'error': 'Cannot delete your own account'}, status=400)
        
        user = get_object_or_404(User, id=user_id)
        username = user.username
        user.delete()
        
        return Response({
            'success': True,
            'message': f'User {username} deleted successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_toggle_user_status(request, user_id):
    """Toggle user active status"""
    try:
        if request.user.id == user_id:
            return Response({'error': 'Cannot change your own status'}, status=400)
        
        user = get_object_or_404(User, id=user_id)
        user.is_active = not user.is_active
        user.save()
        
        status_text = 'activated' if user.is_active else 'deactivated'
        
        return Response({
            'success': True,
            'message': f'User {user.username} {status_text} successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_courses_list(request):
    """List all courses for admin"""
    courses = Course.objects.all()
    serializer = CourseSerializer(courses, many=True, context={'request': request})
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_content_list(request):
    """List all content for admin"""
    content = Content.objects.all().select_related('category', 'uploaded_by')
    serializer = ContentSerializer(content, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_messages_list(request):
    """List all messages for admin"""
    messages = Message.objects.all().select_related('sender', 'receiver')
    serializer = DashboardMessageSerializer(messages, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_categories_list(request):
    """List all categories for admin"""
    categories = Category.objects.annotate(
        content_count=Count('contents')
    ).all()
    serializer = CategorySerializer(categories, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_create_category(request):
    """Create a new category (admin only)"""
    try:
        name = request.data.get('name')
        description = request.data.get('description', '')
        icon = request.data.get('icon', 'fas fa-folder')
        
        if not name:
            return Response({'error': 'Category name is required'}, status=400)
        
        category = Category.objects.create(
            name=name,
            description=description,
            icon=icon
        )
        
        return Response({
            'success': True,
            'message': f'Category {name} created successfully',
            'category': CategorySerializer(category).data
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['DELETE'])
@permission_classes([IsAdminUser])
def admin_delete_category(request, category_id):
    """Delete a category (admin only)"""
    try:
        category = get_object_or_404(Category, id=category_id)
        name = category.name
        
        # Check if category has content
        if category.contents.exists():
            return Response({
                'error': f'Cannot delete category "{name}" because it contains content'
            }, status=400)
        
        category.delete()
        
        return Response({
            'success': True,
            'message': f'Category {name} deleted successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_toggle_course_status(request, course_id):
    """Toggle course active status"""
    try:
        course = get_object_or_404(Course, id=course_id)
        course.is_active = not course.is_active
        course.save()
        
        status_text = 'activated' if course.is_active else 'deactivated'
        
        return Response({
            'success': True,
            'message': f'Course {course.title} {status_text} successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_delete_course(request, course_id):
    """Delete a course (admin only)"""
    try:
        course = get_object_or_404(Course, id=course_id)
        title = course.title
        
        # Soft delete (change status) instead of hard delete
        course.is_active = False
        course.save()
        
        return Response({
            'success': True,
            'message': f'Course {title} deactivated successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['DELETE'])
@permission_classes([IsAdminUser])
def admin_delete_content(request, content_id):
    """Delete content (admin only)"""
    try:
        content = get_object_or_404(Content, id=content_id)
        title = content.title
        
        # Delete the file from storage
        if content.file:
            content.file.delete(save=False)
        
        content.delete()
        
        return Response({
            'success': True,
            'message': f'Content {title} deleted successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['DELETE'])
@permission_classes([IsAdminUser])
def admin_delete_message(request, message_id):
    """Delete a message (admin only)"""
    try:
        message = get_object_or_404(Message, id=message_id)
        message.delete()
        
        return Response({
            'success': True,
            'message': 'Message deleted successfully'
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

# Template view for admin panel
@login_required
def admin_panel(request):
    """Admin panel template view"""
    # Check if user is admin
    if not request.user.is_staff and not (hasattr(request.user, 'profile') and request.user.profile.role == 'admin'):
        return redirect('home')
    
    context = {
        'user': request.user,
        'is_authenticated': request.user.is_authenticated,
    }
    
    return render(request, 'admin_panel.html', context)
