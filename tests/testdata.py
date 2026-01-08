# File: populate_data.py
import os
import sys
import random
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'TT_SYSTEM.settings')
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django
django.setup()

from django.contrib.auth.models import User
from core.models import (
    UserProfile, Course, CourseContent, Enrollment, ContentProgress,
    Review, Category, Content, DownloadRecord, Message, Notification
)

def create_users():
    """Create sample users"""
    print("Creating users...")
    
    users_data = [
        # Admin users
        {'username': 'admin', 'email': 'admin@chuka.ac.ke', 'password': 'admin123', 'role': 'admin'},
        
        # Instructors
        {'username': 'prof_mwangi', 'email': 'mwangi@chuka.ac.ke', 'password': 'instructor123', 'role': 'instructor'},
        {'username': 'dr_akinyi', 'email': 'akinyi@chuka.ac.ke', 'password': 'instructor123', 'role': 'instructor'},
        
        # Students
        {'username': 'john_doe', 'email': 'john@student.chuka.ac.ke', 'password': 'student123', 'role': 'student'},
        {'username': 'jane_smith', 'email': 'jane@student.chuka.ac.ke', 'password': 'student123', 'role': 'student'},
        {'username': 'peter_kamau', 'email': 'peter@student.chuka.ac.ke', 'password': 'student123', 'role': 'student'},
        {'username': 'mary_wambui', 'email': 'mary@student.chuka.ac.ke', 'password': 'student123', 'role': 'student'},
        {'username': 'david_ouma', 'email': 'david@student.chuka.ac.ke', 'password': 'student123', 'role': 'student'},
    ]
    
    created_users = {}
    for user_data in users_data:
        if not User.objects.filter(username=user_data['username']).exists():
            user = User.objects.create_user(
                username=user_data['username'],
                email=user_data['email'],
                password=user_data['password']
            )
            # Create profile
            profile = UserProfile.objects.get(user=user)
            profile.role = user_data['role']
            profile.bio = f"This is {user_data['username']}'s profile"
            profile.phone = f"+2547{random.randint(1000000, 9999999)}"
            profile.save()
            created_users[user_data['username']] = user
            print(f"  Created user: {user.username} ({profile.role})")
        else:
            created_users[user_data['username']] = User.objects.get(username=user_data['username'])
    
    return created_users

def create_categories():
    """Create sample categories"""
    print("Creating categories...")
    
    categories_data = [
        {'name': 'Computer Science', 'description': 'Programming, algorithms, and computer systems', 'icon': 'fas fa-laptop-code'},
        {'name': 'Mathematics', 'description': 'Calculus, algebra, statistics', 'icon': 'fas fa-calculator'},
        {'name': 'Physics', 'description': 'Mechanics, thermodynamics, electromagnetism', 'icon': 'fas fa-atom'},
        {'name': 'Engineering', 'description': 'Civil, mechanical, electrical engineering', 'icon': 'fas fa-cogs'},
        {'name': 'Business', 'description': 'Management, marketing, finance', 'icon': 'fas fa-chart-line'},
        {'name': 'Languages', 'description': 'English, French, Swahili', 'icon': 'fas fa-language'},
    ]
    
    created_categories = {}
    for cat_data in categories_data:
        category, created = Category.objects.get_or_create(
            name=cat_data['name'],
            defaults=cat_data
        )
        created_categories[cat_data['name']] = category
        print(f"  Created category: {category.name}")
    
    return created_categories

