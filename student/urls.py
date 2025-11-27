# student/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # ✅ Home page - must be first
    path('', views.student_home, name='student-home'),
    
    # ✅ Bot API endpoints
    path('bot/register/', views.bot_register, name='bot_register'),
    path('bot/check/', views.bot_check_user, name='bot_check_user'),
    path('bot/start-test/', views.bot_start_test, name='bot_start_test'),
    
    # ✅ IMPORTANT: All specific paths MUST come BEFORE the catch-all <str:test_id>
    
    # Submit test
    path('submit/<int:attempt_id>/', views.submit_test, name='submit_test'),
    
    # View results
    path('result/<int:attempt_id>/', views.test_result, name='test_result'),
    
    # API endpoint - check remaining time
    path('api/check-time/<int:attempt_id>/', views.check_time_remaining, name='check_time_remaining'),
    
    # Debug endpoints

    path('status/<str:test_id>/', views.check_test_status, name='check_test_status'),
    
    # Telegram bot session authentication
    path('start/<str:session_key>/<str:test_id>/', views.set_session_from_bot, name='bot_start_test'),
    
    # ✅ CATCH-ALL: Test page - MUST BE LAST!
    # This matches any remaining URL like /student/123456/
    path('<str:test_id>/', views.student_test, name='student_test'),
]