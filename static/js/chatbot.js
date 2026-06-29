/**
 * ARCHIVO JAVASCRIPT DEL CHATBOT RECICLAC4
 * 
 * Explicación para estudiantes de programación:
 * - Este script maneja la interactividad del widget de chat en el navegador.
 * - Captura los clics del usuario para abrir o cerrar la ventana de chat.
 * - Escucha cuando el usuario presiona "Enter" o hace clic en el botón de enviar.
 * - Utiliza "Fetch API" para enviar la pregunta al servidor de Django de forma asíncrona (sin recargar la página).
 * - Muestra una animación de "escribiendo..." mientras espera la respuesta de la Inteligencia Artificial.
 * - Añade dinámicamente burbujas de texto al HTML con los mensajes.
 */

document.addEventListener("DOMContentLoaded", function () {
    // 1. Obtener referencias a los elementos del DOM (HTML)
    const chatToggleBtn = document.getElementById("chatbot-toggle-btn");
    const chatCloseBtn = document.getElementById("chatbot-close-btn");
    const chatWindow = document.getElementById("chatbot-window");
    const chatMessages = document.getElementById("chatbot-messages");
    const chatInput = document.getElementById("chatbot-input");
    const chatSendBtn = document.getElementById("chatbot-send-btn");
    const typingIndicator = document.getElementById("chatbot-typing");
    const chatBadge = document.getElementById("chatbot-badge");
    const suggestionChips = document.querySelectorAll(".chatbot-chip");

    // 2. Evento para abrir y cerrar el chat con el botón flotante
    chatToggleBtn.addEventListener("click", function () {
        const isOpen = chatWindow.classList.toggle("active");
        
        // Si abrimos la ventana, eliminamos el globo rojo de notificación y enfocamos el input
        if (isOpen) {
            chatBadge.classList.add("chatbot-hidden");
            setTimeout(() => chatInput.focus(), 300);
            scrollChatToBottom();
        }
    });

    // 3. Evento para cerrar el chat con el botón de la equis (X)
    chatCloseBtn.addEventListener("click", function () {
        chatWindow.classList.remove("active");
    });

    // 4. Evento para enviar mensaje al presionar el botón de enviar
    chatSendBtn.addEventListener("click", handleUserMessageSend);

    // 5. Evento para enviar mensaje al presionar la tecla "Enter" dentro del input
    chatInput.addEventListener("keypress", function (e) {
        if (e.key === "Enter") {
            handleUserMessageSend();
        }
    });

    // 6. Evento para las sugerencias (chips). Al hacerles clic se envía su pregunta de inmediato
    suggestionChips.forEach(chip => {
        chip.addEventListener("click", function () {
            const questionText = this.getAttribute("data-question");
            if (questionText) {
                sendQuestionToServer(questionText);
            }
        });
    });

    /**
     * Función principal para capturar el mensaje del input y procesarlo
     */
    function handleUserMessageSend() {
        const messageText = chatInput.value.trim();
        if (!messageText) return; // Si está vacío, no hacer nada

        // Limpiar el campo de texto de entrada
        chatInput.value = "";

        // Enviar la pregunta al servidor
        sendQuestionToServer(messageText);
    }

    /**
     * Envía una pregunta en formato de texto a la API de Django y renderiza la respuesta
     */
    function sendQuestionToServer(text) {
        // 1. Mostrar la burbuja con el mensaje del usuario en la pantalla
        appendMessage(text, "user");
        scrollChatToBottom();

        // 2. Mostrar indicador de que el bot está "escribiendo..."
        typingIndicator.classList.remove("chatbot-hidden");
        scrollChatToBottom();

        // 3. Realizar la solicitud HTTP POST de forma asíncrona a la API de Django
        // Usamos la URL '/chatbot/api/chat/' que configuramos en urls.py
        fetch("/chatbot/api/chat/", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                // Dado que usamos @csrf_exempt en views.py de Django, no es obligatorio enviar X-CSRFToken.
                // Sin embargo, es buena práctica agregarlo si se habilita la seguridad CSRF en la API.
            },
            body: JSON.stringify({ mensaje: text })
        })
        .then(response => {
            if (!response.ok) {
                throw new Error("Error en la respuesta del servidor");
            }
            return response.json();
        })
        .then(data => {
            // Ocultar el indicador de escribiendo
            typingIndicator.classList.add("chatbot-hidden");

            // Renderizar la respuesta devuelta por la Inteligencia Artificial
            if (data.respuesta) {
                appendMessage(data.respuesta, "bot");
            } else if (data.error) {
                appendMessage("Ocurrió un error: " + data.error, "bot");
            }
            scrollChatToBottom();
        })
        .catch(error => {
            // Manejar errores de conexión o servidor
            console.error("Error al consultar el chatbot:", error);
            typingIndicator.classList.add("chatbot-hidden");
            appendMessage("Lo siento, en este momento tengo problemas para conectarme al servidor. 🌱", "bot");
            scrollChatToBottom();
        });
    }

    /**
     * Crea un elemento HTML (burbuja de mensaje) y lo añade a la ventana de conversación
     */
    function appendMessage(text, sender) {
        // Crear el contenedor del mensaje
        const messageContainer = document.createElement("div");
        messageContainer.classList.add("chatbot-message", sender);

        // Crear el globo de texto
        const messageContent = document.createElement("div");
        messageContent.classList.add("chatbot-message-content");
        
        // Reemplazar saltos de línea (\n) con etiquetas <br> para formatear la respuesta
        // e interpretar HTML básico (como <strong> para negritas)
        messageContent.innerHTML = text.replace(/\n/g, "<br>");

        // Ensamblar y agregar al historial de mensajes
        messageContainer.appendChild(messageContent);
        chatMessages.appendChild(messageContainer);
    }

    /**
     * Hace scroll automático hacia abajo en el contenedor de mensajes
     * para mostrar siempre la última interacción.
     */
    function scrollChatToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }
});
