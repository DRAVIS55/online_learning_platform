#============= INSTRUCTOR View ==============
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Count, Avg, Sum, F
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
from decimal import Decimal, InvalidOperation
import traceback
import os
from django.conf import settings

# ============== INSTRUCTOR Views ==============

class IsInstructor(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.user.profile.role == 'instructor' or 
            request.user.is_staff
        )

@login_required
def instructor_view(request):
    """Main instructor dashboard view"""
    try:
        # Check if user is an instructor
        if not hasattr(request.user, 'profile'):
            # Create profile if it doesn't exist
            UserProfile.objects.create(user=request.user, role='student')
            return redirect('home')
        
        if not (request.user.profile.role == 'instructor' or request.user.is_staff):
            return redirect('home')
        
        # Get user profile
        profile = request.user.profile
        
        # Get profile picture URL safely - IMPROVED VERSION
        profile_picture_url = '/static/images/default-avatar.png'  # Default path
        
        if profile.profile_picture:
            try:
                # Check if file exists
                if profile.profile_picture and hasattr(profile.profile_picture, 'url'):
                    profile_picture_url = profile.profile_picture.url
            except (ValueError, AttributeError):
                pass  # Use default
        
        # Get instructor-specific data
        courses = Course.objects.filter(instructor=request.user.username)
        total_courses = courses.count()
        
        # Get total students
        total_students = Enrollment.objects.filter(
            course__instructor=request.user.username,
            is_active=True
        ).values('user').distinct().count()
        
        # Get recent enrollments
        recent_enrollments = Enrollment.objects.filter(
            course__instructor=request.user.username
        ).select_related('user', 'course').order_by('-enrolled_at')[:5]
        
        # Get unread notifications
        unread_notifications = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()
        
        # Get unread messages
        unread_messages = Message.objects.filter(
            receiver=request.user,
            is_read=False
        ).count()
        
        # Get recent content
        recent_content = CourseContent.objects.filter(
            course__instructor=request.user.username
        ).select_related('course').order_by('-created_at')[:5]
        
        # Get categories for dropdown
        categories = Category.objects.all()
        
        # Get all courses for the instructor with stats using aggregation
        instructor_courses = Course.objects.filter(
            instructor=request.user.username
        ).annotate(
            student_count=Count('enrollments', filter=Q(enrollments__is_active=True)),
            avg_rating=Avg('reviews__rating'),
            content_count=Count('contents')
        ).order_by('-created_at')[:10]
        
        context = {
            'user': request.user,
            'user_profile': profile,
            'user_role': profile.role,
            'profile_picture': profile_picture_url,  # Now it's a string URL
            'total_courses': total_courses,
            'total_students': total_students,
            'recent_enrollments': recent_enrollments,
            'unread_notifications': unread_notifications,
            'unread_messages': unread_messages,
            'recent_content': recent_content,
            'categories': categories,
            'instructor_courses': instructor_courses,
        }
        
        return render(request, 'instructor_dashboard.html', context)
        
    except Exception as e:
        print(f"Instructor dashboard error: {e}")
        traceback.print_exc()
        return redirect('/student/dashboard/')

