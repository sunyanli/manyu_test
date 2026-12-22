#!/usr/bin/env python3
"""极简待办事项应用：仅提供「新增待办事项」的最小闭环。

用法:
    python3 todo_app.py

环境变量:
    PORT            监听端口，默认 8080
    HOST            监听地址，默认 0.0.0.0
    TODO_DATA_FILE  数据文件路径，默认 data/todos.json
"""

from __future__ import annotations

import html
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

NAME_MAX_LENGTH = 200
DESCRIPTION_MAX_LENGTH = 2000
MAX_BODY_BYTES = 64 * 1024
DEFAULT_DATA_FILE = Path(__file__).resolve().parent / "data" / "todos.json"


class ValidationError(ValueError):
    """输入校验失败。"""


class TodoStore:
    """基于 JSON 文件的待办事项存储，只支持创建与读取。"""

    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.Lock()
        self._todos: list[dict] = self._load()

    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            with self.path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"无法读取数据文件 {self.path}: {exc}") from exc
        if not isinstance(data, list):
            raise RuntimeError(f"数据文件 {self.path} 格式错误：应为 JSON 数组")
        return data

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_name(f".{self.path.name}.tmp")
        with tmp_path.open("w", encoding="utf-8") as fh:
            json.dump(self._todos, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, self.path)

    def list_all(self) -> list[dict]:
        with self._lock:
            return [dict(todo) for todo in self._todos]

    def get(self, todo_id: str) -> dict | None:
        with self._lock:
            for todo in self._todos:
                if todo.get("id") == todo_id:
                    return dict(todo)
            return None

    def create(self, name: str, description: str) -> dict:
        name = (name or "").strip()
        description = (description or "").strip()
        if not name:
            raise ValidationError("事项名称不能为空")
        if len(name) > NAME_MAX_LENGTH:
            raise ValidationError(f"事项名称不能超过 {NAME_MAX_LENGTH} 个字符")
        if len(description) > DESCRIPTION_MAX_LENGTH:
            raise ValidationError(f"事项描述不能超过 {DESCRIPTION_MAX_LENGTH} 个字符")

        todo = {
            "id": uuid.uuid4().hex,
            "name": name,
            "description": description,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        with self._lock:
            self._todos.append(todo)
            self._save()
        return dict(todo)


def _escape(value: str) -> str:
    return html.escape(value or "", quote=True)


def render_page(todos: list[dict], *, name: str = "", description: str = "",
                error: str = "", created: dict | None = None) -> str:
    created_banner = ""
    if created:
        created_banner = (
            '<div class="notice success">待办事项已创建：'
            f"<strong>{_escape(created['name'])}</strong>"
            "</div>"
        )
    error_banner = f'<div class="notice error">{_escape(error)}</div>' if error else ""

    if todos:
        rows = []
        for todo in reversed(todos):
            rows.append(
                "<li class=\"todo\">"
                f"<div class=\"todo-name\">{_escape(todo.get('name', ''))}</div>"
                f"<div class=\"todo-desc\">{_escape(todo.get('description', '')) or '<span class=\"muted\">（无描述）</span>'}</div>"
                f"<div class=\"todo-meta\">创建时间：{_escape(todo.get('created_at', ''))}</div>"
                "</li>"
            )
        todo_section = "<ul class=\"todo-list\">" + "".join(rows) + "</ul>"
    else:
        todo_section = '<p class="muted">暂无待办事项。</p>'

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>日常待办</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
         background: #f5f6f8; color: #1f2329; margin: 0; padding: 32px 16px; }}
  main {{ max-width: 720px; margin: 0 auto; }}
  h1 {{ font-size: 24px; margin: 0 0 20px; }}
  .card {{ background: #fff; border-radius: 10px; padding: 20px; box-shadow: 0 1px 4px rgba(0,0,0,.08); margin-bottom: 20px; }}
  label {{ display: block; font-weight: 600; margin: 12px 0 6px; }}
  input[type=text], textarea {{ width: 100%; box-sizing: border-box; padding: 9px 10px; border: 1px solid #d0d4da;
        border-radius: 6px; font: inherit; }}
  textarea {{ min-height: 84px; resize: vertical; }}
  button {{ margin-top: 16px; padding: 9px 20px; border: 0; border-radius: 6px; background: #2563eb;
        color: #fff; font: inherit; font-weight: 600; cursor: pointer; }}
  button:hover {{ background: #1d4ed8; }}
  .notice {{ padding: 10px 14px; border-radius: 6px; margin-bottom: 16px; }}
  .success {{ background: #e7f6ec; color: #146c2e; border: 1px solid #b7e2c4; }}
  .error {{ background: #fdecec; color: #a61b1b; border: 1px solid #f5b5b5; }}
  .todo-list {{ list-style: none; padding: 0; margin: 0; }}
  .todo {{ border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px 14px; margin-bottom: 10px; }}
  .todo-name {{ font-weight: 600; }}
  .todo-desc {{ margin-top: 4px; white-space: pre-wrap; }}
  .todo-meta, .muted {{ color: #6b7280; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<main>
  <h1>日常待办</h1>
  {created_banner}
  {error_banner}
  <section class="card">
    <h2 style="font-size:16px;margin:0;">新增待办事项</h2>
    <form method="post" action="/todos">
      <label for="name">事项名称 <span style="color:#d33">*</span></label>
      <input id="name" name="name" type="text" maxlength="{NAME_MAX_LENGTH}" required
             placeholder="例如：整理周会纪要" value="{_escape(name)}">
      <label for="description">事项描述</label>
      <textarea id="description" name="description" maxlength="{DESCRIPTION_MAX_LENGTH}"
                placeholder="补充说明（可选）">{_escape(description)}</textarea>
      <button type="submit">创建待办</button>
    </form>
  </section>
  <section class="card">
    <h2 style="font-size:16px;margin:0 0 12px;">已记录待办</h2>
    {todo_section}
  </section>
</main>
</body>
</html>"""


class TodoHandler(BaseHTTPRequestHandler):
    server_version = "TodoApp/1.0"
    protocol_version = "HTTP/1.1"

    @property
    def store(self) -> TodoStore:
        return self.server.store  # type: ignore[attr-defined]

    # ---- helpers ---------------------------------------------------------
    def _send(self, status: int, body: bytes, content_type: str,
              extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _send_json(self, status: int, payload) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8")

    def _send_html(self, status: int, page: str) -> None:
        self._send(status, page.encode("utf-8"), "text/html; charset=utf-8")

    def _read_body(self) -> bytes:
        length_header = self.headers.get("Content-Length")
        try:
            length = int(length_header) if length_header else 0
        except ValueError as exc:
            raise ValidationError("Content-Length 不合法") from exc
        if length <= 0:
            return b""
        if length > MAX_BODY_BYTES:
            raise ValidationError("请求内容过大")
        return self.rfile.read(length)

    # ---- routing ---------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path == "/":
                query = parse_qs(parsed.query)
                created = None
                created_ids = query.get("created")
                if created_ids:
                    created = self.store.get(created_ids[0])
                self._send_html(
                    200,
                    render_page(self.store.list_all(), created=created),
                )
            elif path == "/healthz":
                self._send_json(200, {"status": "ok"})
            elif path == "/api/todos":
                self._send_json(200, {"todos": self.store.list_all()})
            elif path == "/favicon.ico":
                self._send(204, b"", "image/x-icon")
            else:
                self._send_json(404, {"error": "未找到该页面"})
        except Exception as exc:  # pragma: no cover - 防御性兜底
            self._send_json(500, {"error": f"服务器内部错误: {exc}"})

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            if path == "/todos":
                self._handle_form_create()
            elif path == "/api/todos":
                self._handle_api_create()
            else:
                self._send_json(404, {"error": "未找到该接口"})
        except ValidationError as exc:
            if path == "/api/todos":
                self._send_json(400, {"error": str(exc)})
            else:
                self._send_html(400, render_page(self.store.list_all(), error=str(exc)))
        except Exception as exc:  # pragma: no cover - 防御性兜底
            self._send_json(500, {"error": f"服务器内部错误: {exc}"})

    def _handle_form_create(self) -> None:
        body = self._read_body().decode("utf-8", errors="replace")
        form = parse_qs(body, keep_blank_values=True)
        name = (form.get("name") or [""])[0]
        description = (form.get("description") or [""])[0]
        try:
            todo = self.store.create(name, description)
        except ValidationError as exc:
            self._send_html(
                400,
                render_page(self.store.list_all(), name=name, description=description,
                            error=str(exc)),
            )
            return
        self._send(303, b"", "text/plain; charset=utf-8",
                   extra_headers={"Location": f"/?created={todo['id']}"})

    def _handle_api_create(self) -> None:
        raw = self._read_body()
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError("请求体不是合法的 JSON") from exc
        if not isinstance(data, dict):
            raise ValidationError("请求体应为 JSON 对象")
        name = data.get("name")
        description = data.get("description", "")
        if not isinstance(name, str) or not isinstance(description, str):
            raise ValidationError("名称与描述必须为字符串")
        todo = self.store.create(name, description)
        self._send_json(201, {"todo": todo})

    def log_message(self, fmt: str, *args) -> None:  # 精简访问日志
        super().log_message(fmt, *args)


def create_server(host: str, port: int, data_file: Path) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), TodoHandler)
    server.store = TodoStore(data_file)  # type: ignore[attr-defined]
    return server


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    data_file = Path(os.environ.get("TODO_DATA_FILE") or DEFAULT_DATA_FILE)
    server = create_server(host, port, data_file)
    print(f"待办事项应用已启动: http://{host}:{server.server_address[1]}  (数据文件: {data_file})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
