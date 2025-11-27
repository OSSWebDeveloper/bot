# teacher/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Home and main pages
    path('', views.teacher_home, name='teacher-home'),
    path('test_db/', views.test_db, name='test_db'),
    
    # Test management
    path('add_test_group/', views.add_test_group, name='add_test_group'),
    path('add_tests/<int:group_id>/', views.add_tests, name='add_tests'),
    path('save_tests/<int:group_id>/', views.save_tests, name='save_tests'),
    path('test/change/<int:group_id>/', views.test_change, name='test_change'),
    
    # Test control
    path('toggle_time/<int:id>/', views.toggle_time, name='toggle_time'),
    path('start_test/<int:id>/', views.start_test, name='start_test'),
    
    # Results views
    path('results/general/<int:group_id>/', views.test_results_general, name='test_results_general'),
    path('results/rasch/<int:group_id>/', views.test_results_rasch, name='test_results_rasch'),
    
    # ✅ Debug view - temporary (remove in production)
    path('debug/list-tests/', views.list_all_tests, name='list_all_tests'),
]