def create_courses(users, categories):
    """Create sample courses"""
    print("Creating courses...")
    
    courses_data = [
        {
            'title': 'Introduction to Python Programming',
            'description': 'Learn Python from scratch with practical examples',
            'category': 'Computer Science',
            'duration': '8 weeks',
            'level': 'beginner',
            'instructor': 'Prof. Mwangi',
            'price': 0,
            'prerequisites': 'Basic computer literacy',
            'learning_objectives': 'Understand Python syntax, write simple programs, use libraries'
        },
        {
            'title': 'Web Development with Django',
            'description': 'Build web applications using Django framework',
            'category': 'Computer Science',
            'duration': '12 weeks',
            'level': 'intermediate',
            'instructor': 'Dr. Akinyi',
            'price': 5000,
            'prerequisites': 'Python programming knowledge',
            'learning_objectives': 'Build REST APIs, create web apps, deploy Django projects'
        },
        {
            'title': 'Data Science Fundamentals',
            'description': 'Introduction to data analysis and visualization',
            'category': 'Computer Science',
            'duration': '10 weeks',
            'level': 'intermediate',
            'instructor': 'Prof. Mwangi',
            'price': 7500,
            'prerequisites': 'Python and basic statistics',
            'learning_objectives': 'Data cleaning, analysis with pandas, visualization with matplotlib'
        },
        {
            'title': 'Calculus I',
            'description': 'Introduction to differential and integral calculus',
            'category': 'Mathematics',
            'duration': '14 weeks',
            'level': 'beginner',
            'instructor': 'Dr. Akinyi',
            'price': 0,
            'prerequisites': 'High school mathematics',
            'learning_objectives': 'Understand limits, derivatives, integrals, and applications'
        },
        {
            'title': 'Business Management',
            'description': 'Principles of modern business management',
            'category': 'Business',
            'duration': '8 weeks',
            'level': 'beginner',
            'instructor': 'Prof. Mwangi',
            'price': 3000,
            'prerequisites': 'None',
            'learning_objectives': 'Understand management principles, organizational behavior, strategy'
        },
    ]
    
    created_courses = []
    for course_data in courses_data:
        course = Course.objects.create(
            title=course_data['title'],
            description=course_data['description'],
            category=course_data['category'],
            duration=course_data['duration'],
            level=course_data['level'],
            instructor=course_data['instructor'],
            price=course_data['price'],
            prerequisites=course_data['prerequisites'],
            learning_objectives=course_data['learning_objectives']
        )
        created_courses.append(course)
        print(f"  Created course: {course.title}")
    
    return created_courses

def create_course_contents(courses):
    """Create sample course contents"""
    print("Creating course contents...")
    
    content_templates = [
        {
            'title': 'Introduction Video',
            'content_type': 'video',
            'description': 'Welcome and course overview',
            'duration': '15 min',
            'order': 1
        },
        {
            'title': 'Lecture Notes PDF',
            'content_type': 'document',
            'description': 'Detailed lecture notes for week 1',
            'duration': '30 min',
            'order': 2
        },
        {
            'title': 'Practice Quiz',
            'content_type': 'quiz',
            'description': 'Test your understanding',
            'duration': '20 min',
            'order': 3
        },
        {
            'title': 'Assignment 1',
            'content_type': 'assignment',
            'description': 'First practical assignment',
            'duration': '2 hours',
            'order': 4
        },
        {
            'title': 'Additional Resources',
            'content_type': 'link',
            'description': 'Useful external links',
            'url': 'https://example.com/resources',
            'order': 5
        },
    ]
    
    for course in courses:
        for i, template in enumerate(content_templates):
            content = CourseContent.objects.create(
                course=course,
                title=f"{template['title']} - {course.title.split()[0]}",
                content_type=template['content_type'],
                description=template['description'],
                duration=template.get('duration', ''),
                url=template.get('url', ''),
                order=template['order'] + (i * 10)
            )
        print(f"  Created contents for: {course.title}")

