from django.urls import path
from . import views 
from .views import choose_role


app_name = 'profiles'
urlpatterns = [
    path('', views.profile_view, name='profile'),
    path('choose-role/', choose_role, name='choose_role'),
    path('member/', views.member_view, name='member'),
    path('exec/', views.exec_view, name='exec'),
    path('cio/create/', views.create_cio, name='create_cio'),
    path('cio/settings/', views.cio_settings_redirect, name='cio_settings_redirect'),
    path('cio/<int:cio_id>/settings/', views.cio_settings_view, name='cio_settings'),
]