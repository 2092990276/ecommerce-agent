import streamlit as st
import requests

# 设置页面标题和样式
st.set_page_config(page_title="电商售后智能助手", page_icon="🤖")
st.title("🤖 电商售后智能助手")
st.caption("基于 LangChain + FastAPI + MySQL 构建")

# FastAPI 服务地址
API_URL = "http://127.0.0.1:8000/chat"

# 初始化 Session State (用于保存聊天记录和用户ID)
if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    # 每次刷新页面生成一个新的 user_xxx
    import uuid

    st.session_state.session_id = f"user_{uuid.uuid4().hex[:6]}"

# 展示历史聊天记录
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 聊天输入框
if prompt := st.chat_input("请问有什么可以帮您？(例如：帮我查一下 ORD-123 的状态)"):

    # 1. 显示用户输入
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # 2. 调用 FastAPI 接口
    with st.chat_message("assistant"):
        with st.spinner("思考中..."):
            try:
                # 发送请求
                response = requests.post(
                    API_URL,
                    json={
                        "message": prompt,
                        "session_id": st.session_state.session_id
                    },
                    timeout=30
                )

                if response.status_code == 200:
                    reply = response.json().get("reply", "抱歉，我遇到了一点问题。")
                else:
                    reply = f"❌ 接口报错，状态码：{response.status_code}"
            except Exception as e:
                reply = f"❌ 无法连接到后端服务，请确保 uvicorn 正在运行。错误：{e}"

            st.markdown(reply)

    # 3. 保存 AI 回复到前端记录
    st.session_state.messages.append({"role": "assistant", "content": reply})