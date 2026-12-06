"""独立的非流式 API 练习；导入模块不会发起请求。"""
import os
from openai import OpenAI


def main():
    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("请先设置 DEEPSEEK_API_KEY 环境变量。")
    with OpenAI(api_key=api_key, base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"), timeout=30, max_retries=0) as client:
        response = client.chat.completions.create(
            model=os.getenv("DEEPSEEK_MODEL", "deepseek-flash"),
            messages=[{"role": "user", "content": "请用一句话解释 Python 字典。"}],
        )
        print(response.choices[0].message.content if response.choices else "模型没有返回消息")


if __name__ == "__main__":
    main()
