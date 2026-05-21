from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import os

app = FastAPI()

# Разрешаем вашему сайту на GitHub Pages обращаться к этому серверу
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Для тестов открываем всем. Потом заменим на "https://anitikin.github.io"
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Формат данных, которые будут приходить с сайта
class UserRequest(BaseModel):
    question: str
    context_text: str

@app.post("/ask")
def ask_ai(req: UserRequest):
    # Сервер сам возьмет ключи из безопасного хранилища Render
    yandex_api_key = os.getenv("YANDEX_API_KEY")
    folder_id = os.getenv("YANDEX_FOLDER_ID")
    
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    headers = {
        "Authorization": f"Api-Key {yandex_api_key}",
        "x-folder-id": folder_id
    }
    
    # Инструкция для нейросети
    prompt = f"Ты умный помощник на сайте NetGhost. Ответь на вопрос пользователя, опираясь ТОЛЬКО на предоставленный текст страницы. Если ответа в тексте нет, так и скажи.\n\nТекст страницы:\n{req.context_text}\n\nВопрос: {req.question}"
    
    data = {
        "modelUri": f"gpt://{folder_id}/yandexgpt-lite",
        "completionOptions": {
            "stream": False,
            "temperature": 0.3, 
            "maxTokens": 1000
        },
        "messages": [
            {"role": "user", "text": prompt}
        ]
    }
    
    response = requests.post(url, headers=headers, json=data)
    result = response.json()
    
    try:
        answer = result['result']['alternatives'][0]['message']['text']
        return {"answer": answer}
    except KeyError:
        return {"answer": "Ошибка при обращении к нейросети или неверный API-ключ."}
