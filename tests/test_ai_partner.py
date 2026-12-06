import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from projects.ai_partner.storage import SessionStore, generate_session_id
from projects.ai_partner.chat import stream_reply, build_messages


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store=SessionStore(Path(self.temp.name)/"sessions")
        self.data={"current_session":generate_session_id(), "nick_name":"示例助手", "nature":"简洁", "messages":[{"role":"user","content":"测试"}]}

    def test_roundtrip_and_delete(self):
        self.assertEqual(self.store.list_ids(), [])
        self.store.save(self.data)
        sid=self.data["current_session"]
        self.assertEqual(self.store.load(sid), self.data)
        self.assertEqual(self.store.list_ids(), [sid])
        self.store.delete(sid)
        self.assertEqual(self.store.list_ids(), [])

    def test_unique_session_ids(self):
        self.assertEqual(len({generate_session_id() for _ in range(100)}), 100)

    def test_rejects_path_traversal(self):
        for sid in ["../outside", "a/b", "", "a.b"]:
            with self.subTest(sid=sid), self.assertRaises(ValueError):
                self.store.load(sid)

    def test_rejects_corrupt_and_invalid_messages(self):
        self.store.save(self.data)
        path=self.store.path_for(self.data["current_session"])
        path.write_text("{", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.store.load(self.data["current_session"])
        self.data["messages"]=[{"role":"system","content":"bad"}]
        with self.assertRaises(ValueError):
            self.store.save(self.data)

    def test_rejects_mismatched_id(self):
        self.store.save(self.data)
        other=generate_session_id()
        self.store.path_for(other).write_text(json.dumps(self.data), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.store.load(other)


class ChatTests(unittest.TestCase):
    def test_message_construction_does_not_mutate_history(self):
        history=[{"role":"user","content":"hello"}]
        self.assertEqual(len(build_messages(history,"示例助手","简洁")),2)
        self.assertEqual(len(history),1)

    def test_empty_key_and_model(self):
        for key,model in [("", "demo"),("test", "")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                list(stream_reply([],"助手","简洁",model,key,"https://example.test"))

    def test_stream_skips_empty_choices_and_role_chunks(self):
        from contextlib import nullcontext
        chunks=[SimpleNamespace(choices=[]), SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=None))]), SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="正文"))])]
        captured={}
        def create(**kwargs):
            captured.update(kwargs)
            return nullcontext(iter(chunks))
        client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        result=list(stream_reply([],"助手","简洁","demo","test","https://example.test",client_factory=lambda **kwargs:nullcontext(client)))
        self.assertEqual(result,["正文"])
        self.assertTrue(captured["stream"])


class StreamlitTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env=patch.dict(os.environ,{"AI_PARTNER_SESSION_DIR":self.temp.name,"DEEPSEEK_API_KEY":""})
        self.env.start()
        self.addCleanup(self.env.stop)

    def app(self):
        from streamlit.testing.v1 import AppTest
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"projects/ai_partner/app.py"), default_timeout=15)
        return app.run()

    def test_loads_without_key_and_creates_new_empty_session(self):
        app=self.app()
        self.assertEqual(len(app.exception),0)
        self.assertTrue(app.chat_input[0].disabled)
        before=app.session_state.current_session
        app.button(key="new_session").click().run()
        self.assertNotEqual(app.session_state.current_session,before)

    def test_chat_save_load_and_delete(self):
        os.environ["DEEPSEEK_API_KEY"]="test-only-not-real"
        with patch("projects.ai_partner.chat.stream_reply",return_value=iter(["你好", "世界"])):
            app=self.app()
            app.chat_input[0].set_value("测试消息").run()
        self.assertEqual(len(app.exception),0)
        sid=app.session_state.current_session
        self.assertEqual(app.session_state.messages[-1]["content"],"你好世界")
        self.assertEqual(len(list(Path(self.temp.name).glob("*.json"))),1)
        app.button(key="new_session").click().run()
        app.button(key="load_"+sid).click().run()
        self.assertEqual(app.session_state.current_session,sid)
        app.button(key="delete_"+sid).click().run()
        self.assertEqual(app.session_state.messages,[])
        self.assertFalse(list(Path(self.temp.name).glob("*.json")))
        self.assertEqual(len(app.exception),0)

    def test_failed_request_leaves_history_unchanged(self):
        os.environ["DEEPSEEK_API_KEY"]="test-only-not-real"
        with patch("projects.ai_partner.chat.stream_reply",side_effect=ValueError("模拟失败")):
            app=self.app()
            app.chat_input[0].set_value("重试消息").run()
        self.assertEqual(len(app.exception),0)
        self.assertEqual(app.session_state.messages,[])
        self.assertEqual(app.session_state.retry_text,"重试消息")
        self.assertFalse(list(Path(self.temp.name).glob("*.json")))
