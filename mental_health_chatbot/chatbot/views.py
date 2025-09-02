from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import ChatLog, MoodLog
import google.generativeai as genai
import logging
from decouple import config


logger = logging.getLogger(__name__)
genai.configure(api_key="AIzaSyA0BtAFiqDlWYE3TUz3w9Y8Cg9gDllA7b4")

RESOURCES = {
    "anxiety": "Try deep breathing: Inhale for 4 seconds, hold for 4, exhale for 4. Call 1-800-662-HELP.",
    "sadness": "It’s okay to feel this way. Visit https://www.mentalhealth.gov/. Want to talk?",
    "stress": "Name 5 things you can see around you. More help: https://www.nimh.nih.gov/."
}

EMPATHY_TEMPLATE = """
You are TheraBot, a warm, empathetic, non-judgmental AI mental health therapist. 
Support the user, ask gentle follow-ups, and suggest resources when appropriate.
Conversation history:
{history}
New User Message: {message}
Respond as TheraBot:
"""

def get_bot_response(user_message):
    user_message = user_message.strip()
    chat_history = ChatLog.objects.order_by('-timestamp')[:10]
    history_prompt = "\n".join([f"User: {chat.user_message}\nTheraBot: {chat.bot_response}" for chat in reversed(chat_history)])
    mood = detect_mood(user_message.lower())
    full_prompt = EMPATHY_TEMPLATE.format(history=history_prompt, message=user_message)

    bot_response = "I’m here for you. Can you tell me more about how you’re feeling?"
    try:
        model = genai.GenerativeModel("gemini-1.5-pro-latest")
        response = model.generate_content(full_prompt)
        bot_response = response.text.strip() if response and response.text else bot_response
    except Exception as e:
        logger.error(f"Google AI Error: {str(e)}")
        bot_response = f"I’m sorry, I’m having trouble connecting to my AI resources right now ({str(e)}). But I’m still here to support you."

    if mood in RESOURCES:
        bot_response += f"\n\n{RESOURCES[mood]}"
    return bot_response

def detect_mood(message):
    if any(word in message for word in ["anxious", "nervous", "worried"]):
        return "anxiety"
    elif any(word in message for word in ["sad", "down", "depressed"]):
        return "sadness"
    elif any(word in message for word in ["stressed", "overwhelmed"]):
        return "stress"
    return None

@csrf_exempt
def chat(request):
    if request.method == 'POST':
        user_message = request.POST.get('message', '').strip()
        if not user_message:
            return JsonResponse({'error': 'Empty message'}, status=400)
        bot_response = get_bot_response(user_message)
        ChatLog.objects.create(user_message=user_message, bot_response=bot_response)
        mood = detect_mood(user_message.lower())
        if mood:
            MoodLog.objects.create(mood=mood)
        return JsonResponse({'response': bot_response})
    return render(request, 'chatbot/chat.html')

@csrf_exempt
def log_mood(request):
    if request.method == 'POST':
        mood = request.POST.get('mood', '').strip()
        if mood:
            MoodLog.objects.create(mood=mood)
            return JsonResponse({'message': 'Mood logged successfully'})
        return JsonResponse({'error': 'No mood provided'}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=400)

@csrf_exempt
def get_chat_history(request):
    if request.method == 'GET':
        history = ChatLog.objects.order_by('-timestamp')[:20]
        history_data = [{"user_message": chat.user_message, "bot_response": chat.bot_response} for chat in history]
        return JsonResponse({"history": history_data})
    return JsonResponse({'error': 'Invalid method'}, status=400)