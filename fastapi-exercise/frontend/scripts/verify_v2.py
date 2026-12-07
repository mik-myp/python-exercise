"""在临时 schema 中启动真实服务，验证书架 UI；无论成败都清理进程和数据。"""

import json
import os
import re
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4

from dotenv import dotenv_values
from playwright.sync_api import expect, sync_playwright
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

FRONTEND = Path(__file__).resolve().parents[1]
BACKEND = FRONTEND.parent / "backend" / "memory-sqlalchemy"
V1 = FRONTEND.parent / "backend" / "memory"
FRONT_URL = "http://localhost:5173"
API = "http://127.0.0.1:8002/api/v2"


@contextmanager
def services(output):
    """只在 memory_v2_test 建临时 schema，启动三服务并在 finally 清理。"""
    # 1. 先校验目标和端口，避免复用正在运行的开发服务。
    raw_url = os.getenv("TEST_DATABASE_URL") or dotenv_values(BACKEND / ".env").get(
        "TEST_DATABASE_URL"
    )
    if not raw_url:
        raise RuntimeError("TEST_DATABASE_URL 不存在")
    url = make_url(raw_url)
    if url.get_backend_name() != "postgresql" or url.database != "memory_v2_test":
        raise RuntimeError("浏览器验证只允许使用 PostgreSQL 的 memory_v2_test")
    for port in (8001, 8002, 5173):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", port))

    engine = create_engine(url)
    schema = f"browser_step8_{uuid4().hex}"
    processes, logs = [], []
    created = False
    isolated_engine = None
    try:
        with engine.begin() as connection:
            assert (
                connection.scalar(text("SELECT current_database()")) == "memory_v2_test"
            )
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            created = True

        # 2. 独立 search_path 让真实 commit 落在临时 schema，不触碰 public 的现存表。
        env = {
            **os.environ,
            "DATABASE_URL": url.update_query_dict(
                {"options": f"-csearch_path={schema}"}
            ).render_as_string(hide_password=False),
            "DATABASE_ECHO": "false",
            "SECRET_KEY": secrets.token_urlsafe(48),
            "CORS_ORIGINS": FRONT_URL,
            "VITE_V2_API_URL": API,
            "VITE_V1_API_URL": "http://127.0.0.1:8001/api/v1",
        }
        with (output / "migration.log").open("w") as log:
            subprocess.run(
                [sys.executable, "-m", "alembic", "upgrade", "head"],
                cwd=BACKEND,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        isolated_engine = create_engine(env["DATABASE_URL"])
        with isolated_engine.connect() as connection:
            connection.execute(text("SET TRANSACTION READ ONLY"))
            assert (
                connection.scalar(text("SELECT current_database()")) == "memory_v2_test"
            )
            assert connection.scalar(text("SELECT current_schema()")) == schema
            assert (
                connection.scalar(
                    text(
                        "SELECT count(*) FROM information_schema.tables WHERE table_schema = :schema"
                    ),
                    {"schema": schema},
                )
                >= 10
            )
        commands = [
            (
                "v2",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8002",
                ],
                BACKEND,
                env,
                f"{API}/health",
            ),
            (
                "v1",
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8001",
                ],
                V1,
                {**env, "SECRET_KEY": secrets.token_urlsafe(48)},
                "http://127.0.0.1:8001/api/v1/health",
            ),
            (
                "frontend",
                [
                    "pnpm",
                    "run",
                    "dev",
                    "--host",
                    "localhost",
                    "--port",
                    "5173",
                    "--strictPort",
                ],
                FRONTEND,
                env,
                FRONT_URL,
            ),
        ]
        for name, command, cwd, service_env, health in commands:
            log = (output / f"{name}.log").open("w")
            logs.append(log)
            process = subprocess.Popen(
                command,
                cwd=cwd,
                env=service_env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            processes.append(process)
            deadline = time.monotonic() + 30
            while True:
                if process.poll() is not None:
                    raise RuntimeError(f"{name} 启动失败，检查临时目录日志")
                try:
                    with urlopen(health, timeout=1) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError):
                    pass
                if time.monotonic() > deadline:
                    raise RuntimeError(f"{name} 启动超时")
                time.sleep(0.2)
        yield isolated_engine
    finally:
        # 3. 先关闭服务连接，再删除本次生成的唯一 schema，不清空任何现有表。
        for process in reversed(processes):
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
        for log in logs:
            log.close()
        if isolated_engine is not None:
            isolated_engine.dispose()
        try:
            if created:
                with engine.begin() as connection:
                    connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
                    assert not connection.scalar(
                        text(
                            "SELECT EXISTS (SELECT FROM pg_namespace WHERE nspname = :schema)"
                        ),
                        {"schema": schema},
                    )
        finally:
            engine.dispose()


