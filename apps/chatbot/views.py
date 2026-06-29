import os
import json
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from reciclac4.core.models import Usuario, Jornada
from .models import ChatLog

# Explicación del funcionamiento a nivel de programación:
# 1. El usuario envía una pregunta mediante una solicitud POST (AJAX/Fetch) desde JavaScript.
# 2. Esta vista 'chatbot_api' recibe el mensaje y valida el estado de la sesión de Django.
# 3. Dependiendo de si la sesión tiene un 'usuario_id' activo, determinamos si es Visitante o Residente.
# 4. Si es Residente, hacemos consultas a la base de datos MySQL (con Django ORM) para obtener su puntaje
#    y las próximas jornadas de reciclaje, y con esto armamos el contexto.
# 5. Enviamos este contexto junto con la pregunta del usuario a la API de OpenAI (GPT) usando la librería 'requests'.
# 6. Al recibir la respuesta de OpenAI, la guardamos en la base de datos en la tabla 'chatbot_log' y la enviamos al frontend.

@csrf_exempt  # Permite recibir solicitudes POST de forma asíncrona sin problemas de tokens CSRF en la API
def chatbot_api(request):
    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido. Utilizar POST."}, status=405)

    try:
        # 1. Leer los datos en formato JSON que vienen en el cuerpo de la solicitud
        data = json.loads(request.body)
        mensaje_usuario = data.get("mensaje", "").strip()

        if not mensaje_usuario:
            return JsonResponse({"error": "El mensaje no puede estar vacío."}, status=400)

        # 2. Obtener la sesión actual del usuario para identificar si está autenticado
        usuario_id = request.session.get("usuario_id")
        usuario = None
        es_residente = False
        nombre_usuario = "Visitante"
        puntos_usuario = 0
        contexto_adicional = ""

        if usuario_id:
            # Si hay un ID de usuario en la sesión, consultamos sus datos en la BD
            usuario = Usuario.objects.filter(id_usuario=usuario_id).first()
            if usuario:
                es_residente = True
                nombre_usuario = f"{usuario.nombre} {usuario.apellido}"
                puntos_usuario = usuario.puntaje_total

        # 3. Consultar información relevante de la base de datos
        # Buscamos las próximas 3 jornadas de reciclaje que estén activas, ordenadas por fecha más cercana
        jornadas_db = Jornada.objects.filter(
            estado__in=['pendiente', 'activa', 'en_curso']
        ).order_by('fecha')[:3]

        info_jornadas = []
        for j in jornadas_db:
            fecha_str = j.fecha.strftime('%d/%m/%Y') if j.fecha else "Sin fecha"
            hora_str = j.hora.strftime('%H:%M') if j.hora else "Sin hora"
            info_jornadas.append(
                f"- '{j.titulo}' el {fecha_str} a las {hora_str} en {j.direccion}, barrio {j.barrio}. Materiales: {j.tipo_material}. Cupos disponibles: {j.cupo_maximo or 'Ilimitado'}."
            )
        
        jornadas_texto = "\n".join(info_jornadas) if info_jornadas else "No hay jornadas programadas actualmente."

        # 4. Construir la base de conocimientos pública de la plataforma ReciclaC4
        faq_plataforma = """
        INFORMACIÓN GENERAL DE RECICLAC4:
        - ¿Qué es ReciclaC4?: Es un proyecto y plataforma web de reciclaje comunitario en la Comuna 4. Permite a los vecinos participar en jornadas de reciclaje, acumular puntos y canjearlos por recompensas ecológicas.
        - ¿Cómo funciona?: Los residentes se registran, asisten a jornadas de reciclaje donde entregan materiales limpios y secos, reciben puntos de los organizadores y canjean esos puntos por premios.
        - ¿Qué son las jornadas de reciclaje?: Eventos comunitarios organizados para recolectar residuos aprovechables. Puedes ver las jornadas disponibles y registrarte.
        - ¿Cómo registrarse?: Haciendo clic en 'Registrarse' en la página de inicio o login. Puedes registrarte como Residente (activo de inmediato) o como Organizador (requiere aprobación).
        - ¿Qué beneficios tiene?: Ayuda al medio ambiente, limpia la comunidad y permite obtener recompensas como plantas, abonos, bolsas ecológicas y más.
        - Educación ambiental: Separar residuos en orgánicos (comida), aprovechables (plástico, cartón, papel, metal, vidrio) y no aprovechables (papel sucio, servilletas). Los materiales deben entregarse limpios y secos.
        - Foro: Espacio para compartir publicaciones sobre el cuidado ambiental, interactuar con otros vecinos, dar ideas de reciclaje, comentar y reaccionar.
        """

        # 5. Definir las reglas del sistema (System Prompt) dependiendo del tipo de usuario
        if es_residente:
            system_prompt = f"""
            Eres ReciclaBot, el asistente inteligente oficial de la plataforma de reciclaje comunitario ReciclaC4.
            El usuario con el que estás hablando es un RESIDENTE registrado en la plataforma.
            
            Información del Residente actual:
            - Nombre: {nombre_usuario}
            - Puntos acumulados: {puntos_usuario} puntos.
            
            Próximas jornadas disponibles en la base de datos:
            {jornadas_texto}

            Instrucciones para tus respuestas:
            1. Saluda amablemente a {nombre_usuario} si es el inicio de la conversación.
            2. Si pregunta por sus puntos o su cuenta, dile que actualmente tiene {puntos_usuario} puntos y anímalo a seguir reciclando.
            3. Si pregunta cuándo hay jornadas o dónde llevar materiales, usa la lista de jornadas de arriba para responder con los datos reales.
            4. Si pregunta cómo participar o registrarse en una jornada, indícale que debe ir a la sección 'Jornadas' en su panel de residente y hacer clic en 'Inscribirse'.
            5. Si pregunta sobre el foro, indícales que pueden crear una publicación en su sección 'Publicar en el Foro' completando el título y contenido.
            6. Sé conciso, amigable, usa emojis relacionados con el medio ambiente (🌱, ♻️, 📦, 📅) y responde siempre en español.
            """
        else:
            system_prompt = f"""
            Eres ReciclaBot, el asistente inteligente oficial de la plataforma de reciclaje comunitario ReciclaC4.
            El usuario con el que estás hablando es un VISITANTE (sin iniciar sesión / sin cuenta).

            Base de conocimientos disponible:
            {faq_plataforma}

            Próximas jornadas generales (para información informativa únicamente):
            {jornadas_texto}

            Instrucciones de seguridad y respuestas para VISITANTES:
            1. Dado que es un visitante, NO tiene acceso a datos personales, puntos, ni puede inscribirse a jornadas o comentar en el foro.
            2. Si te pregunta sobre cuántos puntos tiene, su cuenta, o cómo inscribirse a una jornada o comentar en el foro, respóndele amablemente que debe crear una cuenta e iniciar sesión en ReciclaC4 para disfrutar de estas funciones.
            3. Explícale los beneficios de registrarse (acumular puntos, canjear premios ecológicos, participar activamente).
            4. Utiliza la base de conocimientos sobre ReciclaC4 y educación ambiental para responder preguntas generales de reciclaje.
            5. Sé conciso, amigable, usa emojis (🌱, ♻️, 📅) y responde siempre en español.
            """

        # 6. Conexión con la API de OpenAI
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            # Fallback en caso de que no esté la API key en el .env, para que no se caiga la app.
            respuesta_fallback = (
                "¡Hola! Soy ReciclaBot. Actualmente el servicio de Inteligencia Artificial "
                "no está completamente configurado (falta la clave API de OpenAI en el servidor). "
                "Sin embargo, te comento de forma general: "
                "Si eres residente puedes ver tus puntos en tu perfil y registrarte en jornadas de reciclaje. "
                "Si eres visitante, ¡te invitamos a registrarte para ganar puntos y canjear premios ecológicos! 🌱"
            )
            
            # Guardamos el log igualmente en la BD
            ChatLog.objects.create(
                usuario=usuario,
                mensaje_usuario=mensaje_usuario,
                respuesta_bot=respuesta_fallback,
                es_residente=es_residente
            )
            return JsonResponse({"respuesta": respuesta_fallback})

        # Encabezados y cuerpo de la petición HTTP hacia OpenAI
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        
        payload = {
            "model": "gpt-4o-mini",  # Modelo rápido, inteligente y económico
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": mensaje_usuario}
            ],
            "max_tokens": 300,
            "temperature": 0.7
        }

        # Realizar la llamada HTTP POST a OpenAI
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=10  # Tiempo límite de espera de 10 segundos
        )

        if response.status_code == 200:
            response_json = response.json()
            respuesta_bot = response_json["choices"][0]["message"]["content"].strip()
        else:
            # Si OpenAI responde con error (por ejemplo, API key inválida o límite de cuota)
            print(f"Error OpenAI API: {response.status_code} - {response.text}")
            respuesta_bot = (
                "Lo siento, en este momento tengo dificultades técnicas para procesar tu pregunta. "
                "Por favor, intenta nuevamente en unos momentos. 🌱"
            )

        # 7. Guardar el registro en la base de datos (ChatLog)
        ChatLog.objects.create(
            usuario=usuario,
            mensaje_usuario=mensaje_usuario,
            respuesta_bot=respuesta_bot,
            es_residente=es_residente
        )

        # 8. Retornar la respuesta en formato JSON al frontend
        return JsonResponse({"respuesta": respuesta_bot})

    except json.JSONDecodeError:
        return JsonResponse({"error": "Formato JSON inválido."}, status=400)
    except Exception as e:
        print(f"Excepción en chatbot_api: {str(e)}")
        return JsonResponse({"error": "Ocurrió un error interno en el servidor."}, status=500)
