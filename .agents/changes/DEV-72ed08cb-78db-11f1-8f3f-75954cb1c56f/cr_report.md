# Code Review Report

> **Change** `待办事项创建 todo` · **Commit** `5450643`（stage: coding）· **日期** `2026-12-01` · **审查者** AI
>
> **技能** `code-review-skill`（Java 指南 + Universal Quality + Review Checklist）。等级 P0/P1/P2：P0=必须修复（阻塞合并）、P1=应当修复、P2=可选/建议。

---

## 1. 审查范围

| 项 | 值 |
|----|-----|
| 审查文件 | 4（2 主代码 + 2 测试） |
| 变更行数 | `+411 / -0` |
| 基线 | `99ab83c`（plan）→ `5450643`（coding） |

| 类 | 路径 | 角色 |
|----|------|------|
| `TodoItem` | `src/main/java/com/antdigital/todo/TodoItem.java` | 不可变值对象：字段、长度上限、规范化与校验、相等语义 |
| `TodoService` | `src/main/java/com/antdigital/todo/TodoService.java` | 创建服务：生成 `TODO-<序号>` 与创建时间，委托校验 |
| `TodoItemTest` | `src/test/java/com/antdigital/todo/TodoItemTest.java` | 12 个用例（正常/边界/异常/相等） |
| `TodoServiceTest` | `src/test/java/com/antdigital/todo/TodoServiceTest.java` | 6 个用例（标识生成、字段透传、校验失败、clock 空值） |

需求对照：需求仅要求「新增待办事项（名称 + 描述）」，最小闭环「仅创建」。实现为进程内值对象 + 创建服务，未引入仓储/Web 层，与 `docs/superpowers/plans/2026-12-01-todo-creation.md` 一致，无范围外功能。

---

## 2. 问题计数

| P0 | P1 | P2 |
|----|----|-----|
| 0 | 0 | 6 |

---

## 3. 构建与执行验证（实际运行，非静态推断）

| 检查 | 命令 | 结果 |
|------|------|------|
| 全量单测 | `mvn -B -q test` | `EXIT=0`，`BUILD` 成功 |
| 用例结果 | `target/surefire-reports/*.txt` | `TodoItemTest` 12/12、`TodoServiceTest` 6/6、回归 `SortUtilTest` 21/21，全部 `Failures: 0, Errors: 0` |
| 字节码级别 | `javap -verbose` | `major version: 52` → 符合 Java 8 约束（未使用 `var`/`List.of`/`String.repeat`） |
| 真实入口冒烟 | `new TodoService().createTodo(...)` | `TODO-1`，`name/description` 已去首尾空白，`createdAt=2026-12-01T01:46:24Z` 非空 |
| 并发唯一性 | 8 线程 × 2000 次 `createTodo`（共享实例） | 2000 个标识全部互异（`AtomicLong` 生效） |
| 边界（补充构造输入） | 500/501 字符描述、100 字符名 + 首尾空格 | 500 通过、501 拒绝、空白裁剪后按 100 通过 |

> 结论：计划中「12 + 6 用例通过、原有 `SortUtilTest` 保持通过」的验收项已实测达成。

---

## 4. 高层设计审查

| 维度 | 结果 | 说明 |
|------|------|------|
| 需求匹配 | ✅ | 仅创建；未实现查询/更新/删除/持久化，符合最小闭环 |
| 不可变性 | ✅ | `TodoItem` 为 `final`，全字段 `final`，无 setter，反射核验 6 个字段均 `final` |
| 校验集中 | ✅ | 校验统一在 `TodoItem.of` 入口完成，服务层不重复校验（单一真相源） |
| 可测试性 | ✅ | `Clock` 构造注入，`Clock.fixed` 使时间断言确定；默认构造器用 `Clock.systemUTC()` 保证易用性 |
| 并发安全 | ✅ | 服务仅持有 `AtomicLong` + 不可变 `Clock` 引用，无共享可变状态；实测 2000 并发无重复 |
| 依赖与范围 | ✅ | 未改 `pom.xml`、未新增依赖、未改 `com.antdigital.sort`（`git status` 仅 `target/` 构建产物） |
| 异常语义 | ✅ | 统一 `IllegalArgumentException` + 中文提示，与 `com.antdigital.sort` 既有语义一致；`clock` 空值用 `Objects.requireNonNull` 抛 NPE |
| 架构归属 | 🟡 | 新增 `com.antdigital.todo` 落在 `artifactId=sort-core`（`description=排序算法核心模块`）模块内，包与模块命名不一致，见 P2-5 |