def button_name(label):
    """匹配按钮图标与两个汉字间的自动空格。"""
    return re.compile(r"\s*".join(re.escape(char) for char in label))


def choose(page, control, option):
    """打开当前可见的 Base UI 选择器并选择选项。"""
    control.click()
    page.locator('[data-slot="select-content"]').get_by_role(
        "option", name=option, exact=True
    ).click()


def sign_in(page, username, password):
    """通过页面登录，返回实际网络响应中的令牌供夹具造数使用。"""
    page.get_by_label("用户名", exact=True).fill(username)
    page.get_by_label("密码", exact=True).fill(password)
    with page.expect_response(
        lambda r: r.url.endswith("/auth/login") and r.request.method == "POST"
    ) as login:
        page.get_by_role("button", name=button_name("登录书架"), exact=False).click()
    assert login.value.status == 200
    expect(page.get_by_role("heading", name="我的书架", exact=True)).to_be_visible()
    return login.value.json()["access_token"]


def register(page, username, password):
    """通过当前数据源的真实注册表单创建账号。"""
    page.get_by_text("注册", exact=True).click()
    page.get_by_label("用户名", exact=True).fill(username)
    page.get_by_label("密码", exact=True).fill(password)
    with page.expect_response(
        lambda r: r.url.endswith("/auth/register") and r.request.method == "POST"
    ) as registered:
        page.get_by_role("button", name=button_name("创建账号"), exact=False).click()
    assert registered.value.status == 201
    expect(
        page.get_by_role("button", name=button_name("登录书架"), exact=False)
    ).to_be_visible()


