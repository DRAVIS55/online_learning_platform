from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    Course, CourseContent, Enrollment, ContentProgress, 
    UserProfile, Message, Notification, Review, 
    Category, Content, DownloadRecord
)

# Register UserProfile inline with User
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'User Profiles'

# Custom User Admin that includes UserProfile
class UserAdmin(BaseUserAdmin):
    inlines = [UserProfileInline]
    list_display = ['username', 'email', 'first_name', 'last_name', 'is_staff', 'get_role']
    list_filter = ['is_staff', 'is_superuser', 'is_active']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    def get_role(self, obj):
        try:
            return obj.profile.role
        except UserProfile.DoesNotExist:
            return "No Profile"
    get_role.short_description = 'Role'

# Unregister default User admin and register with custom admin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'level', 'instructor', 'price', 'is_active', 'created_at', 'student_count', 'average_rating']
    list_filter = ['is_active', 'level', 'category', 'created_at']
    search_fields = ['title', 'description', 'category', 'instructor']
    prepopulated_fields = {}
    readonly_fields = ['created_at', 'updated_at', 'student_count', 'average_rating']
    fieldsets = [
        ('Basic Information', {
            'fields': ['title', 'description', 'category', 'instructor']
        }),
        ('Course Details', {
            'fields': ['duration', 'level', 'price', 'thumbnail']
        }),
        ('Additional Information', {
            'fields': ['prerequisites', 'learning_objectives']
        }),
        ('Status', {
            'fields': ['is_active', 'created_at', 'updated_at']
        }),
        ('Statistics', {
            'fields': ['student_count', 'average_rating']
        }),
    ]

@admin.register(CourseContent)
class CourseContentAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'content_type', 'order', 'is_required', 'created_at']
    list_filter = ['content_type', 'is_required', 'created_at']
    search_fields = ['title', 'description', 'course__title']
    list_editable = ['order', 'is_required']
    ordering = ['course', 'order']

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'enrolled_at', 'is_active', 'completed_at', 'progress']
    list_filter = ['is_active', 'enrolled_at', 'completed_at']
    search_fields = ['user__username', 'user__email', 'course__title']
    readonly_fields = ['enrolled_at', 'progress']
    list_editable = ['is_active']

@admin.register(ContentProgress)
class ContentProgressAdmin(admin.ModelAdmin):
    list_display = ['enrollment', 'content', 'is_completed', 'last_accessed', 'time_spent']
    list_filter = ['is_completed', 'last_accessed']
    search_fields = ['enrollment__user__username', 'content__title']
    readonly_fields = ['last_accessed']

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['sender', 'receiver', 'subject', 'is_read', 'timestamp']
    list_filter = ['is_read', 'timestamp']
    search_fields = ['sender__username', 'receiver__username', 'subject', 'content']
    readonly_fields = ['timestamp']

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    readonly_fields = ['created_at']
    list_editable = ['is_read']

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'course', 'rating', 'created_at', 'updated_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['user__username', 'course__title', 'comment']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {}

@admin.register(Content)
class ContentAdmin(admin.ModelAdmin):
    list_display = ['title', 'content_type', 'category', 'uploaded_by', 'view_count', 'download_count', 'is_active', 'created_at']
    list_filter = ['content_type', 'is_active', 'created_at', 'category']
    search_fields = ['title', 'description']
    readonly_fields = ['view_count', 'download_count', 'created_at', 'updated_at']

@admin.register(DownloadRecord)
class DownloadRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'content', 'downloaded_at']
    list_filter = ['downloaded_at']
    search_fields = ['user__username', 'content__title']
    readonly_fields = ['downloaded_at']