---

## 5. 逐文件行级审查

### 5.1 `TodoItem.java`

| 检查点 | 结果 | 证据 |
|--------|------|------|
| 参数校验顺序（id → name → 长度 → description → createdAt） | ✅ | `TodoItem.java:52-65` |
| 空/空白判断用 `trim().isEmpty()`（Java 8 无 `isBlank`） | ✅ | `TodoItem.java:76-81` |
| 提示语拼装常量而非硬编码数字 | ✅ | `TodoItem.java:54-61` |
| `description` 非空不变量（null → `""`） | ✅ | `TodoItem.java:58` |
| 长度上限为 `public static final`，测试可直接引用 | ✅ | `TodoItem.java:18-21` |
| `equals/hashCode/toString` 一致且覆盖全字段 | ✅ | `TodoItem.java:99-123` |
| `instanceof` 判型 + 类为 `final` | ✅ | `TodoItem.java:104` |
| 文本长度按 UTF-16 code unit 计 | 🟡 | `TodoItem.java:54/59`，见 P2-4 |
| `trim()` 不裁剪全角空格 U+3000 | 🟡 | `TodoItem.java:58/77/80`，见 P2-3 |

### 5.2 `TodoService.java`

| 检查点 | 结果 | 证据 |
|--------|------|------|
| 构造器注入 + 不可变字段 | ✅ | `TodoService.java:27-43` |
| 默认构造器委托到 `systemUTC`，无隐式时区依赖 | ✅ | `TodoService.java:32-34` |
| `AtomicLong` 保证实例内标识唯一 | ✅ | `TodoService.java:24,53` |
| 时间来自注入 `Clock`（可测、无 `System.currentTimeMillis`） | ✅ | `TodoService.java:54` |
| 无 `@Autowired` 字段注入/无 `System.out`/无魔法值散落（`ID_PREFIX` 常量化） | ✅ | `TodoService.java:21,53` |
| 先分配序号后校验，失败也消耗序号 | 🟡 | `TodoService.java:53-55`，见 P2-1 |
| 标识仅实例内唯一（多实例/重启会重复） | 🟡 | `TodoService.java:24`，见 P2-2（计划「风险与后续」已声明为范围外） |

### 5.3 测试

| 检查点 | 结果 | 说明 |
|--------|------|------|
| 命名 `should_<expected>_when_<condition>` | ✅ | 18 个用例全部符合 |
| 边界覆盖（100/101 字符、500/501 字符、null/空白） | ✅ | `TodoItemTest.java:49-121` |
| 异常类型 + 精确消息断言 | ✅ | `hasMessage(...)` 断言中文文案，避免仅断言类型 |
| 规范化后相等语义 | ✅ | `TodoItemTest.java:123-132`（含 `hashCode` 一致） |
| 时间可断言 | ✅ | `Clock.fixed` + `CREATED_AT` |
| 缺口 | 🟡 | `id==null`、`createTodo` 超长名称、跨实例唯一性语义未覆盖，见 P2-6 |

---

## 6. 问题清单与片段

### P0（必须修复）
无。

### P1（应当修复）
无。

### P2-1 🟢 `[nit]` 校验失败会消耗标识序号
`src/main/java/com/antdigital/todo/TodoService.java:53-55`

实测：`createTodo("写周报")→TODO-1`、`createTodo("含表情")→TODO-2`、`createTodo("   ")` 抛异常后，下一次创建得到 `TODO-4`（`TODO-3` 被吞）。内部用户场景无功能影响，但标识出现不可解释的缺口，排查问题时容易误判「有事项丢失」。建议先校验、后分配序号（例如让 `TodoItem.of` 接受 `Supplier<String>`，或服务内先调用校验再取号）。

```java
L52|    public TodoItem createTodo(String name, String description) {
L53|        String id = ID_PREFIX + sequence.incrementAndGet();
L54|        Instant createdAt = Instant.now(clock);
L55|        return TodoItem.of(id, name, description, createdAt);
```

### P2-2 🟢 `[nit]` 标识仅实例内唯一
`src/main/java/com/antdigital/todo/TodoService.java:24`

实测两个 `TodoService` 实例各自首条均为 `TODO-1`（`multiInstance.collision=true`）。计划「风险与后续」已明确记录该限制，且当前无持久化/多实例诉求，**不阻塞**；后续接入持久化时应改为数据库序列或 UUID，并同步更新 `TodoService` 类注释中的「进程内维护标识序号」表述。

