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

# ============== Template Views ==============

def home(request):
    """Home page with CDAM promotion - handles both authenticated and non-authenticated users"""
    context = {
        'user': request.user,
        'is_authenticated': request.user.is_authenticated,
    }
    
    if request.user.is_authenticated:
        try:
            # Get user profile
            profile = request.user.profile
            context.update({
                'user_profile': profile,
                'user_role': profile.role,
                'profile_picture': profile.profile_picture.url if profile.profile_picture else None,
            })
            
            # Get categories for the sidebar
            categories = Category.objects.all()
            context['categories'] = categories
            
            # Get recent content
            recent_content = Content.objects.filter(is_active=True).order_by('-created_at')[:10]
            context['recent_content'] = recent_content
            
            # Get user's enrolled courses
            enrolled_courses = Enrollment.objects.filter(
                user=request.user,
                is_active=True
            ).select_related('course')[:5]
            context['enrolled_courses'] = enrolled_courses
            
            # Get user's progress summary
            enrollments = Enrollment.objects.filter(user=request.user, is_active=True)
            total_courses = enrollments.count()
            completed_courses = enrollments.filter(completed_at__isnull=False).count()
            
            overall_progress = 0
            if total_courses > 0:
                total_progress = sum(enrollment.progress for enrollment in enrollments)
                overall_progress = total_progress / total_courses
            
            context.update({
                'total_courses': total_courses,
                'completed_courses': completed_courses,
                'in_progress_courses': total_courses - completed_courses,
                'overall_progress': overall_progress,
            })
            
            # Get notifications count
            unread_notifications = Notification.objects.filter(
                user=request.user,
                is_read=False
            ).count()
            context['unread_notifications'] = unread_notifications
            
            # Get unread messages count
            unread_messages = Message.objects.filter(
                receiver=request.user,
                is_read=False
            ).count()
            context['unread_messages'] = unread_messages
            
            # Get available courses (not enrolled)
            enrolled_course_ids = enrollments.values_list('course_id', flat=True)
            available_courses = Course.objects.filter(
                is_active=True
            ).exclude(id__in=enrolled_course_ids)[:6]
            context['available_courses'] = available_courses
            
        except Exception as e:
            print(f"Error loading user data: {e}")
    
    return render(request, 'home.html', context)

# ============== Authentication Views ==============

@csrf_exempt
@require_http_methods(["POST"])
def custom_login(request):
    """Handle login requests"""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid JSON data'
        }, status=400)
        
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return JsonResponse({
            'success': False,
            'error': 'Username and password are required'
        }, status=400)
    
    user = authenticate(request, username=username, password=password)
    if user is not None:
        login(request, user)
        
        # Ensure user has a profile
        try:
            profile = user.profile
        except UserProfile.DoesNotExist:
            profile = UserProfile.objects.create(user=user, role='student')
        
        # Create or get token for API authentication
        token, created = Token.objects.get_or_create(user=user)
        return JsonResponse({
            'success': True,
            'token': token.key,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
            },
            'profile': {
                'role': profile.role,
                'profile_picture': profile.profile_picture.url if profile.profile_picture else None,
            }
        })
    else:
        return JsonResponse({
            'success': False,
            'error': 'Invalid credentials'
        }, status=401)

