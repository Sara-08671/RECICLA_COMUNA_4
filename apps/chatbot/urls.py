from django.urls import path
from . import views

# Las URLs de la aplicación chatbot definen los endpoints (rutas) de nuestra API de conversación.
# Al llamar a '/chatbot/api/chat/' desde JavaScript (fetch), se ejecutará la función 'chatbot_api' de views.py.
urlpatterns = [
    path('api/chat/', views.chatbot_api, name='chatbot_api'),
]
