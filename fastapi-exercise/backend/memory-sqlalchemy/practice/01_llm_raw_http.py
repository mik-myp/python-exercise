import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
BASE_URL = os.getenv("LLM_BASE_URL", "").rstrip("/")
API_KEY = os.getenv("LLM_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "")


def list_models(client: httpx.Client) -> list[str]:
    """查询网关当前可用的模型 ID 列表。"""
    resp = client.get(f"{BASE_URL}/models")
    resp.raise_for_status()
    data = resp.json()
    return [item["id"] for item in data.get("data", [])]


def chat_once(client: httpx.Client, prompt: str, max_tokens: int = 200) -> dict:
    """发送一次最小对话请求并返回原始 JSON 响应。"""
    # 1. 组装 OpenAI-compatible 请求体
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "你是一个简洁的助手，用中文回答。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    # 2. 发送 POST 请求并检查 HTTP 状态码
    resp = client.post(f"{BASE_URL}/chat/completions", json=payload)
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    if not BASE_URL or not API_KEY:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL 和 LLM_API_KEY")

    headers = {"Authorization": f"Bearer {API_KEY}"}

    with httpx.Client(headers=headers, timeout=60.0) as client:
        models = list_models(client)

        print(f"可用模型数量：{len(models)}，前 10 个：{models[:10]}")

        if not MODEL:
            print("尚未配置 LLM_MODEL，请从上面挑一个填进 .env 后重跑")
            return

        data = chat_once(client, "用两句话解释什么是 HTTP 无状态协议。")

        print("\n--- 原始响应 JSON ---")
        print(json.dumps(data, ensure_ascii=False, indent=2))

        choice = data["choices"][0]
        print("\n--- 核心字段提取 ---")
        print("reply:", choice["message"].get("content"))
        print("finish_reason:", choice.get("finish_reason"))
        print("usage:", data.get("usage"))


if __name__ == "__main__":
    main()
