"""启动：python -m streamlit run projects/ai_partner/app.py"""
import os
from pathlib import Path
import sys

# 支持从任意工作目录用绝对路径启动此入口。
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import streamlit as st
from openai import OpenAIError
from projects.ai_partner.chat import stream_reply
from projects.ai_partner.storage import SessionStore, generate_session_id

st.set_page_config(page_title="AI Partner", page_icon="🤖", layout="wide")
store = SessionStore(os.getenv("AI_PARTNER_SESSION_DIR") or Path(__file__).resolve().parent / "data/sessions")


def fresh_session():
    st.session_state.pop("retry_text", None)
    st.session_state.messages = []
    st.session_state.current_session = generate_session_id()


def current_data():
    return {key: st.session_state[key] for key in ("nick_name", "nature", "current_session", "messages")}


def persist():
    try:
        store.save(current_data())
        return True
    except (OSError, ValueError):
        st.error("会话未能保存，请检查存储目录。")
        return False


if "messages" not in st.session_state:
    fresh_session()
if "nick_name" not in st.session_state:
    st.session_state.nick_name = "示例助手"
if "nature" not in st.session_state:
    st.session_state.nature = "友好、简洁"

with st.sidebar:
    st.subheader("会话管理")
    if st.button("新建会话", key="new_session"):
        if not st.session_state.messages or persist():
            fresh_session()
            st.rerun()
    try:
        session_ids = store.list_ids()
    except OSError:
        st.error("无法读取会话目录。")
        session_ids = []
    for session_id in session_ids:
        left, right = st.columns([4, 1])
        if left.button(session_id, key="load_" + session_id):
            try:
                data = store.load(session_id)
                # 切换前保存原会话，避免昵称等配置丢失。
                if not st.session_state.messages or persist():
                    st.session_state.update(data)
                    st.rerun()
            except (OSError, ValueError, UnicodeError):
                st.error("无法加载该会话：文件缺失、损坏或格式不匹配。")
        if right.button("删除", key="delete_" + session_id):
            try:
                store.delete(session_id)
                if session_id == st.session_state.current_session:
                    fresh_session()
                st.rerun()
            except (OSError, ValueError):
                st.error("删除失败，请检查文件权限。")
    st.subheader("助手设置")
    st.text_input("昵称", key="nick_name", max_chars=50)
    st.text_input("回复风格", key="nature", max_chars=200)
    model = st.text_input("模型名称", value=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"))
    st.caption("模型名称请以服务商账号实际支持的型号为准。")

st.title("AI Partner")
st.caption("多轮聊天练习：支持流式回复和本地会话保存。")
api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
if not api_key:
    st.info("请先设置 DEEPSEEK_API_KEY 环境变量，再启动应用进行对话。")
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

prompt = st.chat_input("请输入消息", disabled=not api_key)
if prompt:
    candidate = [*st.session_state.messages, {"role": "user", "content": prompt}]
    st.chat_message("user").write(prompt)
    try:
        with st.chat_message("assistant"):
            reply = st.write_stream(stream_reply(
                candidate, st.session_state.nick_name, st.session_state.nature,
                model, api_key, os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            ))
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("模型没有返回正文")
    except (OpenAIError, ValueError):
        st.error("本次回复失败。请检查网络、模型名称及 API 配置后重新发送。")
        st.session_state.retry_text = prompt
    else:
        # 只有完整生成后才将一轮消息写入历史，失败不留下半条回复。
        st.session_state.messages = [*candidate, {"role": "assistant", "content": reply}]
        st.session_state.pop("retry_text", None)
        persist()
        st.rerun()
if st.session_state.get("retry_text"):
    st.caption("未发送成功的消息，复制后可重新发送：")
    st.code(st.session_state.retry_text, language=None)
