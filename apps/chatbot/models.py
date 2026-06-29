from django.db import models
from reciclac4.core.models import Usuario

# El modelo ChatLog sirve para guardar un historial de todas las preguntas que hacen los usuarios
# y las respuestas que les da la Inteligencia Artificial. Esto nos sirve para:
# 1. Analizar qué preguntan más seguido los usuarios.
# 2. Corregir respuestas erróneas o mejorar la base de conocimiento.
# 3. Guardar el historial de chat si a futuro queremos cargarlo en la interfaz.
class ChatLog(models.Model):
    # Relación con el modelo Usuario. Si el usuario no ha iniciado sesión (visitante), 
    # este campo será nulo (null=True). Si el usuario es residente, se asocia su ID.
    usuario = models.ForeignKey(
        Usuario, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='chats'
    )
    # Guarda el mensaje exacto que escribió el usuario.
    mensaje_usuario = models.TextField()
    # Guarda la respuesta en texto que la Inteligencia Artificial generó.
    respuesta_bot = models.TextField()
    # Indica si la conversación fue hecha con sesión iniciada.
    es_residente = models.BooleanField(default=False)
    # Guarda la fecha y hora exacta en la que se realizó la interacción de forma automática.
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Nombre de la tabla en la base de datos MySQL
        db_table = 'chatbot_log'
        # Indica a Django que maneje la creación y modificaciones de esta tabla
        managed = True
        # Ordena los registros por fecha, mostrando los más recientes primero
        ordering = ['-fecha']

    def __str__(self):
        usuario_str = self.usuario.nombre if self.usuario else "Visitante"
        return f"Chat de {usuario_str} - {self.fecha.strftime('%Y-%m-%d %H:%M:%S')}"
