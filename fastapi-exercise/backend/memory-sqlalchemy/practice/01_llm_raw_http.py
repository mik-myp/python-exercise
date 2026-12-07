"""用 httpx 裸调 OpenAI-compatible HTTP 接口，观察原始请求与响应。"""

import json

import httpx
from config import API_KEY, BASE_URL, MODEL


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
    """查一次可用模型列表，并发起一次裸 HTTP 对话请求。"""
    headers = {"Authorization": f"Bearer {API_KEY}"}

    with httpx.Client(headers=headers, timeout=60.0) as client:
        models = list_models(client)
        print(f"可用模型数量：{len(models)}，前 10 个：{models[:10]}")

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