@api_view(['POST'])
@permission_classes([IsInstructor])
def instructor_create_course(request):
    """Create a new course for instructor"""
    try:
        print("=== INSTRUCTOR CREATE COURSE REQUEST ===")
        print("Request method:", request.method)
        print("Request content type:", request.content_type)
        print("Request POST data:", dict(request.POST))
        print("Request FILES:", dict(request.FILES))
        
        # Use request.POST for form data, not request.data
        title = request.POST.get('title')
        description = request.POST.get('description')
        category = request.POST.get('category')
        level = request.POST.get('level')
        duration = request.POST.get('duration', '')
        price = request.POST.get('price', 0)
        prerequisites = request.POST.get('prerequisites', '')
        learning_objectives = request.POST.get('learning_objectives', '')
        instructor = request.user.username
        
        print("\nExtracted values:")
        print(f"  Title: {title}")
        print(f"  Description: {description}")
        print(f"  Category: {category}")
        print(f"  Level: {level}")
        print(f"  Instructor: {instructor}")
        print(f"  Price: {price}")
        print(f"  Has thumbnail: 'thumbnail' in request.FILES = {'thumbnail' in request.FILES}")
        
        # Validate required fields
        validation_errors = []
        if not title:
            validation_errors.append('Title is required')
        if not description:
            validation_errors.append('Description is required')
        if not category:
            validation_errors.append('Category is required')
        if not level:
            validation_errors.append('Level is required')
        
        if validation_errors:
            print(f"Validation errors: {validation_errors}")
            return Response({
                'error': 'Validation failed',
                'details': validation_errors
            }, status=400)
        
        # Convert price to Decimal
        try:
            price = Decimal(str(price)) if price else Decimal('0')
        except (ValueError, InvalidOperation):
            price = Decimal('0')
        
        # Create course
        course = Course.objects.create(
            title=title.strip(),
            description=description.strip(),
            category=category.strip(),
            duration=duration.strip(),
            level=level,
            instructor=instructor,
            price=price,
            prerequisites=prerequisites.strip(),
            learning_objectives=learning_objectives.strip(),
            is_active=True
        )
        
        # Handle thumbnail if provided
        if 'thumbnail' in request.FILES:
            thumbnail = request.FILES['thumbnail']
            print(f"Thumbnail details: name={thumbnail.name}, size={thumbnail.size}, type={thumbnail.content_type}")
            
            # Validate image file
            if thumbnail.content_type not in ['image/jpeg', 'image/png', 'image/gif', 'image/webp']:
                print(f"Invalid thumbnail type: {thumbnail.content_type}")
            else:
                course.thumbnail = thumbnail
                course.save()
                print("Thumbnail saved successfully")
        
        print(f"Course created successfully with ID: {course.id}")
        
        # Serialize response
        course_data = {
            'id': course.id,
            'title': course.title,
            'description': course.description,
            'category': course.category,
            'duration': course.duration,
            'level': course.level,
            'instructor': course.instructor,
            'price': float(course.price) if course.price else 0,
            'thumbnail': course.thumbnail.url if course.thumbnail else None,
            'is_active': course.is_active,
            'created_at': course.created_at.isoformat(),
            'student_count': 0,
            'avg_rating': 0,
            'content_count': 0,
            'completion_count': 0
        }
        
        print("Returning response:", course_data)
        return Response(course_data, status=201)
        
    except Exception as e:
        print(f"Error creating course: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['PUT'])
@permission_classes([IsInstructor])
def instructor_update_course(request, course_id):
    """Update a course for instructor"""
    try:
        # Get the course
        course = get_object_or_404(
            Course, 
            id=course_id,
            instructor=request.user.username
        )
        
        # Update fields
        fields_to_update = [
            'title', 'description', 'category', 'level', 
            'duration', 'price', 'prerequisites', 'learning_objectives'
        ]
        
        for field in fields_to_update:
            if field in request.data:
                setattr(course, field, request.data[field])
        
        # Handle thumbnail if provided
        thumbnail = request.FILES.get('thumbnail')
        if thumbnail:
            course.thumbnail = thumbnail
        
        course.save()
        
        # Serialize response
        course_data = {
            'id': course.id,
            'title': course.title,
            'description': course.description,
            'category': course.category,
            'duration': course.duration,
            'level': course.level,
            'instructor': course.instructor,
            'price': float(course.price) if course.price else 0,
            'thumbnail': course.thumbnail.url if course.thumbnail else None,
            'is_active': course.is_active,
            'created_at': course.created_at.isoformat()
        }
        
        return Response(course_data)
        
    except Exception as e:
        print(f"Error updating course: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['DELETE'])
@permission_classes([IsInstructor])
def instructor_delete_course(request, course_id):
    """Delete a course for instructor"""
    try:
        course = get_object_or_404(
            Course, 
            id=course_id,
            instructor=request.user.username
        )
        
        course.delete()
        
        return Response({'success': True, 'message': 'Course deleted successfully'})
        
    except Exception as e:
        print(f"Error deleting course: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([IsInstructor])
def instructor_courses(request):
    """Get courses taught by the instructor with detailed statistics"""
    try:
        # Get courses with annotations - FIXED: Use alias for annotated fields
        courses = Course.objects.filter(
            instructor=request.user.username
        ).annotate(
            annotated_student_count=Count('enrollments', filter=Q(enrollments__is_active=True)),
            annotated_avg_rating=Avg('reviews__rating'),
            annotated_content_count=Count('contents'),
            annotated_completion_count=Count('enrollments', filter=Q(enrollments__completed_at__isnull=False))
        ).order_by('-created_at')
        
        # Manually serialize the data to avoid serializer errors
        data = []
        for course in courses:
            # Get annotations from queryset
            student_count = getattr(course, 'annotated_student_count', 0)
            avg_rating = getattr(course, 'annotated_avg_rating', 0)
            content_count = getattr(course, 'annotated_content_count', 0)
            completion_count = getattr(course, 'annotated_completion_count', 0)
            
            # Get thumbnail URL safely
            thumbnail_url = None
            if course.thumbnail:
                try:
                    thumbnail_url = course.thumbnail.url
                except (ValueError, AttributeError):
                    thumbnail_url = None
            
            data.append({
                'id': course.id,
                'title': course.title or 'Untitled Course',
                'description': course.description or '',
                'category': course.category or 'Uncategorized',
                'duration': course.duration or 'N/A',
                'level': course.level or 'beginner',
                'instructor': course.instructor or request.user.username,
                'price': float(course.price) if course.price else 0.0,
                'thumbnail': thumbnail_url,
                'is_active': course.is_active,
                'created_at': course.created_at.isoformat() if course.created_at else None,
                'student_count': student_count,
                'avg_rating': float(avg_rating) if avg_rating else 0.0,
                'content_count': content_count,
                'completion_count': completion_count
            })
        
        return Response(data)
        
    except Exception as e:
        print(f"Error in instructor_courses: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([IsInstructor])
def instructor_students(request):
    """Get students enrolled in instructor's courses with progress"""
    try:
        enrollments = Enrollment.objects.filter(
            course__instructor=request.user.username,
            is_active=True
        ).select_related('user', 'user__profile', 'course').order_by('-enrolled_at')
        
        data = []
        for enrollment in enrollments:
            # Get completed content count
            completed_content = ContentProgress.objects.filter(
                enrollment=enrollment,
                is_completed=True
            ).count()
            
            total_content = enrollment.course.contents.count()
            progress = 0
            if total_content > 0:
                progress = (completed_content / total_content) * 100
            
            # Get user profile picture
            profile_picture = '/static/images/default-avatar.png'
            if hasattr(enrollment.user, 'profile') and enrollment.user.profile.profile_picture:
                try:
                    if enrollment.user.profile.profile_picture:
                        profile_picture = enrollment.user.profile.profile_picture.url
                except:
                    pass
            
            # Get user name
            user_name = enrollment.user.username
            if enrollment.user.first_name or enrollment.user.last_name:
                user_name = f"{enrollment.user.first_name} {enrollment.user.last_name}".strip()
            
            # Get last accessed time
            last_accessed = None
            last_progress = enrollment.content_progress.order_by('-last_accessed').first()
            if last_progress:
                last_accessed = last_progress.last_accessed.isoformat()
            
            data.append({
                'id': enrollment.id,
                'user_id': enrollment.user.id,
                'user_name': user_name,
                'user_email': enrollment.user.email,
                'user_profile_picture': profile_picture,
                'course_id': enrollment.course.id,
                'course_title': enrollment.course.title or 'Untitled Course',
                'enrolled_at': enrollment.enrolled_at.isoformat() if enrollment.enrolled_at else None,
                'progress': round(progress, 1),
                'completed_content': completed_content,
                'total_content': total_content,
                'total_time_spent': 0,  # You can calculate this if needed
                'is_active': enrollment.is_active,
                'completed_at': enrollment.completed_at.isoformat() if enrollment.completed_at else None,
                'last_accessed': last_accessed
            })
        
        return Response(data)
        
    except Exception as e:
        print(f"Error in instructor_students: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([IsInstructor])
def instructor_statistics(request):
    """Get statistics for instructor dashboard"""
    try:
        user = request.user
        
        # Get instructor's courses
        courses = Course.objects.filter(instructor=user.username)
        total_courses = courses.count()
        
        # Get total students across all courses
        total_students = Enrollment.objects.filter(
            course__instructor=user.username,
            is_active=True
        ).values('user').distinct().count()
        
        # Get total course content
        total_content = CourseContent.objects.filter(
            course__instructor=user.username
        ).count()
        
        # Get average rating across all courses
        avg_rating = Review.objects.filter(
            course__instructor=user.username
        ).aggregate(avg_rating=Avg('rating'))['avg_rating'] or 0
        
        # Get recent enrollments (last 30 days)
        thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
        recent_enrollments = Enrollment.objects.filter(
            course__instructor=user.username,
            enrolled_at__gte=thirty_days_ago
        ).count()
        
        # Get completion rate
        completed_enrollments = Enrollment.objects.filter(
            course__instructor=user.username,
            completed_at__isnull=False
        ).count()
        total_enrollments = Enrollment.objects.filter(
            course__instructor=user.username
        ).count()
        
        completion_rate = 0
        if total_enrollments > 0:
            completion_rate = (completed_enrollments / total_enrollments) * 100
        
        # Get recent activity
        recent_activity = []
        
        # Recent enrollments
        recent_enrolls = Enrollment.objects.filter(
            course__instructor=user.username
        ).select_related('user', 'course').order_by('-enrolled_at')[:5]
        
        for enrollment in recent_enrolls:
            recent_activity.append({
                'type': 'enrollment',
                'title': 'New Enrollment',
                'description': f'{enrollment.user.username} enrolled in {enrollment.course.title}',
                'time': enrollment.enrolled_at.isoformat() if enrollment.enrolled_at else None,
                'user': enrollment.user.username,
                'course': enrollment.course.title
            })
        
        # Recent content uploads
        recent_content = CourseContent.objects.filter(
            course__instructor=user.username
        ).select_related('course').order_by('-created_at')[:5]
        
        for content in recent_content:
            recent_activity.append({
                'type': 'content',
                'title': 'Content Uploaded',
                'description': f'New {content.content_type} uploaded to {content.course.title}',
                'time': content.created_at.isoformat() if content.created_at else None,
                'content_type': content.content_type,
                'course': content.course.title
            })
        
        # Get student progress distribution
        enrollments = Enrollment.objects.filter(
            course__instructor=user.username,
            is_active=True
        )
        
        progress_distribution = {
            'completed': enrollments.filter(completed_at__isnull=False).count(),
            'in_progress': enrollments.filter(
                completed_at__isnull=True,
                content_progress__is_completed=True
            ).distinct().count(),
            'not_started': enrollments.filter(
                completed_at__isnull=True,
                content_progress__is_completed=False
            ).distinct().count()
        }
        
        # Get enrollment trend (last 30 days)
        daily_enrollments = []
        for i in range(30):
            date = thirty_days_ago + timezone.timedelta(days=i)
            count = Enrollment.objects.filter(
                course__instructor=user.username,
                enrolled_at__date=date
            ).count()
            daily_enrollments.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': count
            })
        
        # Get course-wise statistics
        course_stats = []
        for course in courses:
            course_enrollments = Enrollment.objects.filter(course=course, is_active=True).count()
            course_completions = Enrollment.objects.filter(course=course, completed_at__isnull=False).count()
            course_rating = Review.objects.filter(course=course).aggregate(avg=Avg('rating'))['avg'] or 0
            
            course_stats.append({
                'course_id': course.id,
                'course_title': course.title,
                'enrollment_count': course_enrollments,
                'completion_count': course_completions,
                'average_rating': round(course_rating, 1),
                'content_count': course.contents.count()
            })
        
        return Response({
            'total_courses': total_courses,
            'total_students': total_students,
            'total_content': total_content,
            'average_rating': round(avg_rating, 1),
            'recent_enrollments': recent_enrollments,
            'completion_rate': round(completion_rate, 1),
            'progress_distribution': progress_distribution,
            'enrollment_trend': daily_enrollments,
            'recent_activity': recent_activity,
            'course_statistics': course_stats
        })
        
    except Exception as e:
        print(f"Error in instructor_statistics: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([IsInstructor])
def allocate_students(request):
    """Allocate students to a course"""
    try:
        course_id = request.data.get('course_id')
        student_ids = request.data.get('student_ids', [])
        
        if not course_id or not student_ids:
            return Response({'error': 'Course ID and student IDs are required'}, status=400)
        
        course = get_object_or_404(Course, id=course_id, instructor=request.user.username)
        
        allocated = []
        errors = []
        
        for student_id in student_ids:
            try:
                student = get_object_or_404(User, id=student_id)
                
                # Check if already enrolled
                enrollment, created = Enrollment.objects.get_or_create(
                    user=student,
                    course=course,
                    defaults={'is_active': True}
                )
                
                if created:
                    # Create initial progress records
                    contents = course.contents.all()
                    for content in contents:
                        ContentProgress.objects.get_or_create(
                            enrollment=enrollment,
                            content=content,
                            defaults={'started_at': timezone.now()}
                        )
                    
                    # Create notification for student
                    Notification.objects.create(
                        user=student,
                        notification_type='course_update',
                        title=f'Enrolled in {course.title}',
                        message=f'You have been enrolled in {course.title} by your instructor.',
                        related_course=course
                    )
                    
                    allocated.append({
                        'id': student.id,
                        'username': student.username,
                        'email': student.email
                    })
                else:
                    # Reactivate if previously enrolled but inactive
                    if not enrollment.is_active:
                        enrollment.is_active = True
                        enrollment.save()
                        
                        Notification.objects.create(
                            user=student,
                            notification_type='course_update',
                            title=f'Re-enrolled in {course.title}',
                            message=f'You have been re-enrolled in {course.title} by your instructor.',
                            related_course=course
                        )
                        
                        allocated.append({
                            'id': student.id,
                            'username': student.username,
                            'email': student.email,
                            'status': 're_enrolled'
                        })
                    else:
                        errors.append(f"Student {student.username} is already enrolled in this course")
                    
            except Exception as e:
                errors.append(f"Failed to allocate student {student_id}: {str(e)}")
        
        return Response({
            'success': True,
            'allocated': allocated,
            'errors': errors,
            'message': f'Successfully allocated {len(allocated)} students to {course.title}'
        })
        
    except Exception as e:
        print(f"Error in allocate_students: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([IsInstructor])
def unenroll_student(request, enrollment_id):
    """Unenroll a student from a course"""
    try:
        enrollment = get_object_or_404(
            Enrollment, 
            id=enrollment_id,
            course__instructor=request.user.username
        )
        
        enrollment.is_active = False
        enrollment.save()
        
        # Create notification
        Notification.objects.create(
            user=enrollment.user,
            notification_type='course_update',
            title=f'Unenrolled from {enrollment.course.title}',
            message=f'You have been unenrolled from {enrollment.course.title} by your instructor.',
            related_course=enrollment.course
        )
        
        return Response({
            'success': True,
            'message': f'Successfully unenrolled {enrollment.user.username}'
        })
        
    except Exception as e:
        print(f"Error in unenroll_student: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([IsInstructor])
def student_progress_detail(request, user_id, course_id):
    """Get detailed progress for a student in a course"""
    try:
        enrollment = get_object_or_404(
            Enrollment,
            user_id=user_id,
            course_id=course_id,
            course__instructor=request.user.username,
            is_active=True
        )
        
        progress_records = ContentProgress.objects.filter(
            enrollment=enrollment
        ).select_related('content').order_by('content__order')
        
        progress_data = []
        total_time_spent = 0
        
        for record in progress_records:
            total_time_spent += record.time_spent
            progress_data.append({
                'content_id': record.content.id,
                'content_title': record.content.title,
                'content_type': record.content.content_type,
                'order': record.content.order,
                'is_required': record.content.is_required,
                'is_completed': record.is_completed,
                'started_at': record.started_at.isoformat() if record.started_at else None,
                'completed_at': record.completed_at.isoformat() if record.completed_at else None,
                'time_spent': record.time_spent,
                'last_accessed': record.last_accessed.isoformat() if record.last_accessed else None
            })
        
        total_content = len(progress_data)
        completed_content = len([p for p in progress_data if p['is_completed']])
        required_content = len([p for p in progress_data if p['is_required']])
        completed_required = len([p for p in progress_data if p['is_required'] and p['is_completed']])
        
        progress_percentage = 0
        if total_content > 0:
            progress_percentage = (completed_content / total_content) * 100
        
        required_progress = 0
        if required_content > 0:
            required_progress = (completed_required / required_content) * 100
        
        return Response({
            'student_id': enrollment.user.id,
            'student_name': enrollment.user.get_full_name() or enrollment.user.username,
            'student_email': enrollment.user.email,
            'course_id': enrollment.course.id,
            'course_title': enrollment.course.title,
            'enrolled_at': enrollment.enrolled_at.isoformat() if enrollment.enrolled_at else None,
            'completed_at': enrollment.completed_at.isoformat() if enrollment.completed_at else None,
            'overall_progress': round(progress_percentage, 1),
            'required_progress': round(required_progress, 1),
            'total_content': total_content,
            'completed_content': completed_content,
            'required_content': required_content,
            'completed_required': completed_required,
            'total_time_spent': total_time_spent,
            'progress_data': progress_data
        })
        
    except Exception as e:
        print(f"Error in student_progress_detail: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([IsInstructor])
def send_bulk_message(request):
    """Send message to multiple students"""
    try:
        student_ids = request.data.get('student_ids', [])
        message = request.data.get('message')
        subject = request.data.get('subject', 'Message from Instructor')
        
        if not student_ids or not message:
            return Response({'error': 'Student IDs and message are required'}, status=400)
        
        sent_count = 0
        errors = []
        
        for student_id in student_ids:
            try:
                student = get_object_or_404(User, id=student_id)
                
                Message.objects.create(
                    sender=request.user,
                    receiver=student,
                    subject=subject,
                    content=message
                )
                
                # Create notification
                Notification.objects.create(
                    user=student,
                    notification_type='message',
                    title='New Message from Instructor',
                    message=f'You have a new message from {request.user.username}',
                    link=f'/messages/'
                )
                
                sent_count += 1
                
            except Exception as e:
                errors.append(f"Failed to send to student {student_id}: {str(e)}")
        
        return Response({
            'success': True,
            'sent_count': sent_count,
            'errors': errors,
            'message': f'Message sent to {sent_count} students'
        })
        
    except Exception as e:
        print(f"Error in send_bulk_message: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([IsInstructor])
def course_analytics(request, course_id):
    """Get detailed analytics for a course"""
    try:
        course = get_object_or_404(
            Course, 
            id=course_id,
            instructor=request.user.username
        )
        
        # Enrollment statistics
        total_enrollments = Enrollment.objects.filter(course=course, is_active=True).count()
        completed_enrollments = Enrollment.objects.filter(course=course, completed_at__isnull=False).count()
        
        # Progress statistics
        enrollments = Enrollment.objects.filter(course=course, is_active=True)
        progress_data = []
        student_progress = []
        
        for enrollment in enrollments:
            completed_content = enrollment.content_progress.filter(is_completed=True).count()
            total_content = course.contents.count()
            progress = 0
            if total_content > 0:
                progress = (completed_content / total_content) * 100
            
            progress_data.append(progress)
            student_progress.append({
                'student_id': enrollment.user.id,
                'student_name': enrollment.user.get_full_name() or enrollment.user.username,
                'progress': progress,
                'completed_at': enrollment.completed_at.isoformat() if enrollment.completed_at else None,
                'enrolled_at': enrollment.enrolled_at.isoformat() if enrollment.enrolled_at else None
            })
        
        avg_progress = 0
        if progress_data:
            avg_progress = sum(progress_data) / len(progress_data)
        
        # Review statistics
        reviews = Review.objects.filter(course=course)
        avg_rating = reviews.aggregate(avg=Avg('rating'))['avg'] or 0
        total_reviews = reviews.count()
        
        # Rating distribution
        rating_distribution = {
            '5': reviews.filter(rating=5).count(),
            '4': reviews.filter(rating=4).count(),
            '3': reviews.filter(rating=3).count(),
            '2': reviews.filter(rating=2).count(),
            '1': reviews.filter(rating=1).count()
        }
        
        # Content engagement
        content_engagement = []
        for content in course.contents.all().order_by('order'):
            completed_count = ContentProgress.objects.filter(
                content=content,
                is_completed=True
            ).count()
            
            started_count = ContentProgress.objects.filter(
                content=content
            ).count()
            
            avg_time_spent = ContentProgress.objects.filter(
                content=content,
                is_completed=True
            ).aggregate(avg=Avg('time_spent'))['avg'] or 0
            
            content_engagement.append({
                'content_id': content.id,
                'content_title': content.title,
                'content_type': content.content_type,
                'order': content.order,
                'is_required': content.is_required,
                'completed_count': completed_count,
                'started_count': started_count,
                'completion_rate': (completed_count / started_count * 100) if started_count > 0 else 0,
                'average_time_spent': round(avg_time_spent, 0)
            })
        
        # Time-based analytics (last 30 days)
        thirty_days_ago = timezone.now() - timezone.timedelta(days=30)
        daily_completions = []
        daily_enrollments = []
        
        for i in range(30):
            date = thirty_days_ago + timezone.timedelta(days=i)
            
            # Daily completions
            completions_count = ContentProgress.objects.filter(
                content__course=course,
                is_completed=True,
                completed_at__date=date
            ).count()
            
            # Daily enrollments
            enrollments_count = Enrollment.objects.filter(
                course=course,
                enrolled_at__date=date
            ).count()
            
            daily_completions.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': completions_count
            })
            
            daily_enrollments.append({
                'date': date.strftime('%Y-%m-%d'),
                'count': enrollments_count
            })
        
        # Average time to completion
        completed_enrollments_list = Enrollment.objects.filter(
            course=course,
            completed_at__isnull=False
        )
        
        avg_time_to_completion = 0
        if completed_enrollments_list.exists():
            total_seconds = 0
            for enrollment in completed_enrollments_list:
                if enrollment.enrolled_at and enrollment.completed_at:
                    time_diff = (enrollment.completed_at - enrollment.enrolled_at).total_seconds()
                    total_seconds += time_diff
            
            avg_time_to_completion = total_seconds / completed_enrollments_list.count()
        
        return Response({
            'course_id': course.id,
            'course_title': course.title,
            'total_enrollments': total_enrollments,
            'active_enrollments': total_enrollments,
            'completed_enrollments': completed_enrollments,
            'completion_rate': (completed_enrollments / total_enrollments * 100) if total_enrollments > 0 else 0,
            'average_progress': round(avg_progress, 1),
            'average_rating': round(avg_rating, 1),
            'total_reviews': total_reviews,
            'rating_distribution': rating_distribution,
            'content_count': course.contents.count(),
            'content_engagement': content_engagement,
            'student_progress': student_progress,
            'progress_distribution': {
                '0-25': len([p for p in progress_data if p <= 25]),
                '25-50': len([p for p in progress_data if 25 < p <= 50]),
                '50-75': len([p for p in progress_data if 50 < p <= 75]),
                '75-100': len([p for p in progress_data if p > 75]),
                'completed': len([p for p in progress_data if p == 100])
            },
            'daily_completions': daily_completions,
            'daily_enrollments': daily_enrollments,
            'average_time_to_completion': round(avg_time_to_completion, 0)
        })
        
    except Exception as e:
        print(f"Error in course_analytics: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

# ============== COURSE CONTENT VIEWSET (Updated for Instructor) ==============

class CourseContentViewSet(viewsets.ModelViewSet):
    queryset = CourseContent.objects.all()
    serializer_class = CourseContentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        # Instructor can see content from their courses
        if hasattr(self.request.user, 'profile') and self.request.user.profile.role == 'instructor':
            return CourseContent.objects.filter(
                course__instructor=self.request.user.username
            ).order_by('-created_at')
        
        # Students can see content from courses they're enrolled in
        enrolled_courses = Enrollment.objects.filter(
            user=self.request.user,
            is_active=True
        ).values_list('course_id', flat=True)
        
        return CourseContent.objects.filter(
            course_id__in=enrolled_courses
        ).order_by('course', 'order')
    
    def create(self, request, course_pk=None):
        """Create content for a course - UPDATED for instructor"""
        print("=== CREATE COURSE CONTENT REQUEST ===")
        print("Request method:", request.method)
        print("Request content type:", request.content_type)
        print("Request data:", dict(request.data))
        print("Request FILES:", dict(request.FILES))
        print("Course PK:", course_pk)
        
        try:
            # Get the course
            course = get_object_or_404(Course, pk=course_pk)
            
            # Check permissions
            if request.user.profile.role == 'instructor':
                # Instructor must own the course
                if course.instructor != request.user.username:
                    return Response(
                        {'error': 'You do not have permission to add content to this course'},
                        status=403
                    )
            else:
                # Student must be enrolled in the course
                enrollment = Enrollment.objects.filter(
                    user=request.user,
                    course=course,
                    is_active=True
                ).first()
                if not enrollment:
                    return Response(
                        {'error': 'You must be enrolled in this course to add content'},
                        status=403
                    )
            
            # Create FormData from request
            data = request.data.copy()
            
            # Extract fields from FormData
            title = data.get('title')
            content_type = data.get('content_type')
            description = data.get('description', '')
            order = data.get('order', 0)
            duration = data.get('duration', '')
            is_required = data.get('is_required', 'true').lower() == 'true'
            url = data.get('url', '')
            
            print("\nExtracted content values:")
            print(f"  Title: {title}")
            print(f"  Content Type: {content_type}")
            print(f"  Description: {description}")
            print(f"  Order: {order}")
            print(f"  Duration: {duration}")
            print(f"  Is Required: {is_required}")
            print(f"  URL: {url}")
            print(f"  Has file: 'file' in request.FILES = {'file' in request.FILES}")
            
            # Validate required fields
            validation_errors = []
            if not title:
                validation_errors.append('Title is required')
            if not content_type:
                validation_errors.append('Content type is required')
            
            if validation_errors:
                print(f"Validation errors: {validation_errors}")
                return Response({
                    'error': 'Validation failed',
                    'details': validation_errors
                }, status=400)
            
            # Handle file or URL based on content type
            file = None
            if 'file' in request.FILES:
                file = request.FILES['file']
                print(f"File details: name={file.name}, size={file.size}, type={file.content_type}")
            
            # For link content, URL is required
            if content_type == 'link' and not url:
                return Response({
                    'error': 'URL is required for link content'
                }, status=400)
            
            # For non-link content, file is required unless it's an article
            if content_type != 'link' and content_type != 'article' and not file:
                return Response({
                    'error': 'File is required for this content type'
                }, status=400)
            
            # Create the content
            content = CourseContent.objects.create(
                course=course,
                title=title.strip(),
                content_type=content_type,
                description=description.strip(),
                order=int(order) if order else 0,
                duration=duration.strip(),
                is_required=is_required,
                url=url.strip() if url else '',
                file=file if file else None,
                created_by=request.user
            )
            
            # Create progress records for all enrolled students
            if content_type != 'link':
                enrollments = Enrollment.objects.filter(course=course, is_active=True)
                for enrollment in enrollments:
                    ContentProgress.objects.get_or_create(
                        enrollment=enrollment,
                        content=content,
                        defaults={'started_at': timezone.now()}
                    )
            
            print(f"Content created successfully with ID: {content.id}")
            
            # Serialize response
            content_data = {
                'id': content.id,
                'title': content.title,
                'content_type': content.content_type,
                'description': content.description,
                'order': content.order,
                'duration': content.duration,
                'is_required': content.is_required,
                'url': content.url,
                'file': content.file.url if content.file else None,
                'file_name': content.file.name.split('/')[-1] if content.file else None,
                'file_size': content.file.size if content.file else 0,
                'created_at': content.created_at.isoformat() if content.created_at else None,
                'created_by': content.created_by.username if content.created_by else None,
                'course_id': course.id,
                'course_title': course.title
            }
            
            print("Returning response:", content_data)
            return Response(content_data, status=201)
            
        except Exception as e:
            print(f"Error creating content: {str(e)}")
            traceback.print_exc()
            return Response({'error': str(e)}, status=500)
    
    def perform_create(self, serializer):
        """Override to set created_by"""
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def mark_complete(self, request, pk=None):
        """Mark content as complete for the current user"""
        content = self.get_object()
        
        # Check if user is enrolled in the course
        enrollment = Enrollment.objects.filter(
            user=request.user,
            course=content.course,
            is_active=True
        ).first()
        
        if not enrollment:
            return Response(
                {'error': 'You must be enrolled in this course to complete content'},
                status=403
            )
        
        # Get or create progress record
        progress, created = ContentProgress.objects.get_or_create(
            enrollment=enrollment,
            content=content,
            defaults={'started_at': timezone.now()}
        )
        
        # Mark as complete
        if not progress.is_completed:
            progress.is_completed = True
            progress.completed_at = timezone.now()
            progress.save()
        
        # Check if all required content is completed
        all_required_content = CourseContent.objects.filter(
            course=content.course,
            is_required=True
        )
        
        completed_required = ContentProgress.objects.filter(
            enrollment=enrollment,
            content__in=all_required_content,
            is_completed=True
        ).count()
        
        # If all required content is completed, mark enrollment as complete
        if completed_required == all_required_content.count():
            enrollment.completed_at = timezone.now()
            enrollment.save()
        
        return Response({'success': True, 'message': 'Content marked as complete'})
    
    def list(self, request, course_pk=None):
        """List content for a course"""
        queryset = self.get_queryset().filter(course_id=course_pk)
        
        # Get progress for current user if they're a student
        if request.user.is_authenticated:
            enrollment = Enrollment.objects.filter(
                user=request.user,
                course_id=course_pk,
                is_active=True
            ).first()
            
            if enrollment:
                progress_records = ContentProgress.objects.filter(
                    enrollment=enrollment
                ).values('content_id', 'is_completed', 'time_spent')
                
                progress_map = {p['content_id']: p for p in progress_records}
                
                serializer = self.get_serializer(queryset, many=True)
                data = serializer.data
                
                for item in data:
                    progress = progress_map.get(item['id'])
                    if progress:
                        item['is_completed'] = progress['is_completed']
                        item['time_spent'] = progress['time_spent']
                    else:
                        item['is_completed'] = False
                        item['time_spent'] = 0
                
                return Response(data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

# ============== ADDITIONAL INSTRUCTOR CONTENT ENDPOINTS ==============

@api_view(['POST'])
@permission_classes([IsInstructor])
def instructor_upload_content(request, course_id):
    """Special endpoint for instructor content upload"""
    try:
        print("=== INSTRUCTOR UPLOAD CONTENT REQUEST ===")
        print("Course ID:", course_id)
        print("Request method:", request.method)
        print("Request content type:", request.content_type)
        print("Request POST data:", dict(request.POST))
        print("Request FILES:", dict(request.FILES))
        
        # Get the course
        course = get_object_or_404(
            Course, 
            id=course_id,
            instructor=request.user.username
        )
        
        # Extract form data
        title = request.POST.get('title')
        content_type = request.POST.get('content_type')
        description = request.POST.get('description', '')
        order = request.POST.get('order', 0)
        duration = request.POST.get('duration', '')
        is_required = request.POST.get('is_required', 'true').lower() == 'true'
        url = request.POST.get('url', '')
        
        print("\nExtracted values:")
        print(f"  Title: {title}")
        print(f"  Content Type: {content_type}")
        print(f"  Description: {description}")
        print(f"  Order: {order}")
        print(f"  Duration: {duration}")
        print(f"  Is Required: {is_required}")
        print(f"  URL: {url}")
        
        # Validate required fields
        validation_errors = []
        if not title:
            validation_errors.append('Title is required')
        if not content_type:
            validation_errors.append('Content type is required')
        
        if validation_errors:
            print(f"Validation errors: {validation_errors}")
            return Response({
                'error': 'Validation failed',
                'details': validation_errors
            }, status=400)
        
        # Handle file upload
        file = None
        if 'file' in request.FILES:
            file = request.FILES['file']
            print(f"File details: name={file.name}, size={file.size}, type={file.content_type}")
        
        # Validate based on content type
        if content_type == 'link':
            if not url:
                return Response({
                    'error': 'URL is required for link content'
                }, status=400)
        elif content_type != 'article' and not file:
            return Response({
                'error': 'File is required for this content type'
            }, status=400)
        
        # Create content
        content = CourseContent.objects.create(
            course=course,
            title=title.strip(),
            content_type=content_type,
            description=description.strip(),
            order=int(order) if order else 0,
            duration=duration.strip(),
            is_required=is_required,
            url=url.strip() if url else '',
            file=file if file else None,
            created_by=request.user
        )
        
        # Create progress records for all enrolled students
        if content_type != 'link':
            enrollments = Enrollment.objects.filter(course=course, is_active=True)
            for enrollment in enrollments:
                ContentProgress.objects.get_or_create(
                    enrollment=enrollment,
                    content=content,
                    defaults={'started_at': timezone.now()}
                )
        
        print(f"Content created successfully with ID: {content.id}")
        
        # Serialize response
        content_data = {
            'id': content.id,
            'title': content.title,
            'content_type': content.content_type,
            'description': content.description,
            'order': content.order,
            'duration': content.duration,
            'is_required': content.is_required,
            'url': content.url,
            'file': content.file.url if content.file else None,
            'file_name': content.file.name.split('/')[-1] if content.file else None,
            'file_size': content.file.size if content.file else 0,
            'created_at': content.created_at.isoformat() if content.created_at else None,
            'course_id': course.id,
            'course_title': course.title
        }
        
        print("Returning response:", content_data)
        return Response(content_data, status=201)
        
    except Exception as e:
        print(f"Error uploading content: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([IsInstructor])
def instructor_recent_uploads(request):
    """Get recent content uploads by instructor"""
    try:
        limit = request.GET.get('limit', 10)
        
        recent_content = CourseContent.objects.filter(
            course__instructor=request.user.username
        ).select_related('course').order_by('-created_at')[:int(limit)]
        
        data = []
        for content in recent_content:
            content_data = {
                'id': content.id,
                'title': content.title,
                'content_type': content.content_type,
                'description': content.description,
                'order': content.order,
                'duration': content.duration,
                'is_required': content.is_required,
                'url': content.url,
                'file': content.file.url if content.file else None,
                'file_name': content.file.name.split('/')[-1] if content.file else None,
                'file_size': content.file.size if content.file else 0,
                'created_at': content.created_at.isoformat() if content.created_at else None,
                'course_id': content.course.id,
                'course_title': content.course.title
            }
            data.append(content_data)
        
        return Response({
            'count': len(data),
            'results': data
        })
        
    except Exception as e:
        print(f"Error getting recent uploads: {str(e)}")
        traceback.print_exc()
        return Response({'error': str(e)}, status=500)