def create_enrollments(users, courses):
    """Create sample enrollments"""
    print("Creating enrollments...")
    
    students = [users['john_doe'], users['jane_smith'], users['peter_kamau'], 
                users['mary_wambui'], users['david_ouma']]
    
    for student in students:
        # Enroll each student in 2-3 random courses
        enrolled_courses = random.sample(courses, min(3, len(courses)))
        for course in enrolled_courses:
            enrollment, created = Enrollment.objects.get_or_create(
                user=student,
                course=course,
                defaults={'is_active': True}
            )
            
            # Create content progress for some contents
            contents = course.contents.all()
            if contents:
                # Mark some contents as completed
                for content in contents[:random.randint(1, len(contents)//2)]:
                    progress, _ = ContentProgress.objects.get_or_create(
                        enrollment=enrollment,
                        content=content,
                        defaults={
                            'is_completed': random.choice([True, False]),
                            'time_spent': random.randint(300, 3600)  # 5-60 minutes
                        }
                    )
        
        print(f"  Enrolled {student.username} in {len(enrolled_courses)} courses")

def create_reviews(users, courses):
    """Create sample reviews"""
    print("Creating reviews...")
    
    students = [users['john_doe'], users['jane_smith'], users['peter_kamau']]
    review_comments = [
        "Excellent course, very well explained!",
        "Good material but could use more examples.",
        "The instructor was very knowledgeable.",
        "Perfect for beginners.",
        "Challenging but rewarding.",
        "Would recommend to others.",
        "Great practical assignments.",
        "Too fast-paced for beginners.",
        "Excellent course structure.",
        "Very informative and engaging."
    ]
    
    for course in courses:
        for student in random.sample(students, min(2, len(students))):
            if not Review.objects.filter(user=student, course=course).exists():
                Review.objects.create(
                    user=student,
                    course=course,
                    rating=random.randint(3, 5),
                    comment=random.choice(review_comments)
                )
    
    print(f"  Created reviews for courses")

def create_messages(users):
    """Create sample messages"""
    print("Creating messages...")
    
    message_templates = [
        {"subject": "Welcome to LMS", "content": "Welcome to our Learning Management System!"},
        {"subject": "Assignment Submission", "content": "When is the assignment due?"},
        {"subject": "Course Query", "content": "I have a question about the course material."},
        {"subject": "Technical Issue", "content": "I'm having trouble accessing the video lectures."},
        {"subject": "Grade Inquiry", "content": "Could you clarify my grade for the last quiz?"},
    ]
    
    admin = users['admin']
    prof = users['prof_mwangi']
    students = [users['john_doe'], users['jane_smith']]
    
    for student in students:
        for template in message_templates[:2]:
            Message.objects.create(
                sender=student,
                receiver=prof,
                subject=template['subject'],
                content=template['content'],
                is_read=random.choice([True, False])
            )
            
            # Reply from instructor
            Message.objects.create(
                sender=prof,
                receiver=student,
                subject=f"Re: {template['subject']}",
                content=f"Thank you for your message. I'll get back to you soon.",
                is_read=True
            )
    
    print(f"  Created sample messages")

def create_notifications(users, courses):
    """Create sample notifications"""
    print("Creating notifications...")
    
    students = [users['john_doe'], users['jane_smith'], users['peter_kamau']]
    
    notifications = [
        {
            'type': 'course_update',
            'title': 'New Content Added',
            'message': 'New lecture notes have been uploaded to your course.',
        },
        {
            'type': 'announcement',
            'title': 'System Maintenance',
            'message': 'The system will be down for maintenance on Saturday.',
        },
        {
            'type': 'progress',
            'title': 'Course Progress',
            'message': 'You have completed 50% of the course material.',
        },
    ]
    
    for student in students:
        for notif in notifications:
            Notification.objects.create(
                user=student,
                notification_type=notif['type'],
                title=notif['title'],
                message=notif['message'],
                is_read=random.choice([True, False]),
                related_course=random.choice(courses) if courses else None
            )
    
    print(f"  Created notifications")

def create_general_content(categories, users):
    """Create general content (separate from course content)"""
    print("Creating general content...")
    
    prof = users['prof_mwangi']
    
    content_data = [
        {
            'title': 'University Research Guidelines',
            'description': 'Official guidelines for research projects',
            'content_type': 'document',
            'category': categories['Computer Science'],
        },
        {
            'title': 'Library Tutorial',
            'description': 'How to use the university library system',
            'content_type': 'video',
            'category': categories['Business'],
        },
        {
            'title': 'Academic Calendar 2024',
            'description': 'Important dates and deadlines',
            'content_type': 'document',
            'category': categories['Mathematics'],
        },
    ]
    
    for data in content_data:
        content = Content.objects.create(
            title=data['title'],
            description=data['description'],
            content_type=data['content_type'],
            category=data['category'],
            uploaded_by=prof,
            view_count=random.randint(10, 100),
            download_count=random.randint(5, 50),
            file='dummy.pdf'  # You'll need actual files in production
        )
        print(f"  Created content: {content.title}")

def main():
    """Main function to populate all data"""
    print("=" * 60)
    print("POPULATING DATABASE WITH SAMPLE DATA")
    print("=" * 60)
    
    try:
        # Clear existing data (optional - comment out if you want to keep existing data)
        # Course.objects.all().delete()
        # User.objects.exclude(username='autoshedulersystemdravtech').delete()
        
        # Create all data
        users = create_users()
        print()
        
        categories = create_categories()
        print()
        
        courses = create_courses(users, categories)
        print()
        
        create_course_contents(courses)
        print()
        
        create_enrollments(users, courses)
        print()
        
        create_reviews(users, courses)
        print()
        
        create_messages(users)
        print()
        
        create_notifications(users, courses)
        print()
        
        create_general_content(categories, users)
        print()
        
        print("=" * 60)
        print("DATA POPULATION COMPLETE!")
        print("=" * 60)
        print(f"Created: {User.objects.count()} users")
        print(f"Created: {Course.objects.count()} courses")
        print(f"Created: {Enrollment.objects.count()} enrollments")
        print(f"Created: {Review.objects.count()} reviews")
        print(f"Created: {Message.objects.count()} messages")
        
        # Create superuser if not exists
        if not User.objects.filter(username='admin').exists():
            print("\nCreating superuser...")
            os.system('python manage.py createsuperuser --username=admin --email=admin@chuka.ac.ke --noinput')
            # Set password
            admin_user = User.objects.get(username='admin')
            admin_user.set_password('admin123')
            admin_user.save()
            print("Superuser created: username='admin', password='admin123'")
        
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()