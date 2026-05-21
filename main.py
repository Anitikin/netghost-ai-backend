from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import requests
import os
import glob

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class UserRequest(BaseModel):
    question: str

def get_relevant_content(query):
    # Указываем путь к папке allNPA внутри docs
    path = "docs/allNPA/**/*.md" 
    files = glob.glob(path, recursive=True)
    
    context = ""
    query_words = query.lower().split()
    
    for file in files:
        with open(file, 'r', encoding='utf-8') as f:
            text = f.read()
            # Если хоть одно слово из запроса есть в файле
            if any(word in text.lower() for word in query_words):
                context += f"\n--- Документ: {os.path.basename(file)} ---\n{text}\n"
    return context if context else "Информации не найдено."

@app.post("/ask")
def ask_ai(req: UserRequest):
    yandex_api_key = os.getenv("YANDEX_API_KEY")
    folder_id = os.getenv("YANDEX_FOLDER_ID")
    
    # 1. Поиск в файлах
    relevant_context = get_relevant_content(req.question)
    
    # 2. Формируем запрос к Яндексу
    url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
    headers = {"Authorization": f"Api-Key {yandex_api_key}", "x-folder-id": folder_id}
    
    prompt = f"""Ты — юридический помощник сайта NetGhost. 
    Используй ТОЛЬКО контекст ниже, чтобы ответить. Если ответа нет, скажи, что информации нет.
    
    КОНТЕКСТ:
    {relevant_context}
    
    ВОПРОС:
    {req.question}"""
    
    data = {
        "modelUri": f"gpt://{folder_id}/yandexgpt-lite",
        "messages": [{"role": "user", "text": prompt}]
    }
    
    response = requests.post(url, headers=headers, json=data)
    result = response.json()
    
    try:
        answer = result['result']['alternatives'][0]['message']['text']
        return {"answer": answer}
    except:
        return {"answer": "Ошибка обращения к нейросети."}
