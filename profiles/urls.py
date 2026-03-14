from django.urls import path
from . import views 

app_name = 'profiles'
urlpatterns = [
    path('', views.profile_view, name='profile'),
    path('member/', views.member_view, name='member'),
]