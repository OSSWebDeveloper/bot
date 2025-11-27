# your_project/urls.py (main project urls)

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # ✅ IMPORTANT: Teacher URLs MUST come BEFORE student URLs
    path('teacher/', include('teacher.urls')),
    
    # ✅ Student URLs
    path('student/', include('student.urls')),
    
    # ✅ Redirect root to student home
    path('', lambda request: redirect('student-home')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)