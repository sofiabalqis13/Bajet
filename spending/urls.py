from django.urls import path
from . import views

app_name = 'spending'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('statement/delete/<int:pk>/', views.delete_statement, name='delete_statement'),
    path('upload/', views.upload_statement, name='upload'),
    path('add/', views.add_transaction, name='add_transaction'),
    path('delete/<int:pk>/', views.delete_transaction, name='delete_transaction'),
    path('category/<int:pk>/', views.update_category, name='update_category'),
    path('clear/', views.clear_all, name='clear_all'),
]
