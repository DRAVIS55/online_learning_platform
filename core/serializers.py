from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import *

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['date_joined']

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    role = serializers.CharField(write_only=True, required=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2', 'first_name', 'last_name', 'role']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields don't match."})
        return attrs
    
    def create(self, validated_data):
        role = validated_data.pop('role')
        validated_data.pop('password2')
        
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        
        UserProfile.objects.create(user=user, role=role)
        
        return user

class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    profile_picture_url = serializers.SerializerMethodField()
    
    class Meta:
        model = UserProfile
        fields = ['id', 'user', 'role', 'profile_picture', 'profile_picture_url', 
                 'bio', 'phone', 'date_of_birth', 'address', 'is_email_verified',
                 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at', 'is_email_verified']
    
    def get_profile_picture_url(self, obj):
        if obj.profile_picture:
            return obj.profile_picture.url
        return None

# In your serializers.py, make sure CourseSerializer handles missing fields
class CourseSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(read_only=True)
    avg_rating = serializers.FloatField(read_only=True)
    content_count = serializers.IntegerField(read_only=True)
    completion_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Course
        fields = [
            'id', 'title', 'description', 'category', 'duration', 
            'level', 'instructor', 'price', 'thumbnail', 'is_active',
            'created_at', 'student_count', 'avg_rating', 'content_count',
            'completion_count'
        ]
        read_only_fields = ['created_at', 'student_count', 'avg_rating', 'content_count', 'completion_count']
    
    def get_student_count(self, obj):
        return obj.enrollments.filter(is_active=True).count()
    
    def get_avg_rating(self, obj):
        reviews = obj.reviews.all()
        if reviews:
            return round(sum(review.rating for review in reviews) / len(reviews), 1)
        return 0
    
    def get_content_count(self, obj):
        return obj.contents.count()
    
    def get_completion_count(self, obj):
        return obj.enrollments.filter(completed_at__isnull=False).count()
class CourseContentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    file_url = serializers.SerializerMethodField()
    is_completed = serializers.BooleanField(read_only=True)
    last_accessed = serializers.DateTimeField(read_only=True)
    
    class Meta:
        model = CourseContent
        fields = ['id', 'course', 'course_title', 'title', 'content_type', 'description',
                 'file', 'file_url', 'url', 'duration', 'order', 'is_required',
                 'created_at', 'updated_at', 'is_completed', 'last_accessed']
        read_only_fields = ['created_at', 'updated_at', 'is_completed', 'last_accessed']
    
    def get_file_url(self, obj):
        if obj.file:
            return obj.file.url
        return None

class EnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='course.title', read_only=True)
    course_thumbnail = serializers.SerializerMethodField()
    instructor = serializers.CharField(source='course.instructor', read_only=True)
    
    class Meta:
        model = Enrollment
        fields = ['id', 'course', 'course_title', 'course_thumbnail', 'instructor',
                 'enrolled_at', 'is_active', 'completed_at', 'progress']
        read_only_fields = ['enrolled_at', 'progress']
    
    def get_course_thumbnail(self, obj):
        if obj.course.thumbnail:
            return obj.course.thumbnail.url
        return None

class ContentProgressSerializer(serializers.ModelSerializer):
    content_title = serializers.CharField(source='content.title', read_only=True)
    content_type = serializers.CharField(source='content.content_type', read_only=True)
    
    class Meta:
        model = ContentProgress
        fields = ['id', 'content', 'content_title', 'content_type', 'is_completed',
                 'started_at', 'completed_at', 'time_spent', 'last_accessed']
        read_only_fields = ['last_accessed']

class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    receiver_name = serializers.CharField(source='receiver.username', read_only=True)
    sender_role = serializers.SerializerMethodField()
    
    class Meta:
        model = Message
        fields = ['id', 'sender', 'sender_name', 'sender_role', 'receiver', 'receiver_name',
                 'subject', 'content', 'is_read', 'timestamp', 'parent_message']
        read_only_fields = ['sender', 'timestamp']
    
    def get_sender_role(self, obj):
        if hasattr(obj.sender, 'profile'):
            return obj.sender.profile.role
        return 'user'

class NotificationSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source='related_course.title', read_only=True)
    
    class Meta:
        model = Notification
        fields = ['id', 'notification_type', 'title', 'message', 'is_read',
                 'created_at', 'link', 'related_course', 'course_title']
        read_only_fields = ['created_at']

class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    
    class Meta:
        model = Review
        fields = ['id', 'user', 'user_name', 'course', 'course_title', 'rating',
                 'comment', 'created_at', 'updated_at']
        read_only_fields = ['user', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        user = self.context['request'].user
        course = validated_data['course']
        
        if not Enrollment.objects.filter(user=user, course=course, is_active=True).exists():
            raise serializers.ValidationError("You must be enrolled in the course to review it.")
        
        if Review.objects.filter(user=user, course=course).exists():
            raise serializers.ValidationError("You have already reviewed this course.")
        
        validated_data['user'] = user
        return super().create(validated_data)

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class ContentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source='uploaded_by.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    file_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Content
        fields = ['id', 'title', 'description', 'content_type', 'category', 'category_name',
                 'file', 'file_url', 'uploaded_by', 'uploaded_by_name', 'view_count',
                 'download_count', 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['uploaded_by', 'view_count', 'download_count', 'created_at', 'updated_at']
    
    def get_file_url(self, obj):
        if obj.file:
            return obj.file.url
        return None

class DashboardMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    timestamp_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = Message
        fields = ['id', 'sender', 'sender_name', 'receiver', 'content', 'is_read',
                 'timestamp', 'timestamp_formatted']
    
    def get_timestamp_formatted(self, obj):
        return obj.timestamp.strftime('%Y-%m-%d %H:%M')
    
class AdminUserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    profile_picture = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 
                 'date_joined', 'is_active', 'is_staff', 'last_login',
                 'role', 'profile_picture']
    
    def get_role(self, obj):
        try:
            return obj.profile.role
        except UserProfile.DoesNotExist:
            return 'student'
    
    def get_profile_picture(self, obj):
        try:
            if obj.profile.profile_picture:
                return obj.profile.profile_picture.url
        except UserProfile.DoesNotExist:
            pass
        return None

class AdminCourseSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    
    class Meta:
        model = Course
        fields = ['id', 'title', 'description', 'category', 'duration', 
                 'level', 'instructor', 'price', 'thumbnail', 'is_active',
                 'created_at', 'updated_at', 'student_count', 'average_rating']
class InstructorCourseSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(read_only=True)
    avg_rating = serializers.FloatField(read_only=True)
    content_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = Course
        fields = [
            'id', 'title', 'description', 'category', 'level', 'duration',
            'instructor', 'price', 'thumbnail', 'is_active', 'created_at',
            'student_count', 'avg_rating', 'content_count'
        ]

class InstructorEnrollmentSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    user_email = serializers.SerializerMethodField()
    course_title = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'user_id', 'user_name', 'user_email', 
            'course_id', 'course_title', 'enrolled_at',
            'progress', 'is_active', 'completed_at'
        ]
    
    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    
    def get_user_email(self, obj):
        return obj.user.email
    
    def get_course_title(self, obj):
        return obj.course.title
    
    def get_progress(self, obj):
        return obj.progress