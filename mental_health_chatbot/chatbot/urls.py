from django.urls import path
from . import views

urlpatterns = [
    path('log_mood/', views.log_mood, name='log_mood'),
    path('chat/', views.chat, name='chat'),
]