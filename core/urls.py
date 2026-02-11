from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts.views import landing_view # We will create this next

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Root URL displays the Landing Page
    path('', landing_view, name='landing'),
    
    # Include App URLs
    path('accounts/', include('accounts.urls')),
    path('attendance/', include('attendance.urls')),
    path('analytics/', include('analytics.urls')),
    path('management/', include('management.urls')),
]

# Important for serving Student Face Images during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)