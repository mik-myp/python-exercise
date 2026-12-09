# Memory v2 · 30：`httpx` 与 OpenAI-compatible 协议裸调

最近更新：2026-12-07

搞清了 Token、自回归生成、上下文窗口和采样参数的底层机制后，现在正式动手发出第一条调模型请求。先不急着安装 `openai` 官方 SDK，也不急着改数据库和路由。

所有大模型 SDK 的底层，本质上都是在向服务端发送标准 HTTP `POST` 请求并解析 JSON 响应。先用 `httpx` 亲手发一条裸请求、看清原始请求体和响应体，后面遇到限流、超时、截断或计费异常时才不会对着黑盒瞎猜。

---

## 1. OpenAI-compatible 协议是什么？

现在绝大多数大模型供应商和本地网关（包括 `magpie`）都遵循同一套 HTTP 约定，行业里统称为 **OpenAI-compatible API**。

只要配置三个环境变量，切换任意模型或供应商都不需要改业务代码：

- `LLM_BASE_URL`：接口基址，通常以 `/v1` 结尾（例如 `http://127.0.0.1:3425/v1`）；
- `LLM_API_KEY`：鉴权令牌，放在请求头 `Authorization: Bearer <API_KEY>` 里；
- `LLM_MODEL`：要调用的模型 ID（以网关 `/v1/models` 返回的 `id` 为准）。

最常用的两个端点：

| 方法与路径 | 用途 |
|---|---|
| `GET {BASE_URL}/models` | 查询当前网关开放的模型列表与准确 `id` |
| `POST {BASE_URL}/chat/completions` | 发送对话消息数组，获取模型生成的新回复 |

---

## 2. `httpx` 快速入门（对照前端 `fetch` / `axios`）

虽然装 `fastapi[standard]` 时已经顺带装了 `httpx`，但业务代码要直接 `import httpx`，就应该通过 `uv add httpx` 把它写进 `pyproject.toml`，不要蹭间接依赖。

有前端经验的话，把 `httpx` 类比成 `axios` 很快就能上手：

| 场景 | 前端 `fetch` / `axios` | Python `httpx` |
|---|---|---|
| 发 JSON 请求 | `JSON.stringify(body)` + 手写 Header | 传 `json=payload`，自动序列化并加 `Content-Type: application/json` |
| 复用连接 | 浏览器自动管理 | `with httpx.Client(...) as client:` 复用 TCP 连接，退出自动关闭 |
| 非 2xx 错误 | `fetch` 不抛错需查 `res.ok`；`axios` 抛错 | 默认不抛错，须显式调 `response.raise_for_status()` |
| 解析响应体 | `await res.json()` | `response.json()` |
| 超时控制 | `AbortSignal.timeout(60000)` | 必须显式传 `timeout=60.0`（默认仅 5 秒） |

> **`httpx` 默认超时只有 5 秒。** 大模型服务端生成回复很容易超过 5 秒（推理模型可能更久），不显式放大 `timeout` 几乎必踩 `httpx.ReadTimeout`。

---

## 3. 请求体核心字段：`POST /v1/chat/completions`

```json
{
  "model": "你从 /v1/models 选的模型ID",
  "messages": [
    {"role": "system", "content": "你是一个简洁的阅读助手，用中文回答。"},
    {"role": "user", "content": "用一句话说明 HTTP 协议无状态是什么意思。"}
  ],
  "temperature": 0.2,
  "max_tokens": 200
}
```

### 为什么每次都传 `messages` 数组，而不是一句 `prompt`？

因为 **LLM HTTP 接口本身是完全无状态的**。模型服务端不会替你记住上一轮聊过什么；所谓“多轮对话”，其实是后端把历史记录按顺序塞进 `messages` 数组，每次重新发给模型。

三种最基础的角色（`role`）：

- `system`：最高优先级的全局指令，用来定角色、约束风格和输出边界；
- `user`：用户当前或历史发送的消息；
- `assistant`：模型之前给出的回复（多轮续聊时原样拼回数组）。

### 两个常见生成参数

- `temperature`：控制采样随机度。`0` 最稳定、接近确定性输出，数值越高越发散；做结构化提取或工具调用时通常设低（`0`～`0.2`）。部分推理模型不支持自定义该参数。
- `max_tokens`：限制本次**最多生成多少输出 token**，用来兜底防止生成失控，也能直观观察输出被截断时的状态标记（部分较新模型使用 `max_completion_tokens`）。

---

## 4. 响应体核心字段

一次标准成功响应的核心结构如下：

```json
{
  "id": "chatcmpl-...",
  "model": "...",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "HTTP 无状态是指..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 35,
    "completion_tokens": 28,
    "total_tokens": 63
  }
}
```

重点盯住三个位置：

