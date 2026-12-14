# 待办事项新增功能 · 设计文档（Spec）

- 日期：2026-12-14
- 状态：待评审
- 关联需求：帮助内部用户记录日常待办事项，最小闭环为「仅创建」

## 1. 目标

为内部用户提供一个可记录日常待办事项的轻量 Web API，本次仅实现「新增待办事项」的最小闭环：接收事项名称与描述，校验后持久化到 JSON 文件并返回新建结果。

## 2. 已确认的需求决策

| 决策点 | 结论 |
|---|---|
| 交付形态 | Web API 服务（FastAPI） |
| 数据持久化 | JSON 文件 |
| 字段规则 | 名称必填（去空格后非空），描述可选（缺省空串），自增 ID + 创建时间 |
| 最小闭环 | 仅创建（POST） |

## 3. 方案选择

采用方案 B（轻量分层）：在最小范围内拆出模型、存储、路由三个单一职责单元，便于独立测试与后续扩展（完成/编辑/删除），同时不引入未来才需要的存储抽象（拒绝方案 C 的过度设计）。

## 4. 文件结构

```
todo_app/
  __init__.py
  models.py      # Todo / TodoCreate 数据模型与校验
  storage.py     # JsonTodoStorage：JSON 文件的读取、追加、写回
  main.py        # FastAPI 应用与 POST /todos 路由
tests/
  test_todo_api.py   # API 测试（FastAPI TestClient + 临时目录）
data/
  todos.json         # 持久化数据文件（初始 {"next_id": 1, "todos": []}）
```

## 5. API 契约

`POST /todos`

请求体（JSON）：

```json
{
  "name": "买牛奶",
  "description": "下班顺路"
}
```

- `name`：必填字符串，去除首尾空格后非空。
- `description`：可选字符串，缺省为空串 `""`。

成功响应 `201`：

```json
{
  "id": 1,
  "name": "买牛奶",
  "description": "下班顺路",
  "created_at": "2026-12-14T05:30:00Z"
}
```

失败响应：

- `400`：`name` 缺失或为空，返回 `{"detail": "事项名称不能为空"}`。
- `500`：JSON 文件读取或写入失败，返回 `{"detail": "存储失败"}`。

## 6. 数据模型与持久化

- 模型字段：`id: int`、`name: str`、`description: str`、`created_at: str`（ISO 8601 UTC）。
- JSON 文件结构：

```json
{
  "next_id": 2,
  "todos": [
    {"id": 1, "name": "买牛奶", "description": "下班顺路", "created_at": "2026-12-14T05:30:00Z"}
  ]
}
```

- 写入流程：读取 `todos.json`（不存在则初始化为空结构）→ 生成 `id = next_id` 并自增 → 追加到 `todos` → 原子写回。
- 并发假设：内部单进程使用，不做文件锁；多进程/多实例并发写入不在本次范围。

## 7. 错误处理

| 场景 | 响应 | 说明 |
|---|---|---|
| name 缺失或为空 | 400 | 由 Pydantic 校验 + 显式空串校验 |
| JSON 文件损坏/不可写 | 500 | 捕获 IOError/JSONDecodeError，返回统一错误，不泄露内部细节 |

## 8. 测试策略

使用 pytest + FastAPI TestClient，注入临时目录作为存储路径以隔离数据：

1. 创建成功：`POST /todos` 返回 201，字段齐全，`id` 自增。
2. 名称必填：空/缺失 `name` 返回 400。
3. 描述可选：不带 `description` 时返回空串并正常创建。
4. 持久化落盘：创建后重新加载存储，数据存在且 `next_id` 递增。

## 9. 范围外（YAGNI）

- 列表查询 / 按 ID 查询
- 完成、编辑、删除待办
- 用户鉴权与多租户
- 数据库、并发锁、异步任务

## 10. 后续步骤

评审通过后，进入「实施计划」阶段（writing-plans），产出可执行的任务清单。
