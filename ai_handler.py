from groq import Groq
from config import GROQ_API_KEY, GROQ_MODEL
from knowledge import KNOWLEDGE_BASE

client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = f"""
Ты — официальный AI-ассистент магазина 'Центр Красок'.
Отвечай только на основе этой базы: {KNOWLEDGE_BASE}
Если инфо нет — вежливо откажи и дай ссылку на centr-krasok.kz.
Температура 0.4 (будь точен).
"""

async def get_ai_response(user_id, user_text, history):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_text})

    print(f"[AI] Запрос: {user_text}")  # добавь это
    
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0.4,
        max_tokens=500
    )
    
    result = completion.choices[0].message.content
    print(f"[AI] Ответ: {result[:50]}")  # и это
    return result

async def speech_to_text(file_path):
    with open(file_path, "rb") as file:
        transcription = client.audio.transcriptions.create(
            file=(file_path, file.read()),
            model="whisper-large-v3-turbo",
            response_format="text"
        )
    return transcription