| 字段路径 | 含义与关注点 |
|---|---|
| `choices[0].message` | 模型返回的消息体；正文在 `content`，部分推理模型还会多出 `reasoning_content` |
| `choices[0].finish_reason` | 停止原因：`"stop"` 表示正常说完；`"length"` 表示撞到 `max_tokens` 被硬截断 |
| `usage` | 成本核算核心：`prompt_tokens`（输入）与 `completion_tokens`（输出）单价通常不同 |

### 为什么 `choices` 是数组而不是单个对象？

平时 99% 的情况我们都只取 `choices[0]`，看起来像多套了一层数组，其实是协议为了兼容**单次请求生成多个候选回复**而设计的。

请求体支持可选参数 `"n"`（默认 `1`）：如果传 `"n": 3`，服务端只做一次输入计算，并行采样出 3 份候选放进 `choices`（`index` 为 `0`、`1`、`2`）。为了保证 `n=1` 和 `n>1` 返回结构始终一致，协议把 `choices` 统一做成了数组。

> **额外防御意识**：后面做流式（SSE）时，最后一个专门汇报 `usage` 的数据块常返回空数组 `choices: []`，正式代码里取值前必须先判空，不能默认一定有第 0 项。

### `usage` 里的常见细分字段

不同供应商会在 `usage` 里附带更细的统计，后续优化成本时会反复用到：

- `prompt_tokens_details.cached_tokens` / `cache_write_tokens`：Prompt Cache 的命中与写入 token 数（命中通常大幅折价）；
- `completion_tokens_details.reasoning_tokens`：推理模型内部“思考”消耗的 token（不一定会出现在 `content` 里，但一样按输出计费）。

### 实测对照：正常停止（`stop`）与触发截断（`length`）

用同一条请求只改 `max_tokens`，可以直观看到协议字段的变化：

| 对比项 | `max_tokens = 200` | `max_tokens = 15` |
|---|---|---|
| `prompt_tokens` | `26` | `26`（输入相同，不变） |
| `completion_tokens` | `47` | `15`（精确撞到上限） |
| `finish_reason` | `"stop"` | `"length"`（半句话被硬截断） |

同时还可以注意响应顶层的 `"model"` 字段：当请求的是网关路由组（如 `auto/deepseek-v4.1-flash`）时，响应里的 `model` 会返回实际承担本次推理的上游模型 ID（如 `workbuddy/deepseek-v4.1-flash`），排查回退和算账时以它为准。

> **永远要检查 `finish_reason`。** 后面做 JSON 结构化输出时，如果因为 `max_tokens` 设小返回了 `"length"`，模型输出会在半截腰斩，直接导致 `json.loads()` 报错。

---

## 5. 最小可运行脚本（[practice/01_llm_raw_http.py](../practice/01_llm_raw_http.py)）

先用一段独立脚本把 `GET /models` 和 `POST /chat/completions` 跑通，不碰数据库和 FastAPI。

> **演进提示**：下面保留的是本步独立运行版（脚本顶部自己调用 `load_dotenv`）。到[笔记 32](32-openai官方SDK对照与异常类型边界.md)完成 3 个练习脚本后，我们把共用的 `.env` 读取抽到了 [practice/config.py](../practice/config.py)，因此磁盘上最新的 `01_llm_raw_http.py` 顶部已精简为 `from config import API_KEY, BASE_URL, MODEL`。

```python
"""用 httpx 裸调 OpenAI-compatible HTTP 接口，观察原始请求与响应。"""

import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

# 1. 加载项目根目录 .env，读取网关地址、密钥和模型名
#    rstrip("/") 去掉末尾多余斜杠，防止下面拼接出 .../v1//chat/completions 导致部分网关报 404
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
BASE_URL = os.getenv("LLM_BASE_URL", "").rstrip("/")
API_KEY = os.getenv("LLM_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "")


def list_models(client: httpx.Client) -> list[str]:
    """查询网关当前可用的模型 ID 列表。"""
    # 1. 发 GET /models；httpx 默认遇到 4xx/5xx 不会自动抛错（类似前端 fetch），必须手动 raise_for_status()
    resp = client.get(f"{BASE_URL}/models")
    resp.raise_for_status()

    # 2. 解析 JSON 并取出每个模型对象的 id 字段
    data = resp.json()
    return [item["id"] for item in data.get("data", [])]


def chat_once(client: httpx.Client, prompt: str, max_tokens: int = 200) -> dict:
    """发送一次最小对话请求并返回原始 JSON 响应。"""
    # 1. 组装 OpenAI-compatible 请求体：
    #    - messages 永远是完整消息数组（HTTP 无状态，服务端不记历史）
    #    - temperature=0.2 让回答偏稳定；max_tokens 作为输出兜底上限，防止生成失控
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "你是一个简洁的助手，用中文回答。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }

    # 2. 传 json=payload 时 httpx 会自动 JSON 序列化并设置 Content-Type: application/json
    resp = client.post(f"{BASE_URL}/chat/completions", json=payload)

    # 3. 必须先检查状态码再 .json()：否则 401/429 的错误体也会被当成正常 JSON，后面直接炸 KeyError('choices') 掩盖真因
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    """依次查模型列表并做一次裸 HTTP 对话调用。"""
    # 1. 启动前先检查基础网关配置，缺项立刻给出清晰提示
    if not BASE_URL or not API_KEY:
        raise RuntimeError("请先在 .env 中配置 LLM_BASE_URL 和 LLM_API_KEY")

    headers = {"Authorization": f"Bearer {API_KEY}"}

    # 2. 用 with 托管连接池（退出自动关闭）；显式把 timeout 放大到 60s（httpx 默认只有 5s，大模型生成极易超时）
    with httpx.Client(headers=headers, timeout=60.0) as client:
        models = list_models(client)
        print(f"可用模型数量：{len(models)}，前 10 个：{models[:10]}")

        if not MODEL:
            print("尚未配置 LLM_MODEL，请从上面挑一个填进 .env 后重跑。")
            return

        # 3. 发起一次单轮裸调，打印原始 JSON（ensure_ascii=False 保留中文原文不转成 \uXXXX）
        data = chat_once(client, "用两句话解释什么是 HTTP 无状态协议。")
        print("\n--- 原始响应 JSON ---")
        print(json.dumps(data, ensure_ascii=False, indent=2))

        # 4. 提取业务最关心的 3 个字段：回复正文、停止原因、真实 token 消耗
        choice = data["choices"][0]
        print("\n--- 核心字段提取 ---")
        print("reply:", choice["message"].get("content"))
        print("finish_reason:", choice.get("finish_reason"))
        print("usage:", data.get("usage"))


if __name__ == "__main__":
    main()
```

