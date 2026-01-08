from django.urls import path, include
from django.contrib.auth import views as auth_views
from rest_framework.routers import DefaultRouter
from . import views
from .views import (
    CourseViewSet, CourseContentViewSet, EnrollmentViewSet,
    UserProfileViewSet, MessageViewSet, NotificationViewSet,
    ReviewViewSet, CurrentUserView, StatisticsView
)
from .admin_views import *
from .instructor_views import *
from . import global_auth

# Create a router and register our viewsets
router = DefaultRouter()
router.register(r'courses', CourseViewSet, basename='course')
router.register(r'enrollments', EnrollmentViewSet, basename='enrollment')
router.register(r'profile', UserProfileViewSet, basename='profile')
router.register(r'messages', MessageViewSet, basename='message')
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'reviews', ReviewViewSet, basename='review')

urlpatterns = [
    # Main pages
    path('student/dashboard/', views.home, name='home'),
    
    # Authentication endpoints
    path('api/auth/login/', views.custom_login, name='login'),
    path('api/auth/register/', views.custom_register, name='register'),
    path('api/logout/', views.custom_logout, name='logout'),
    
    # Dashboard endpoints
    path('api/categories/', views.get_categories, name='get-categories'),
    path('api/content/', views.get_recent_content, name='recent-content'),
    path('api/content/upload/', views.upload_content, name='upload-content'),
    path('api/content/category/<int:category_id>/', views.get_content_by_category, name='content-by-category'),
    path('api/content/<int:content_id>/increment_view/', views.increment_view, name='increment-view'),
    path('api/content/<int:content_id>/download/', views.download_content, name='download-content'),
    
    # Message endpoints
    path('api/messages/', views.get_messages, name='get-messages'),
    path('api/messages/send/', views.send_message, name='send-message'),
    path('api/messages/unread_count/', views.get_unread_count, name='unread-count'),
    path('api/messages/<int:message_id>/mark_read/', views.mark_message_read, name='mark-read'),
    
    # REST API endpoints
    path('api/', include(router.urls)),
    
    # Course content endpoints
    path('api/courses/<int:course_pk>/contents/', 
         CourseContentViewSet.as_view({'get': 'list', 'post': 'create'}), 
         name='course-content-list'),
    path('api/courses/<int:course_pk>/contents/<int:pk>/', 
         CourseContentViewSet.as_view({'get': 'retrieve', 'put': 'update', 'delete': 'destroy'}), 
         name='course-content-detail'),
    path('api/courses/<int:course_pk>/contents/<int:pk>/mark_complete/', 
         CourseContentViewSet.as_view({'post': 'mark_complete'}), 
         name='mark-content-complete'),
    
    # Additional API endpoints
    path('api/users/me/', CurrentUserView.as_view(), name='current-user'),
    path('api/statistics/', StatisticsView.as_view(), name='statistics'),
    
    # Enrollment progress summary
    path('api/enrollments/progress_summary/', 
         EnrollmentViewSet.as_view({'get': 'progress_summary'}), 
         name='enrollment-progress-summary'),
    
    # Message admin list
    path('api/messages/admins/', 
         MessageViewSet.as_view({'get': 'admins'}), 
         name='message-admins'),
    
    # DRF authentication endpoints
    path('api-auth/', include('rest_framework.urls', namespace='rest_framework')),
    
    # Password reset endpoints
    path('password-reset/', 
         auth_views.PasswordResetView.as_view(template_name='registration/password_reset.html'),
         name='password_reset'),
    path('password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'),
         name='password_reset_done'),
    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'),
         name='password_reset_confirm'),
    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'),
         name='password_reset_complete'),
    
    # Admin URLs
    path('cdam/admin/', admin_panel, name='admin_panel'),
    path('api/admin/dashboard/', admin_dashboard, name='admin_dashboard'),
    path('api/admin/users/', admin_users_list, name='admin_users_list'),
    path('api/admin/users/create/', admin_create_user, name='admin_create_user'),
    path('api/admin/users/<int:user_id>/delete/', admin_delete_user, name='admin_delete_user'),
    path('api/admin/users/<int:user_id>/toggle_status/', admin_toggle_user_status, name='admin_toggle_user_status'),
    path('api/admin/courses/', admin_courses_list, name='admin_courses_list'),
    path('api/admin/courses/<int:course_id>/toggle_status/', admin_toggle_course_status, name='admin_toggle_course_status'),
    path('api/admin/courses/<int:course_id>/delete/', admin_delete_course, name='admin_delete_course'),
    path('api/admin/content/', admin_content_list, name='admin_content_list'),
    path('api/admin/content/<int:content_id>/delete/', admin_delete_content, name='admin_delete_content'),
    path('api/admin/messages/', admin_messages_list, name='admin_messages_list'),
    path('api/admin/messages/<int:message_id>/delete/', admin_delete_message, name='admin_delete_message'),
    path('api/admin/categories/', admin_categories_list, name='admin_categories_list'),
    path('api/admin/categories/create/', admin_create_category, name='admin_create_category'),
    path('api/admin/categories/<int:category_id>/delete/', admin_delete_category, name='admin_delete_category'),
    
    # Instructor URLs
    path('instructor/dashboard/', instructor_view, name='instructor_dashboard'),
    path('api/instructor/statistics/', instructor_statistics, name='instructor_statistics'),
    path('api/instructor/courses/', instructor_courses, name='instructor_courses'),
    path('api/instructor/students/', instructor_students, name='instructor_students'),
    path('api/instructor/allocate-students/', allocate_students, name='allocate_students'),
    path('api/instructor/unenroll/<int:enrollment_id>/', unenroll_student, name='unenroll_student'),
    path('api/instructor/progress/<int:user_id>/<int:course_id>/', student_progress_detail, name='student_progress_detail'),
    path('api/instructor/bulk-message/', send_bulk_message, name='send_bulk_message'),
    path('api/instructor/analytics/<int:course_id>/', course_analytics, name='course_analytics'),
    path('api/instructor/create-course/', instructor_create_course, name='instructor_create_course'),
    path('api/instructor/update-course/<int:course_id>/', instructor_update_course, name='instructor_update_course'),
    path('api/instructor/delete-course/<int:course_id>/', instructor_delete_course, name='instructor_delete_course'),
    path('api/instructor/upload-content/<int:course_id>/', 
         instructor_upload_content, 
         name='instructor_upload_content'),
    path('api/instructor/recent-uploads/', 
         instructor_recent_uploads, 
         name='instructor_recent_uploads'),
    # Course API endpoints with instructor filtering
    path('api/courses/my_courses/', CourseViewSet.as_view({'get': 'my_courses'}), name='course-my-courses'),
    path('api/courses/<int:pk>/course_stats/', CourseViewSet.as_view({'get': 'course_stats'}), name='course-stats'),
    path('api/courses/<int:pk>/toggle_status/', CourseViewSet.as_view({'post': 'toggle_status'}), name='course-toggle-status'),
    
    # Global auth
    path('', global_auth.login_page, name='login'),
    path('logout/', global_auth.logout_view, name='logout'),
]