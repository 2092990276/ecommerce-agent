from fastapi import FastAPI
from pydantic import BaseModel
from agent import SmartAssistant

app = FastAPI()

# 启动服务时，初始化一次助手
assistant = SmartAssistant()

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"

@app.post("/chat")
def chat(req: ChatRequest):
    # 调用chat 方法
    reply = assistant.chat(req.message,session_id=req.session_id)
    return {"reply": reply}