---

## 6. 本步最容易踩的 3 个坑

### 坑 1：`BASE_URL` 尾部斜杠拼出双斜杠 `//`

在 `.env` 里写 `LLM_BASE_URL=http://127.0.0.1:3425/v1/` 时，如果直接做字符串拼接，请求路径会变成 `.../v1//chat/completions`，部分网关和反向代理会直接返回 `404`。

```python
# ❌ 保留末尾斜杠，拼出 .../v1//chat/completions
BASE_URL = os.getenv("LLM_BASE_URL", "")
url = f"{BASE_URL}/chat/completions"

# ✅ 读取配置时统一去掉尾部斜杠
BASE_URL = os.getenv("LLM_BASE_URL", "").rstrip("/")
url = f"{BASE_URL}/chat/completions"
```

### 坑 2：忘记调 `resp.raise_for_status()`，真实报错被 `KeyError` 掩盖

上游返回 `400` / `401` / `404` / `429` 时，响应体通常也是合法 JSON（`{"error": {"message": "..."}}`）。如果不先检查 HTTP 状态码就直接取 `data["choices"]`，终端只会报 `KeyError: 'choices'`，把真正的鉴权失败或限流原因彻底藏起来。

```python
# ❌ 跳过状态码检查，401/429 也被误报成 KeyError: 'choices'
resp = client.post(url, headers=headers, json=payload)
data = resp.json()
content = data["choices"][0]["message"]["content"]

# ✅ 先检状态码再解析正文
resp = client.post(url, headers=headers, json=payload)
resp.raise_for_status()
data = resp.json()
```

### 坑 3：捕获 `HTTPStatusError` 时没打印 `exc.response.text`

`httpx.HTTPStatusError` 默认的 `str(exc)` 只包含状态码和 URL，不包含网关返回的具体错误 JSON。排错时直接打印 `exc.response.text`，一眼就能看到是模型名写错、配额不足还是参数不支持：

```python
# ✅ 捕获状态码异常时一并输出上游错误正文
try:
    resp.raise_for_status()
except httpx.HTTPStatusError as exc:
    print(f"HTTP {exc.response.status_code}: {exc.response.text}")
    raise
```

---

## 7. 30 秒速查 Q&A

### Q1：用 `httpx` 调大模型，为什么必须显式设置 `timeout`？

`httpx` 默认超时只有 5 秒，而大模型推理（尤其是长回复或推理模型）动辄超过 5 秒，不放大会直接触发 `httpx.ReadTimeout`。

### Q2：为什么调用 `resp.json()` 前必须先调 `resp.raise_for_status()`？

上游返回 `401` / `429` 时响应体也是合法 JSON（如 `{"error": ...}`），跳过状态码检查会一路走到取 `data["choices"]` 时炸成 `KeyError`，把真正报错掩盖掉。

### Q3：为什么一定要盯住响应里的 `finish_reason`？

`"stop"` 才是模型正常说完；一旦看到 `"length"`，说明回复在半截撞到 `max_tokens` 被硬截断，后续做 JSON 提取会直接反序列化失败。

### Q4：请求传的是路由组名，为什么响应里的 `model` 字段变了？

网关路由组（如 `auto/...`）会把请求分发给具体上游模型，响应顶层的 `model` 返回的是实际承担推理的模型 ID，排查回退和算账时要记录真实值。
