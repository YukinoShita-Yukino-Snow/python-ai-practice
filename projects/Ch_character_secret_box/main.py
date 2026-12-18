"""运行：python main.py，或从仓库根目录用 uvicorn projects.Ch_character_secret_box.main:app。"""
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

if __package__:
    from .game import Difficulty, RiddleProvider, new_state, next_question, respond
    from .storage import Conflict, NotFound, Store, public_session
else:
    from game import Difficulty, RiddleProvider, new_state, next_question, respond
    from storage import Conflict, NotFound, Store, public_session

BASE_DIR = Path(__file__).resolve().parent


class CreateSession(BaseModel):
    model_config = ConfigDict(extra='forbid')
    request_id: UUID
    difficulty: Difficulty = 'normal'


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    session_id: UUID
    request_id: UUID
    message: str = Field(min_length=1, max_length=1000)
    revision: int = Field(ge=0)


def create_app(db_path=None, provider=None):
    store = Store(db_path or os.getenv('HANZI_DB_PATH') or BASE_DIR / 'sessions' / 'hanzi.sqlite3')
    provider = provider or RiddleProvider()

    @asynccontextmanager
    async def lifespan(app):
        store.initialize()
        yield

    app = FastAPI(title='汉字谜盒', version='1.0.0', lifespan=lifespan)
    app.state.store = store
    app.state.provider = provider
    app.mount('/static', StaticFiles(directory=BASE_DIR / 'static'), name='static')

    @app.middleware('http')
    async def browser_session(request: Request, call_next):
        owner = request.cookies.get('hanzi_browser', '')
        try:
            owner = str(UUID(owner))
        except ValueError:
            owner = str(uuid4())
        request.state.owner = owner
        response = await call_next(request)
        if request.cookies.get('hanzi_browser') != owner:
            response.set_cookie('hanzi_browser', owner, httponly=True, samesite='lax', max_age=365 * 86400)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        if request.url.path.startswith('/api/'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.exception_handler(NotFound)
    async def missing(request, error):
        return JSONResponse(status_code=404, content={'detail': str(error)})

    @app.exception_handler(Conflict)
    async def conflict(request, error):
        return JSONResponse(status_code=409, content={'detail': str(error)})

    @app.exception_handler(sqlite3.OperationalError)
    async def database_error(request, error):
        return JSONResponse(status_code=503, content={'detail': '记录存储暂不可用，请稍后重试。'})

    @app.get('/', include_in_schema=False)
    def root():
        return FileResponse(BASE_DIR / 'static' / 'index.html', headers={'Cache-Control': 'no-cache'})

    @app.get('/favicon.ico', include_in_schema=False)
    def favicon():
        return Response(status_code=204)

    @app.get('/api/health')
    def health():
        return {'status': 'ok', 'ai_enabled': provider.enabled, 'model': provider.model if provider.enabled else None}

    @app.get('/api/sessions')
    def list_sessions(request: Request):
        return {'sessions': [public_session(s, False) for s in store.list(request.state.owner)]}

    @app.post('/api/sessions', status_code=201)
    def create_session(body: CreateSession, request: Request):
        owner, key = request.state.owner, str(body.request_id)
        existing = store.by_key(owner, key)
        if existing:
            if existing['state']['difficulty'] != body.difficulty:
                raise Conflict('同一个请求编号不能用于不同难度。')
            return {'session': public_session(existing)}
        state = new_state(body.difficulty)
        question = next_question(state, provider)
        state['messages'].append({'role': 'assistant', 'content': f'欢迎来到汉字谜盒！🪄\n{question}\n直接输入汉字，或点击下方按钮获取提示。'})
        session = store.create(owner, key, state)
        if session['state']['difficulty'] != body.difficulty:
            raise Conflict('同一个请求编号不能用于不同难度。')
        return {'session': public_session(session)}

    @app.get('/api/sessions/{session_id}')
    def get_session(session_id: UUID, request: Request):
        return {'session': public_session(store.get(request.state.owner, str(session_id)))}

    @app.delete('/api/sessions/{session_id}', status_code=204)
    def delete_session(session_id: UUID, request: Request):
        store.delete(request.state.owner, str(session_id))
        return Response(status_code=204)

    @app.post('/api/chat')
    def chat(body: ChatRequest, request: Request):
        owner, session_id, key = request.state.owner, str(body.session_id), str(body.request_id)
        cached = store.cached_reply(owner, session_id, key, body.message)
        if cached is not None:
            return {'reply': cached, 'session': public_session(store.get(owner, session_id))}
        session = store.get(owner, session_id)
        if session['revision'] != body.revision:
            # 首次查缓存之后，另一个同编号请求可能刚好提交成功。
            cached = store.cached_reply(owner, session_id, key, body.message)
            if cached is not None:
                return {'reply': cached, 'session': public_session(store.get(owner, session_id))}
            raise Conflict('会话已在其他页面更新，请刷新后继续。')
        if len(session['state']['messages']) >= 1001:
            raise HTTPException(409, '这段对话已达到 500 轮，请新建游戏。')
        reply = respond(session['state'], body.message, provider)
        session['state']['messages'].extend([
            {'role': 'user', 'content': body.message}, {'role': 'assistant', 'content': reply},
        ])
        try:
            store.save_turn(owner, session, key, body.message, reply)
        except Conflict:
            # 同一请求同时重试时，返回已经提交的结果，避免重复计分。
            cached = store.cached_reply(owner, session_id, key, body.message)
            if cached is None:
                raise
            reply = cached
        return {'reply': reply, 'session': public_session(store.get(owner, session_id))}

    return app


app = create_app()

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=int(os.getenv('PORT', '8000')))
