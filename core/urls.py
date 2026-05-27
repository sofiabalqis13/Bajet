from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.views.generic.base import RedirectView
from spending import views as spending_views

admin.site.site_header = 'Bajet Admin'
admin.site.site_title = 'Bajet Admin Portal'
admin.site.index_title = 'User & Data Management'

urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url='data:,', permanent=True)),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('spending/', include('spending.urls')),
    path('admin-dashboard/', spending_views.admin_dashboard, name='admin_dashboard'),
    path('', lambda request: redirect('accounts:login')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
