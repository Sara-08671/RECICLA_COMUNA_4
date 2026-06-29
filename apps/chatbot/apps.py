from django.apps import AppConfig

# La clase ChatbotConfig define la configuración de la aplicación de Chatbot en Django.
# Registra el nombre interno 'apps.chatbot' para que Django pueda identificarla y cargarla.
class ChatbotConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.chatbot'
