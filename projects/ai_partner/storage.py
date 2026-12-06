"""会话 JSON 存储；仅在保存时创建目录。"""
from datetime import datetime
import json
import os
from pathlib import Path
import re
from uuid import uuid4

DEFAULT_DIRECTORY = Path(__file__).resolve().parent / "data/sessions"


def generate_session_id() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + uuid4().hex[:8]


class SessionStore:
    def __init__(self, directory=DEFAULT_DIRECTORY):
        self.directory = Path(directory)

    def path_for(self, session_id):
        if not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", session_id):
            raise ValueError("无效的会话编号")
        return self.directory / (session_id + ".json")

    def list_ids(self):
        if not self.directory.exists():
            return []
        return sorted((p.stem for p in self.directory.glob("*.json")), reverse=True)

    @staticmethod
    def validate(data):
        if not isinstance(data, dict):
            raise ValueError("会话必须是 JSON 对象")
        for field in ("nick_name", "nature", "current_session"):
            if not isinstance(data.get(field), str):
                raise ValueError("会话字段缺失或类型错误")
        messages = data.get("messages")
        if not isinstance(messages, list) or any(
            not isinstance(m, dict) or m.get("role") not in ("user", "assistant") or not isinstance(m.get("content"), str)
            for m in messages
        ):
            raise ValueError("消息格式错误")
        return data

    def save(self, data):
        self.validate(data)
        path = self.path_for(data["current_session"])
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix("." + uuid4().hex + ".tmp")
        try:
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def load(self, session_id):
        data = self.validate(json.loads(self.path_for(session_id).read_text(encoding="utf-8")))
        if data["current_session"] != session_id:
            raise ValueError("会话编号不匹配")
        return data

    def delete(self, session_id):
        self.path_for(session_id).unlink(missing_ok=True)