### P2-3 🟢 `[nit]` 全角空格未被裁剪，空白名称可绕过校验
`src/main/java/com/antdigital/todo/TodoItem.java:76-81`

实测 `TodoItem.of("TODO-1", "　　", null, ...)`（两个 U+3000）**校验通过**且 `name.length()==2`。中文输入法下用户极易输入全角空格，与「事项名称不能为空」的业务意图不符。Java 8 无 `strip()`，建议在 `requireText`/description 规范化处统一去除 `\p{Zs}`（如 `value.replaceAll("^\\p{Zs}+|\\p{Zs}+$", "")`）。

```java
L76|    private static String requireText(String value, String message) {
L77|        if (value == null || value.trim().isEmpty()) {
L78|            throw new IllegalArgumentException(message);
L79|        }
L80|        return value.trim();
```

### P2-4 🟢 `[nit]` 长度上限按 UTF-16 码元计，与「100 个字符」文案不符
`src/main/java/com/antdigital/todo/TodoItem.java:54-61`

实测 51 个 emoji（`length()==102`）被拒并提示「不能超过 100 个字符」，而用户可见字符仅 51 个。对内部工具影响小，但提示文案会误导。建议二选一：文案改为「100 个字符（按 UTF-16 码元计）」，或改为 `codePointCount` 计数（同时 `toCharArray` 边界注意代理对）。

### P2-5 🟡 `[important→可延后]` 包与模块命名/描述不一致
`pom.xml:8,11,12` — `artifactId`/`name` 为 `sort-core`，`description` 为「排序算法核心模块（冒泡排序三变体）」，但新增了 `com.antdigital.todo` 包。当前单模块可运行，属架构气味：后续 todo 功能扩展（持久化、接口）会加剧职责混杂。建议后续拆出 `todo-core` 模块或将 `description` 调整为通用描述；本次不改（计划明确禁止修改 `pom.xml`）。

### P2-6 🟢 `[nit]` 测试缺口
- `TodoItem.of(null, ...)` 的 `id==null` 分支未覆盖（仅覆盖空白 id，`TodoItemTest.java:109-114`）。
- `createTodo` 超长名称（101 字符）未覆盖，仅覆盖空白名称（`TodoServiceTest.java:80-89`），长度校验只在值对象层被测。
- 跨实例唯一性的现状（重复）无测试锁定，若日后误以为全局唯一会踩坑；可加一条注释或断言说明「实例内唯一」语义。

建议补充 3 条用例即可，非阻塞。

---

## 7. 值得肯定

1. 值对象在唯一入口完成校验与规范化，服务层不重复校验，单一真相源，避免两条路径校验漂移。
2. `Clock` 构造注入而非 `Instant.now()` 硬编码，时间断言确定，是本项目既有代码里少见的可测性设计。
3. `AtomicLong` + 全 `final` 字段，实测 8 线程 2000 次创建零重复，并发语义清晰。
4. 异常类型与中文提示和既有 `com.antdigital.sort` 保持一致，调用方处理方式统一。
5. Java 8 兼容严格落地（字节码 major 52），未引入 `var`/`List.of` 等新 API，未新增依赖。
6. 测试用精确消息断言而非仅断言异常类型，回归时能捕捉文案漂移。

---

## 8. 结论与修复任务列表

- **合并建议**：**通过**（0 P0 / 0 P1；6 项 P2 均为非阻塞建议）
- **一句话**：待办创建最小闭环实现正确、可测、线程安全，Java 8 约束与既有错误语义一致；建议在后续小改动中处理「全角空格」与「失败吞序号」两项低风险改进。

### P0
- 无。

### P1
- 无。

### P2（可选，建议排入后续小改动）
- [ ] **P2-1** `TodoService.java:53` — 先校验后取号，消除标识缺口（或确认缺口可接受并在类注释说明）。
- [ ] **P2-2** `TodoService.java:24` — 保持现状即可；接入持久化时改为持久层生成标识，并更新注释与计划风险项。
- [ ] **P2-3** `TodoItem.java:76-81` — 去除全角空格（`\p{Zs}`）后再判空，覆盖中文输入法场景。
- [ ] **P2-4** `TodoItem.java:54-61` — 统一「字符」口径：改文案为「UTF-16 码元」或改用 `codePointCount`。
- [ ] **P2-5** `pom.xml:8,12` — 本次不改；后续拆分 `todo` 模块或调整模块描述。
- [ ] **P2-6** `TodoItemTest` / `TodoServiceTest` — 补 `id==null`、超长名称、实例内唯一性语义 3 条用例。