@csrf_exempt
@require_http_methods(["POST"])
def custom_register(request):
    """Handle registration requests"""
    try:
        # Try to parse as JSON first
        try:
            data = json.loads(request.body)
        except:
            # If not JSON, try form data
            data = request.POST.dict()
        
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        password2 = data.get('password2', data.get('regConfirmPassword', ''))
        role = data.get('role', 'student')
        
        print(f"Registration attempt: username={username}, email={email}, role={role}")
        
        # Validation
        errors = []
        if not username:
            errors.append('Username is required')
        if not email:
            errors.append('Email is required')
        if not password:
            errors.append('Password is required')
        if not password2:
            errors.append('Confirm password is required')
        
        if errors:
            return JsonResponse({
                'success': False,
                'error': '; '.join(errors)
            }, status=400)
        
        if password != password2:
            return JsonResponse({
                'success': False,
                'error': 'Passwords do not match'
            }, status=400)
        
        # Check if user exists
        if User.objects.filter(username=username).exists():
            return JsonResponse({
                'success': False,
                'error': 'Username already exists'
            }, status=400)
        
        if User.objects.filter(email=email).exists():
            return JsonResponse({
                'success': False,
                'error': 'Email already exists'
            }, status=400)
        
        # Create user
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=data.get('first_name', data.get('regFirstName', '')),
                last_name=data.get('last_name', data.get('regLastName', ''))
            )
            
            print(f"User created: {user.username}, checking for existing profile...")
            
            # Check if profile was already created by signal
            try:
                profile = user.profile
                print(f"Profile already exists, updating role to: {role}")
                profile.role = role
                if 'bio' in data:
                    profile.bio = data.get('bio', '')
                profile.save()
            except UserProfile.DoesNotExist:
                print(f"Creating new profile with role: {role}")
                # Create user profile
                profile = UserProfile.objects.create(
                    user=user,
                    role=role,
                    bio=data.get('bio', '')
                )
            
            # Create auth token
            token, created = Token.objects.get_or_create(user=user)
            
            # Auto login
            login(request, user)
            
            print(f"Registration successful: {username}")
            
            return JsonResponse({
                'success': True,
                'token': token.key,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                },
                'profile': {
                    'role': profile.role,
                    'profile_picture': profile.profile_picture.url if profile.profile_picture else None,
                }
            })
            
        except Exception as e:
            print(f"Error creating user: {str(e)}")
            # If user was created but profile creation failed, delete the user
            if 'user' in locals():
                user.delete()
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=400)
            
    except Exception as e:
        print(f"Registration error: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'Server error: ' + str(e)
        }, status=500)

@login_required
def custom_logout(request):
    """Handle logout"""
    # Delete the user's token
    try:
        Token.objects.filter(user=request.user).delete()
    except:
        pass
    
    logout(request)
    return JsonResponse({'success': True})

# ============== Dashboard API Views ==============

@api_view(['GET'])
@permission_classes([AllowAny])
def get_categories(request):
    """Get all categories"""
    categories = Category.objects.all()
    serializer = CategorySerializer(categories, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_content_by_category(request, category_id):
    """Get content by category"""
    content = Content.objects.filter(category_id=category_id, is_active=True)
    serializer = ContentSerializer(content, many=True)
    return Response(serializer.data)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_recent_content(request):
    """Get recent content"""
    content = Content.objects.filter(is_active=True).order_by('-created_at')[:20]
    serializer = ContentSerializer(content, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upload_content(request):
    """Upload content"""
    try:
        title = request.data.get('title')
        description = request.data.get('description')
        content_type = request.data.get('content_type')
        category_id = request.data.get('category')
        file_obj = request.FILES.get('file')
        
        if not all([title, content_type, category_id, file_obj]):
            return Response({'error': 'Missing required fields'}, status=400)
        
        category = get_object_or_404(Category, id=category_id)
        
        content = Content.objects.create(
            title=title,
            description=description,
            content_type=content_type,
            category=category,
            uploaded_by=request.user,
            file=file_obj
        )
        
        serializer = ContentSerializer(content)
        return Response(serializer.data)
        
    except Exception as e:
        return Response({'error': str(e)}, status=400)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def increment_view(request, content_id):
    """Increment view count"""
    try:
        content = get_object_or_404(Content, id=content_id)
        content.view_count += 1
        content.save()
        return Response({'success': True})
    except:
        return Response({'error': 'Content not found'}, status=404)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def download_content(request, content_id):
    """Handle content download"""
    try:
        content = get_object_or_404(Content, id=content_id)
        content.download_count += 1
        content.save()
        
        # Create download record
        DownloadRecord.objects.create(
            user=request.user,
            content=content
        )
        
        return Response({'file_url': content.file.url})
    except:
        return Response({'error': 'Content not found'}, status=404)

# ============== Message Views ==============

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_messages(request):
    """Get messages for the current user"""
    messages = Message.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user)
    ).order_by('-timestamp')
    serializer = DashboardMessageSerializer(messages, many=True)
    return Response(serializer.data)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_message(request):
    """Send a message"""
    try:
        # Get data from request
        content = request.data.get('content')
        receiver_id = request.data.get('recipient') or request.data.get('receiver')
        subject = request.data.get('subject', '')
        
        print(f"Sending message - Content: {content}, Receiver ID: {receiver_id}, Subject: {subject}")
        
        if not content or not receiver_id:
            return Response({'error': 'Content and recipient are required'}, status=400)
        
        try:
            receiver = User.objects.get(id=receiver_id)
        except User.DoesNotExist:
            return Response({'error': 'Recipient not found'}, status=404)
        
        message = Message.objects.create(
            sender=request.user,
            receiver=receiver,
            subject=subject,
            content=content
        )
        
        serializer = DashboardMessageSerializer(message)
        return Response(serializer.data)
        
    except Exception as e:
        print(f"Error sending message: {str(e)}")
        return Response({'error': str(e)}, status=400)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_unread_count(request):
    """Get unread message count"""
    count = Message.objects.filter(receiver=request.user, is_read=False).count()
    return Response({'unread_count': count})

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_message_read(request, message_id):
    """Mark message as read"""
    try:
        message = get_object_or_404(Message, id=message_id, receiver=request.user)
        message.is_read = True
        message.save()
        return Response({'success': True})
    except:
        return Response({'error': 'Message not found'}, status=404)