def verify_browser(output, isolated_engine):
    """验证真实 CRUD、分页筛选、四象限隔离与浏览器错误处理。"""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        context.set_default_timeout(10_000)
        page = context.new_page()
        errors, cors_failures, requests = [], [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "console",
            lambda message: (
                cors_failures.append(message.text)
                if message.type == "error" and "CORS" in message.text
                else None
            ),
        )

        def record_response(response):
            """只记录路径和状态，不保存凭证与请求正文。"""
            if response.url.startswith(API):
                requests.append(
                    {
                        "method": response.request.method,
                        "path": response.url.removeprefix(API),
                        "status": response.status,
                    }
                )

        page.on("response", record_response)
        try:
            # MSW 的 bypass 响应会过滤浏览器不可读的头；原始 CORS 头单独核对。
            health = context.request.get(f"{API}/health", headers={"Origin": FRONT_URL})
            assert health.status == 200
            assert health.headers["access-control-allow-origin"] == FRONT_URL
            page.goto(FRONT_URL)
            page.wait_for_load_state("networkidle")
            expect(page.get_by_text("已连接", exact=True)).to_be_visible()
            page.screenshot(path=str(output / "v2-auth-desktop.png"), full_page=True)
            page.get_by_text("v2 数据库版", exact=True).click()
            page.get_by_text("真实接口", exact=True).click()
            page.wait_for_load_state("networkidle")
            expect(page.get_by_text("已连接", exact=True)).to_be_visible()
            expect(
                page.get_by_role("button", name=button_name("体验示例书架"))
            ).to_have_count(0)

            # 1. 注册、重复注册冲突与登录均通过浏览器跨域请求。
            username, password = f"browser_{uuid4().hex[:12]}", "browser-test-password"
            register(page, username, password)
            page.get_by_text("注册", exact=True).click()
            page.get_by_label("密码", exact=True).fill(password)
            with page.expect_response(
                lambda r: r.url.endswith("/auth/register") and r.status == 409
            ):
                page.get_by_role(
                    "button", name=button_name("创建账号"), exact=False
                ).click()
            expect(page.get_by_text("用户名已存在", exact=True)).to_be_visible()
            page.get_by_text("登录", exact=True).click()
            token = sign_in(page, username, password)
            headers = {"Authorization": f"Bearer {token}"}

            # 2. 添加、编辑评分日期与显式清空；检查 PATCH 不携带共享书目。
            page.get_by_role(
                "button", name=button_name("添加书籍"), exact=False
            ).first.click()
            modal = page.get_by_role("dialog", name="添加一本书")
            modal.get_by_label("书名", exact=True).fill("浏览器联调 100%_SQL")
            modal.get_by_label("作者", exact=True).fill("联调作者")
            choose(page, modal.get_by_label("阅读状态", exact=True), "在读")
            with page.expect_response(
                lambda r: r.url == f"{API}/entries" and r.request.method == "POST"
            ) as created:
                modal.get_by_role(
                    "button", name=button_name("保存"), exact=False
                ).click()
            assert created.value.status == 201
            expect(modal).not_to_be_visible()
            page.get_by_role(
                "button", name=button_name("查看浏览器联调 100%_SQL详情"), exact=False
            ).click()
            drawer = page.get_by_role("dialog", name="阅读记录", exact=True)
            drawer.get_by_role("button", name=button_name("编辑"), exact=False).click()
            edit = page.get_by_role("dialog", name="编辑阅读记录")
            expect(edit.get_by_label("书名", exact=True)).to_be_disabled()
            expect(edit.get_by_label("作者", exact=True)).to_be_disabled()
            choose(page, edit.get_by_label("评分", exact=True), "5 分")
            for label, value in (
                ("开始日期", "2026-11-01"),
                ("结束日期", "2026-11-02"),
            ):
                edit.get_by_label(label, exact=True).fill(value)
                edit.get_by_label(label, exact=True).press("Enter")
            with page.expect_response(
                lambda r: r.request.method == "PATCH" and "/entries/" in r.url
            ) as updated:
                edit.get_by_role(
                    "button", name=button_name("保存"), exact=False
                ).click()
            assert updated.value.status == 200
            assert updated.value.request.post_data_json == {
                "rating": 5,
                "started_at": "2026-11-01",
                "finished_at": "2026-11-02",
            }
            expect(edit).not_to_be_visible()
            expect(drawer.get_by_text("2026-11-02", exact=True)).to_be_visible()
            drawer.get_by_role("button", name=button_name("编辑"), exact=False).click()
            choose(page, edit.get_by_label("评分", exact=True), "暂不评分")
            for label in ("开始日期", "结束日期"):
                edit.get_by_role("button", name=f"清除{label}", exact=True).click()
            with page.expect_response(
                lambda r: r.request.method == "PATCH" and "/entries/" in r.url
            ) as cleared:
                edit.get_by_role(
                    "button", name=button_name("保存"), exact=False
                ).click()
            assert cleared.value.request.post_data_json == {
                "rating": None,
                "started_at": None,
                "finished_at": None,
            }
            expect(edit).not_to_be_visible()
            expect(drawer.get_by_text("未评分", exact=True)).to_be_visible()
            drawer.get_by_role("button", name="关闭", exact=True).click()
            expect(drawer).not_to_be_visible()

            # 3. 标签创建、重命名、关联、解除、删除，含 204 空响应。
            page.get_by_role(
                "button", name=button_name("管理标签"), exact=False
            ).click()
            manager = page.get_by_role("dialog", name="管理标签", exact=True)
            manager.get_by_label("标签名称").fill("联调标签")
            manager.get_by_role("button", name=button_name("添加"), exact=False).click()
            manager.get_by_role("button", name=button_name("重命名联调标签")).click()
            manager.get_by_label("标签名称").fill("已重命名标签")
            manager.get_by_role("button", name=button_name("保存"), exact=False).click()
            expect(manager.get_by_text("已重命名标签", exact=True)).to_be_visible()
            manager.get_by_role("button", name=button_name("关闭"), exact=False).click()
            page.get_by_role(
                "button", name=button_name("查看浏览器联调 100%_SQL详情"), exact=False
            ).click()
            choose(page, drawer.get_by_label("关联标签", exact=True), "已重命名标签")
            expect(
                drawer.locator('[data-tag-name="已重命名标签"]')
            ).to_be_visible()
            drawer.get_by_role("button", name="移除标签已重命名标签", exact=True).click()
            expect(drawer.get_by_text("还没有关联标签", exact=True)).to_be_visible()
            choose(page, drawer.get_by_label("关联标签", exact=True), "已重命名标签")
            expect(
                drawer.locator('[data-tag-name="已重命名标签"]')
            ).to_be_visible()
            drawer.get_by_role("button", name="关闭", exact=True).click()
            expect(drawer).not_to_be_visible()

            # 4. 用真实 API 准备额外样本，再通过 UI 翻页和组合筛选。
            for index in range(8):
                seeded = context.request.post(
                    f"{API}/entries",
                    headers=headers,
                    data={
                        "title": f"分页样本 {index}",
                        "author": "夹具作者",
                        "status": "want",
                    },
                )
                assert seeded.status == 201
            choose(page, page.get_by_label("排序方式"), "最早添加")
            expect(
                page.get_by_role("navigation", name="书架分页").get_by_text(
                    "共 9 本", exact=True
                )
            ).to_be_visible()
            page.screenshot(path=str(output / "v2-real-desktop.png"), full_page=True)
            page.get_by_title("2", exact=True).click()
            expect(page.locator("[data-book-card]")).to_have_count(1)
            search = page.get_by_label("搜索书名或作者")
            search.fill("%_SQL")
            search.press("Enter")
            expect(
                page.get_by_role(
                    "button",
                    name=button_name("查看浏览器联调 100%_SQL详情"),
                    exact=False,
                )
            ).to_be_visible()
            choose(page, page.get_by_label("阅读状态筛选"), "在读")
            choose(page, page.get_by_label("标签筛选"), "已重命名标签")
            expect(
                page.get_by_role(
                    "button",
                    name=button_name("查看浏览器联调 100%_SQL详情"),
                    exact=False,
                )
            ).to_be_visible()
            page.get_by_role(
                "button", name=button_name("管理标签"), exact=False
            ).click()
            manager.get_by_role("button", name=button_name("删除已重命名标签")).click()
            page.get_by_role("alertdialog").get_by_role(
                "button", name=button_name("删除"), exact=False
            ).click()
            expect(
                manager.get_by_text("还没有标签，先创建一个吧。", exact=True)
            ).to_be_visible()
            manager.get_by_role("button", name=button_name("关闭"), exact=False).click()
            page.get_by_role(
                "button", name=button_name("查看浏览器联调 100%_SQL详情"), exact=False
            ).click()
            expect(drawer.get_by_text("还没有关联标签", exact=True)).to_be_visible()
            drawer.get_by_role("button", name=button_name("删除"), exact=False).click()
            page.get_by_role("alertdialog").get_by_role(
                "button", name=button_name("删除"), exact=False
            ).click()
            expect(drawer).not_to_be_visible()
            expect(page.get_by_text("没有找到符合条件的书", exact=True)).to_be_visible()
            page.get_by_role(
                "button", name=button_name("清除筛选"), exact=False
            ).click()

            # 4.5 验证 v2 新增工作区（双栏手稿台新建笔记、无框伴读台建会话、精算流水簿可读）。
            page.get_by_role("link", name="读书笔记", exact=True).click()
            expect(page.get_by_role("heading", name="读书笔记", exact=True)).to_be_visible()
            page.get_by_role("button", name=button_name("新建笔记"), exact=False).first.click()
            page.get_by_label("标题", exact=True).fill("联调书摘")
            page.get_by_label("正文与书摘", exact=True).fill("这是一段真实接口联调读书笔记。")
            with page.expect_response(
                lambda r: r.url == f"{API}/notes" and r.request.method == "POST"
            ) as created_note:
                page.get_by_role("button", name=button_name("保存"), exact=False).click()
            assert created_note.value.status == 201
            expect(page.get_by_role("heading", name="联调书摘", exact=True)).to_be_visible()
            page.screenshot(path=str(output / "v2-notes-desktop.png"), full_page=True)

            page.get_by_role("link", name="AI 阅读助手", exact=True).click()
            expect(page.get_by_role("heading", name="AI 阅读助手", exact=True)).to_be_visible()
            page.get_by_label("新会话标题", exact=True).fill("联调测试会话")
            with page.expect_response(
                lambda r: r.url == f"{API}/chat/sessions" and r.request.method == "POST"
            ) as created_chat:
                page.get_by_role("button", name="新建会话", exact=True).click()
            assert created_chat.value.status == 201
            expect(page.get_by_text("联调测试会话", exact=True).first).to_be_visible()
            page.screenshot(path=str(output / "v2-chat-desktop.png"), full_page=True)

            page.get_by_role("link", name="调用账本", exact=True).click()
            expect(page.get_by_role("heading", name="调用账本", exact=True)).to_be_visible()
            expect(page.get_by_text("还没有模型调用记录", exact=True)).to_be_visible()
            page.screenshot(path=str(output / "v2-logs-desktop.png"), full_page=True)

            page.get_by_role("link", name="我的书架", exact=True).click()
            expect(page.get_by_role("heading", name="我的书架", exact=True)).to_be_visible()

            # 5. 四种会话独立保存；退出、刷新不会误用另一数据源的令牌。
            page.get_by_text("Mock 演示", exact=True).click()
            expect(
                page.get_by_role("button", name=button_name("体验示例书架"))
            ).to_be_visible()
            page.get_by_role("button", name=button_name("体验示例书架")).click()
            expect(
                page.get_by_role("heading", name="我的书架", exact=True)
            ).to_be_visible()
            page.get_by_text("v1 内存版", exact=True).click()
            expect(
                page.get_by_role("button", name=button_name("体验示例书架"))
            ).to_be_visible()
            page.get_by_role("button", name=button_name("体验示例书架")).click()
            expect(
                page.get_by_role("heading", name="我的书架", exact=True)
            ).to_be_visible()
            page.get_by_text("真实接口", exact=True).click()
            expect(
                page.get_by_role("button", name=button_name("登录书架"), exact=False)
            ).to_be_visible()
            register(page, "browser-v1-reader", password)
            v1_token = sign_in(page, "browser-v1-reader", password)
            assert (
                context.request.get(
                    f"{API}/users/me", headers={"Authorization": f"Bearer {v1_token}"}
                ).status
                == 401
            )
            assert (
                context.request.get(
                    "http://127.0.0.1:8001/api/v1/users/me", headers=headers
                ).status
                == 401
            )
            page.get_by_text("v2 数据库版", exact=True).click()
            page.get_by_text("真实接口", exact=True).click()
            expect(page.get_by_text(username, exact=True)).to_be_visible()
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_load_state("networkidle")
            assert page.evaluate(
                "document.documentElement.scrollWidth <= window.innerWidth"
            )
            page.screenshot(path=str(output / "v2-real-mobile.png"), full_page=True)
            # 移动端可正常打开抽屉导航菜单，随后恢复桌面视口继续验证退出与 401
            page.get_by_role("button", name="打开导航菜单", exact=True).click()
            mobile_sheet = page.get_by_role("dialog", name="书斋导航与环境设置")
            expect(mobile_sheet).to_be_visible()
            mobile_sheet.get_by_role("button", name="关闭", exact=True).click()
            expect(mobile_sheet).not_to_be_visible()
            page.set_viewport_size({"width": 1440, "height": 1000})
            page.get_by_role("complementary", name="书斋侧边栏").get_by_role(
                "button", name=button_name("退出当前账号")
            ).click()
            expect(
                page.get_by_role("button", name=button_name("登录书架"), exact=False)
            ).to_be_visible()
            page.get_by_text("Mock 演示", exact=True).click()
            expect(
                page.get_by_role("heading", name="我的书架", exact=True)
            ).to_be_visible()
            page.get_by_text("真实接口", exact=True).click()
            sign_in(page, username, password)

            # 6. 在已确认的临时 schema 删除本次用户，让下一条真实请求返回 401。
            expect(page.locator("[data-book-card]")).to_have_count(8)
            with isolated_engine.begin() as connection:
                user_id = connection.scalar(
                    text("SELECT id FROM users WHERE username = :username"),
                    {"username": username},
                )
                assert user_id is not None
                for table in (
                    "llm_call_logs",
                    "chat_sessions",
                    "reading_notes",
                    "bookshelf_entries",
                    "tags",
                ):
                    connection.execute(
                        text(f'DELETE FROM "{table}" WHERE user_id = :id'),
                        {"id": user_id},
                    )
                connection.execute(
                    text("DELETE FROM users WHERE id = :id"), {"id": user_id}
                )
            page.locator("[data-book-card] button").first.click()
            expect(
                page.get_by_text("登录已失效，请重新登录。", exact=True)
            ).to_be_visible()
            expect(
                page.get_by_role("button", name=button_name("登录书架"))
            ).to_be_visible()
            page.get_by_text("Mock 演示", exact=True).click()
            expect(
                page.get_by_role("heading", name="我的书架", exact=True)
            ).to_be_visible()
            page.get_by_text("v1 内存版", exact=True).click()
            expect(
                page.get_by_text("你好，browser-v1-reader", exact=True)
            ).to_be_visible()
            page.reload()
            page.wait_for_load_state("networkidle")
            expect(
                page.get_by_role("button", name=button_name("体验示例书架"))
            ).to_be_visible()
            expect(
                page.get_by_role("button", name=button_name("退出当前账号"))
            ).to_have_count(0)

            assert not errors, errors
            assert not cors_failures, cors_failures
            assert any(r["status"] == 204 for r in requests)
            (output / "requests.json").write_text(
                json.dumps(requests, ensure_ascii=False, indent=2)
            )
            print(
                f"浏览器验证通过：真实 v2 请求 {len(requests)} 次；CRUD、分页筛选、四象限会话与移动端通过。"
            )
        except Exception:
            page.screenshot(path=str(output / "failure.png"), full_page=True)
            (output / "failure.html").write_text(page.content())
            raise
        finally:
            context.close()
            browser.close()


def main():
    """创建临时验证目录并报告最终清理结果。"""
    output = Path(tempfile.mkdtemp(prefix="memory-step8-browser-"))
    print(f"验证输出：{output}", flush=True)
    with services(output) as isolated_engine:
        verify_browser(output, isolated_engine)
    print("本次服务已关闭；临时 schema 已删除并核对不存在。", flush=True)


if __name__ == "__main__":
    main()
