import logging
import asyncio
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
import google.generativeai as genai

# Importamos la configuración y la función de stock
from config import TELEGRAM_TOKEN, GEMINI_API_KEY
from actions.medicine_stock import gestionar_sondas

# 1. Configuración de Gemini
genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel(
    model_name='models/gemini-flash-latest', 
    tools=[gestionar_sondas]
)

# --- DICCIONARIO PARA LA MEMORIA ---
# Aquí guardaremos los chats de cada usuario
historiales = {}

# 2. Configuración de Logs
logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)

# 3. Función principal de respuesta
async def responder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_text = update.message.text
    
    # Si es la primera vez que habla este usuario, le creamos un historial
    if user_id not in historiales:
        # El historial empieza con la personalidad de Astrana
        # --- NUEVAS REGLAS DE VALIDACIÓN Y CONFIRMACIÓN ---
        prompt_sistema = (
            "Sos Astrana, la asistente personal de Joaco. Tu prioridad es la precisión de los datos. "
            "PROTOCOLO DE ACCIÓN:"
            "1. VALIDACIÓN: Solo aceptá cantidades lógicas (máximo 100 cajas o 500 unidades). "
            "Si la cantidad es mayor o negativa, detené el proceso y avisale a Joaco."
            
            "2. ACLARACIÓN: Si falta el tipo (cajas/unidades), pedilo antes de seguir."
            
            "3. CONFIRMACIÓN OBLIGATORIA: ¡IMPORTANTE! Nunca uses la función 'gestionar_sondas' de inmediato. "
            "Primero respondé con un resumen: 'Entendido Joaco, voy a [cargar/descargar] [cantidad] [tipo]. ¿Confirmás el movimiento?'"
            
            "4. EJECUCIÓN: Solo cuando Joaco responda 'Sí', 'Confirmado', 'Dale' o similar, procedé a usar la función."
            
            "RECUERDA: 'cajas' = Obra Social | 'unidades' = Seguridad."
        )
        # Iniciamos el chat en Gemini con las instrucciones y la función
        historiales[user_id] = model.start_chat(
            history=[
                {"role": "user", "parts": [prompt_sistema]},
                {"role": "model", "parts": ["Entendido, Joaco. Soy Astrana y estoy lista para ayudarte."]}
            ],
            enable_automatic_function_calling=True
        )

    chat_sesion = historiales[user_id]

    try:
        # Enviamos el mensaje al chat que ya tiene memoria
        response = await asyncio.to_thread(chat_sesion.send_message, user_text)
        
        await update.message.reply_text(response.text)
        print(f"✅ Respuesta enviada a Joaco con memoria activa")
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        await update.message.reply_text("Hubo un pequeño error en mi memoria, ¿podés repetir?")

if __name__ == '__main__':
    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    handler = MessageHandler(filters.TEXT & (~filters.COMMAND), responder)
    application.add_handler(handler)
    
    print("🚀 Astrana con Memoria Activa iniciando...")
    application.run_polling()