# ============== Custom Permissions ==============

class IsInstructorOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.user.profile.role in ['instructor', 'admin'] or 
            request.user.is_staff
        )

class IsStudent(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.profile.role == 'student'

# ============== API ViewSets ==============

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    pagination_class = StandardResultsSetPagination
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        queryset = Course.objects.filter(is_active=True)
        
        # Filter by category
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category__icontains=category)
        
        # Filter by level
        level = self.request.query_params.get('level')
        if level:
            queryset = queryset.filter(level=level)
        
        # Search
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(instructor__icontains=search)
            )
        
        # Filter by enrollment status for authenticated users
        if self.request.user.is_authenticated:
            enrolled_only = self.request.query_params.get('enrolled_only')
            if enrolled_only == 'true':
                enrolled_course_ids = Enrollment.objects.filter(
                    user=self.request.user,
                    is_active=True
                ).values_list('course_id', flat=True)
                queryset = queryset.filter(id__in=enrolled_course_ids)
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def enroll(self, request, pk=None):
        """Enroll user in a course"""
        course = self.get_object()
        user = request.user
        
        # Check if already enrolled
        enrollment, created = Enrollment.objects.get_or_create(
            user=user,
            course=course,
            defaults={'is_active': True}
        )
        
        if not created and enrollment.is_active:
            return Response({'error': 'Already enrolled in this course'}, status=status.HTTP_400_BAD_REQUEST)
        
        enrollment.is_active = True
        enrollment.save()
        
        # Create initial progress records for all course contents
        contents = course.contents.all()
        for content in contents:
            ContentProgress.objects.get_or_create(
                enrollment=enrollment,
                content=content,
                defaults={'started_at': timezone.now()}
            )
        
        # Create notification
        Notification.objects.create(
            user=user,
            notification_type='course_update',
            title=f'Enrolled in {course.title}',
            message=f'You have successfully enrolled in {course.title}.',
            related_course=course
        )
        
        return Response({'detail': 'Successfully enrolled'})
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def unenroll(self, request, pk=None):
        """Unenroll from a course"""
        course = self.get_object()
        user = request.user
        
        try:
            enrollment = Enrollment.objects.get(user=user, course=course, is_active=True)
            enrollment.is_active = False
            enrollment.save()
            
            # Create notification
            Notification.objects.create(
                user=user,
                notification_type='course_update',
                title=f'Unenrolled from {course.title}',
                message=f'You have unenrolled from {course.title}.',
                related_course=course
            )
            
            return Response({'detail': 'Successfully unenrolled'})
        except Enrollment.DoesNotExist:
            return Response({'error': 'Not enrolled in this course'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def progress(self, request, pk=None):
        """Get user's progress in a course"""
        course = self.get_object()
        user = request.user
        
        try:
            enrollment = Enrollment.objects.get(user=user, course=course, is_active=True)
            completed_contents = enrollment.content_progress.filter(is_completed=True).count()
            total_contents = course.contents.count()
            
            progress_percentage = 0
            if total_contents > 0:
                progress_percentage = (completed_contents / total_contents) * 100
            
            return Response({
                'course_id': course.id,
                'course_title': course.title,
                'progress_percentage': progress_percentage,
                'completed_contents': completed_contents,
                'total_contents': total_contents,
                'enrolled_at': enrollment.enrolled_at,
                'last_accessed': enrollment.content_progress.order_by('-last_accessed').first().last_accessed if enrollment.content_progress.exists() else None
            })
        except Enrollment.DoesNotExist:
            return Response({'error': 'Not enrolled in this course'}, status=status.HTTP_404_NOT_FOUND)

class CourseContentViewSet(viewsets.ModelViewSet):
    serializer_class = CourseContentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        course_id = self.kwargs.get('course_pk')
        
        try:
            enrollment = Enrollment.objects.get(
                user=user,
                course_id=course_id,
                is_active=True
            )
            
            queryset = CourseContent.objects.filter(course_id=course_id)
            
            # Annotate with user's progress
            from django.db.models import Case, When, Value, BooleanField
            queryset = queryset.annotate(
                is_completed=Case(
                    When(
                        content_progress__enrollment=enrollment,
                        content_progress__is_completed=True,
                        then=Value(True)
                    ),
                    default=Value(False),
                    output_field=BooleanField()
                ),
                last_accessed=Case(
                    When(
                        content_progress__enrollment=enrollment,
                        then='content_progress__last_accessed'
                    ),
                    default=Value(None)
                )
            )
            
            return queryset.order_by('order')
            
        except Enrollment.DoesNotExist:
            return CourseContent.objects.none()
    
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def mark_complete(self, request, course_pk=None, pk=None):
        """Mark a content item as completed"""
        content = self.get_object()
        user = request.user
        
        try:
            enrollment = Enrollment.objects.get(
                user=user,
                course_id=course_pk,
                is_active=True
            )
            
            progress, created = ContentProgress.objects.get_or_create(
                enrollment=enrollment,
                content=content,
                defaults={
                    'started_at': timezone.now(),
                    'last_accessed': timezone.now()
                }
            )
            
            if not progress.is_completed:
                progress.is_completed = True
                progress.completed_at = timezone.now()
                progress.save()
                
                # Check if course is now completed
                completed_contents = enrollment.content_progress.filter(is_completed=True).count()
                total_contents = enrollment.course.contents.count()
                
                if completed_contents == total_contents and total_contents > 0:
                    enrollment.completed_at = timezone.now()
                    enrollment.save()
                    
                    # Create completion notification
                    Notification.objects.create(
                        user=user,
                        notification_type='progress',
                        title=f'Course Completed: {enrollment.course.title}',
                        message=f'Congratulations! You have completed {enrollment.course.title}.',
                        related_course=enrollment.course
                    )
                
                # Create progress notification
                Notification.objects.create(
                    user=user,
                    notification_type='progress',
                    title=f'Progress Update: {content.title}',
                    message=f'You have completed "{content.title}" in {enrollment.course.title}.',
                    related_course=enrollment.course
                )
            
            return Response({'detail': 'Content marked as completed'})
            
        except Enrollment.DoesNotExist:
            return Response({'error': 'Not enrolled in this course'}, status=status.HTTP_404_NOT_FOUND)

class EnrollmentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Enrollment.objects.filter(user=self.request.user, is_active=True)
    
    @action(detail=False, methods=['get'])
    def progress_summary(self, request):
        """Get summary of user's progress across all courses"""
        enrollments = self.get_queryset()
        
        total_courses = enrollments.count()
        completed_courses = enrollments.filter(completed_at__isnull=False).count()
        
        progress_data = []
        for enrollment in enrollments:
            completed_contents = enrollment.content_progress.filter(is_completed=True).count()
            total_contents = enrollment.course.contents.count()
            
            progress_percentage = 0
            if total_contents > 0:
                progress_percentage = (completed_contents / total_contents) * 100
            
            progress_data.append({
                'course_id': enrollment.course.id,
                'course_title': enrollment.course.title,
                'progress_percentage': progress_percentage,
                'completed_contents': completed_contents,
                'total_contents': total_contents,
                'enrolled_at': enrollment.enrolled_at,
                'completed_at': enrollment.completed_at
            })
        
        overall_progress = 0
        if total_courses > 0:
            overall_progress = sum(item['progress_percentage'] for item in progress_data) / total_courses
        
        return Response({
            'overall_progress': overall_progress,
            'total_courses': total_courses,
            'completed_courses': completed_courses,
            'in_progress_courses': total_courses - completed_courses,
            'courses': progress_data
        })

class UserProfileViewSet(viewsets.ModelViewSet):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return UserProfile.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current user's profile"""
        profile = self.request.user.profile
        serializer = self.get_serializer(profile)
        return Response(serializer.data)

class MessageViewSet(viewsets.ModelViewSet):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        return Message.objects.filter(
            Q(sender=user) | Q(receiver=user)
        ).order_by('-timestamp')
    
    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        count = Message.objects.filter(
            receiver=request.user,
            is_read=False
        ).count()
        return Response({'unread_count': count})
    
    @action(detail=False, methods=['get'])
    def admins(self, request):
        """Get list of admins and instructors"""
        admins = User.objects.filter(
            Q(profile__role__in=['admin', 'instructor']) | Q(is_staff=True)
        ).distinct()
        
        admin_data = []
        for admin in admins:
            admin_data.append({
                'id': admin.id,
                'username': admin.username,
                'email': admin.email,
                'first_name': admin.first_name,
                'last_name': admin.last_name,
                'role': admin.profile.role if hasattr(admin, 'profile') else 'admin',
                'is_online': False
            })
        
        return Response(admin_data)

class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user).order_by('-created_at')
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        count = self.get_queryset().filter(is_read=False).count()
        return Response({'unread_count': count})

class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Review.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # Ensure user has a profile
        if not hasattr(user, 'profile'):
            UserProfile.objects.create(user=user, role='student')
        
        serializer = UserSerializer(user)
        
        # Get user's enrollments and progress
        enrollments = Enrollment.objects.filter(user=user, is_active=True)
        enrollment_data = []
        for enrollment in enrollments:
            completed_contents = enrollment.content_progress.filter(is_completed=True).count()
            total_contents = enrollment.course.contents.count()
            progress = 0
            if total_contents > 0:
                progress = (completed_contents / total_contents) * 100
            
            enrollment_data.append({
                'course_id': enrollment.course.id,
                'course_title': enrollment.course.title,
                'progress': progress
            })
        
        return Response({
            'user': serializer.data,
            'profile': {
                'role': user.profile.role,
                'profile_picture': user.profile.profile_picture.url if user.profile.profile_picture else None,
                'bio': user.profile.bio,
            },
            'enrollments': enrollment_data,
            'unread_messages': Message.objects.filter(receiver=user, is_read=False).count(),
            'unread_notifications': Notification.objects.filter(user=user, is_read=False).count()
        })

class StatisticsView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # User-specific statistics
        enrollments = Enrollment.objects.filter(user=user, is_active=True)
        total_enrollments = enrollments.count()
        completed_courses = enrollments.filter(completed_at__isnull=False).count()
        
        # Time spent learning
        total_time_spent = ContentProgress.objects.filter(
            enrollment__user=user,
            enrollment__is_active=True
        ).aggregate(total_time=Sum('time_spent'))['total_time'] or 0
        
        # Recent activity
        recent_progress = ContentProgress.objects.filter(
            enrollment__user=user
        ).order_by('-last_accessed')[:5]
        
        recent_activity = []
        for progress in recent_progress:
            recent_activity.append({
                'content_title': progress.content.title,
                'course_title': progress.content.course.title,
                'is_completed': progress.is_completed,
                'last_accessed': progress.last_accessed,
                'time_spent': progress.time_spent
            })
        
        # Calculate average progress
        avg_progress = 0
        if total_enrollments > 0:
            total_progress = 0
            for enrollment in enrollments:
                completed_contents = enrollment.content_progress.filter(is_completed=True).count()
                total_contents = enrollment.course.contents.count()
                if total_contents > 0:
                    total_progress += (completed_contents / total_contents) * 100
            avg_progress = total_progress / total_enrollments
        
        return Response({
            'total_enrollments': total_enrollments,
            'completed_courses': completed_courses,
            'in_progress_courses': total_enrollments - completed_courses,
            'total_time_spent': total_time_spent,
            'average_progress': avg_progress,
            'recent_activity': recent_activity
        })