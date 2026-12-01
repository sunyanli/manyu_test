# 待办事项创建 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为内部用户提供「新增待办事项」的最小闭环：输入事项名称与描述，创建并返回一条带唯一标识与创建时间的待办事项。

**Architecture:** 在现有 Maven 单模块工程中新增 `com.antdigital.todo` 包，采用「值对象 + 创建服务」两层结构。`TodoItem` 是不可变值对象，在构造入口统一完成名称/描述校验与规范化（去首尾空白）；`TodoService` 负责生成唯一标识（`TODO-<序号>`）与创建时间（`Clock` 注入，便于测试），并委托 `TodoItem.of(...)` 完成校验。不引入仓储、数据库与 Web 层，符合「仅创建」的闭环范围。

**Tech Stack:** Java 8（`maven.compiler.source/target=8`）、Maven 3.x、JUnit 5.10.2、AssertJ 3.25.3（均为 `pom.xml` 已有依赖，不新增依赖）。

## Global Constraints

- 语言级别：Java 8，不得使用 `var`、`List.of`、`Optional.isEmpty` 等 Java 9+ API。
- 包名：`com.antdigital.todo`；主代码位于 `src/main/java/com/antdigital/todo/`，测试位于 `src/test/java/com/antdigital/todo/`。
- 不得修改 `pom.xml`、不得新增第三方依赖、不得改动 `com.antdigital.sort` 下任何已有代码。
- 校验规则：`name` 必填，去首尾空白后非空且长度 ≤ 100；`description` 可缺省（null 视为空串），去首尾空白后长度 ≤ 500；`id`、`createdAt` 不得为空。
- 校验失败统一抛 `IllegalArgumentException`，异常信息为中文，与现有 `com.antdigital.sort` 模块的失败语义保持一致。
- 注释风格：类与方法使用中文 Javadoc，包含 `@author AiWork`、`@date 2026/12/01`，与 `SortUtil` / `SortingAlgorithm` 保持一致。
- 测试命名：`should_<expected>_when_<condition>`，使用 JUnit 5 + AssertJ 静态导入。
- 范围外（本计划不实现）：待办事项查询/列表、修改、删除、完成状态流转、持久化、鉴权、REST 接口。
- 构建环境前置：命令以 `mvn` 为准。若执行环境缺少 `mvn`/`javac`（当前容器即如此），先安装 JDK 8+ 与 Maven 3.x（如 `apt-get install -y openjdk-17-jdk maven`）后执行；确实无法安装时，按任务降级协议改为静态代码审查，并在实现报告中以 `[降级说明]` 标注未执行测试。

---

## 需求映射

| 需求点 | 来源 | 落地位置 |
|--------|------|----------|
| 新增待办事项 | 核心功能 | `TodoService#createTodo` |
| 记录事项名称 | 任务信息 | `TodoItem#name`（必填、≤100） |
| 记录事项描述 | 任务信息 | `TodoItem#description`（可选、≤500） |
| 面向内部用户 | 目标用户 | 进程内服务，无鉴权/多租户逻辑 |
| 仅创建（最小闭环） | 最小闭环 | 创建成功后返回完整 `TodoItem`，不提供查询/更新/删除 |

## File Structure

| 文件 | 职责 |
|------|------|
| `src/main/java/com/antdigital/todo/TodoItem.java` | 不可变待办事项值对象；集中定义字段、长度上限、规范化与校验、相等语义 |
| `src/main/java/com/antdigital/todo/TodoService.java` | 待办事项创建服务；生成 `TODO-<序号>` 标识与创建时间，委托值对象校验 |
| `src/test/java/com/antdigital/todo/TodoItemTest.java` | 值对象的正常/边界/异常用例 |
| `src/test/java/com/antdigital/todo/TodoServiceTest.java` | 创建服务的标识生成、字段透传、校验失败用例 |

---

### Task 1: 待办事项值对象与输入校验

**Files:**
- Create: `src/main/java/com/antdigital/todo/TodoItem.java`
- Test: `src/test/java/com/antdigital/todo/TodoItemTest.java`

**Interfaces:**
- Consumes: 无（仅 JDK：`java.time.Instant`、`java.util.Objects`）。
- Produces:
  - `public static TodoItem of(String id, String name, String description, Instant createdAt)`
  - `public String getId()` / `public String getName()` / `public String getDescription()`
  - `public Instant getCreatedAt()`
  - `public static final int MAX_NAME_LENGTH = 100`、`public static final int MAX_DESCRIPTION_LENGTH = 500`

- [ ] **Step 1: Write the failing test**

创建 `src/test/java/com/antdigital/todo/TodoItemTest.java`：

```java
package com.antdigital.todo;

import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.Collections;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/**
 * {@link TodoItem} 值对象校验测试。
 *
 * @author AiWork
 * @date 2026/12/01
 */
class TodoItemTest {

    private static final Instant CREATED_AT = Instant.parse("2026-12-01T08:00:00Z");

    @Test
    void should_trimNameAndDescription_when_inputHasSurroundingWhitespace() {
        // Arrange & Act
        TodoItem item = TodoItem.of("TODO-1", "  写周报  ", "  整理本周进展  ", CREATED_AT);

        // Assert
        assertThat(item.getName()).isEqualTo("写周报");
        assertThat(item.getDescription()).isEqualTo("整理本周进展");
    }

    @Test
    void should_setEmptyDescription_when_descriptionIsNull() {
        // Arrange & Act
        TodoItem item = TodoItem.of("TODO-1", "写周报", null, CREATED_AT);

        // Assert
        assertThat(item.getDescription()).isEmpty();
    }

    @Test
    void should_setEmptyDescription_when_descriptionIsBlank() {
        // Arrange & Act
        TodoItem item = TodoItem.of("TODO-1", "写周报", "   ", CREATED_AT);

        // Assert
        assertThat(item.getDescription()).isEmpty();
    }

    @Test
    void should_keepName_when_nameHasExactlyMaxLength() {
        // Arrange
        String name = String.join("", Collections.nCopies(TodoItem.MAX_NAME_LENGTH, "a"));

        // Act
        TodoItem item = TodoItem.of("TODO-1", name, null, CREATED_AT);

        // Assert
        assertThat(item.getName()).hasSize(TodoItem.MAX_NAME_LENGTH);
    }

    @Test
    void should_keepDescription_when_descriptionHasExactlyMaxLength() {
        // Arrange
        String description = String.join("", Collections.nCopies(TodoItem.MAX_DESCRIPTION_LENGTH, "d"));

        // Act
        TodoItem item = TodoItem.of("TODO-1", "写周报", description, CREATED_AT);

        // Assert
        assertThat(item.getDescription()).hasSize(TodoItem.MAX_DESCRIPTION_LENGTH);
    }

    @Test
    void should_throwException_when_nameIsNull() {
        assertThatThrownBy(() -> TodoItem.of("TODO-1", null, "描述", CREATED_AT))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("待办事项名称不能为空");
    }

    @Test
    void should_throwException_when_nameIsBlank() {
        assertThatThrownBy(() -> TodoItem.of("TODO-1", "   ", "描述", CREATED_AT))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("待办事项名称不能为空");
    }

    @Test
    void should_throwException_when_nameExceedsMaxLength() {
        // Arrange
        String name = String.join("", Collections.nCopies(TodoItem.MAX_NAME_LENGTH + 1, "a"));

        // Act & Assert
        assertThatThrownBy(() -> TodoItem.of("TODO-1", name, null, CREATED_AT))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("待办事项名称长度不能超过 100 个字符");
    }

    @Test
    void should_throwException_when_descriptionExceedsMaxLength() {
        // Arrange
        String description = String.join("", Collections.nCopies(TodoItem.MAX_DESCRIPTION_LENGTH + 1, "d"));

        // Act & Assert
        assertThatThrownBy(() -> TodoItem.of("TODO-1", "写周报", description, CREATED_AT))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("待办事项描述长度不能超过 500 个字符");
    }

    @Test
    void should_throwException_when_idIsBlank() {
        assertThatThrownBy(() -> TodoItem.of(" ", "写周报", null, CREATED_AT))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("待办事项标识不能为空");
    }

    @Test
    void should_throwException_when_createdAtIsNull() {
        assertThatThrownBy(() -> TodoItem.of("TODO-1", "写周报", null, null))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("待办事项创建时间不能为空");
    }

    @Test
    void should_beEqual_when_allFieldsSame() {
        // Arrange
        TodoItem first = TodoItem.of("TODO-1", "写周报", "整理本周进展", CREATED_AT);
        TodoItem second = TodoItem.of("TODO-1", " 写周报 ", " 整理本周进展 ", CREATED_AT);

        // Assert
        assertThat(first).isEqualTo(second);
        assertThat(first.hashCode()).isEqualTo(second.hashCode());
    }
}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `mvn -q test -Dtest=TodoItemTest`
Expected: 编译失败（FAIL），报错信息包含 `cannot find symbol: class TodoItem`。

- [ ] **Step 3: Write minimal implementation**

创建 `src/main/java/com/antdigital/todo/TodoItem.java`：

```java
package com.antdigital.todo;

import java.time.Instant;
import java.util.Objects;

/**
 * 待办事项值对象（不可变）。
 *
 * <p>创建即校验：事项名称必填且去首尾空白后不超过 {@value #MAX_NAME_LENGTH} 个字符；
 * 事项描述可缺省，null 视为空串，去首尾空白后不超过 {@value #MAX_DESCRIPTION_LENGTH} 个字符。
 *
 * @author AiWork
 * @date 2026/12/01
 */
public final class TodoItem {

    /** 事项名称最大长度 */
    public static final int MAX_NAME_LENGTH = 100;

    /** 事项描述最大长度 */
    public static final int MAX_DESCRIPTION_LENGTH = 500;

    /** 事项唯一标识 */
    private final String id;

    /** 事项名称 */
    private final String name;

    /** 事项描述，永不为 null */
    private final String description;

    /** 创建时间 */
    private final Instant createdAt;

    private TodoItem(String id, String name, String description, Instant createdAt) {
        this.id = id;
        this.name = name;
        this.description = description;
        this.createdAt = createdAt;
    }

    /**
     * 创建并校验待办事项。
     *
     * @param id          事项唯一标识；空白抛 {@link IllegalArgumentException}
     * @param name        事项名称；null、空白或超长抛 {@link IllegalArgumentException}
     * @param description 事项描述；null 视为空串，超长抛 {@link IllegalArgumentException}
     * @param createdAt   创建时间；null 抛 {@link IllegalArgumentException}
     * @return 校验通过的待办事项
     */
    public static TodoItem of(String id, String name, String description, Instant createdAt) {
        String normalizedId = requireText(id, "待办事项标识不能为空");
        String normalizedName = requireText(name, "待办事项名称不能为空");
        if (normalizedName.length() > MAX_NAME_LENGTH) {
            throw new IllegalArgumentException("待办事项名称长度不能超过 " + MAX_NAME_LENGTH + " 个字符");
        }

        String normalizedDescription = description == null ? "" : description.trim();
        if (normalizedDescription.length() > MAX_DESCRIPTION_LENGTH) {
            throw new IllegalArgumentException("待办事项描述长度不能超过 " + MAX_DESCRIPTION_LENGTH + " 个字符");
        }

        if (createdAt == null) {
            throw new IllegalArgumentException("待办事项创建时间不能为空");
        }
        return new TodoItem(normalizedId, normalizedName, normalizedDescription, createdAt);
    }

    /**
     * 校验文本非空并去除首尾空白。
     *
     * @param value   待校验文本
     * @param message 校验失败提示
     * @return 去首尾空白后的文本
     */
    private static String requireText(String value, String message) {
        if (value == null || value.trim().isEmpty()) {
            throw new IllegalArgumentException(message);
        }
        return value.trim();
    }

    public String getId() {
        return id;
    }

    public String getName() {
        return name;
    }

    public String getDescription() {
        return description;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) {
            return true;
        }
        if (!(o instanceof TodoItem)) {
            return false;
        }
        TodoItem that = (TodoItem) o;
        return id.equals(that.id)
                && name.equals(that.name)
                && description.equals(that.description)
                && createdAt.equals(that.createdAt);
    }

    @Override
    public int hashCode() {
        return Objects.hash(id, name, description, createdAt);
    }

    @Override
    public String toString() {
        return "TodoItem{id='" + id + "', name='" + name + "', description='" + description
                + "', createdAt=" + createdAt + '}';
    }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `mvn -q test -Dtest=TodoItemTest`
Expected: PASS，输出显示 `Tests run: 12, Failures: 0, Errors: 0, Skipped: 0`。

- [ ] **Step 5: Commit**

```bash
git add src/main/java/com/antdigital/todo/TodoItem.java src/test/java/com/antdigital/todo/TodoItemTest.java
git commit -m "feat(todo): 新增待办事项值对象与输入校验"
```

---

### Task 2: 待办事项创建服务

**Files:**
- Create: `src/main/java/com/antdigital/todo/TodoService.java`
- Test: `src/test/java/com/antdigital/todo/TodoServiceTest.java`

**Interfaces:**
- Consumes（来自 Task 1）：
  - `TodoItem.of(String id, String name, String description, Instant createdAt)`
  - `TodoItem#getId()` / `getName()` / `getDescription()` / `getCreatedAt()`
- Produces:
  - `public TodoService()`
  - `public TodoService(Clock clock)`
  - `public TodoItem createTodo(String name, String description)`

- [ ] **Step 1: Write the failing test**

创建 `src/test/java/com/antdigital/todo/TodoServiceTest.java`：

```java
package com.antdigital.todo;

import org.junit.jupiter.api.Test;

import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/**
 * {@link TodoService} 创建待办事项测试。
 *
 * @author AiWork
 * @date 2026/12/01
 */
class TodoServiceTest {

    private static final Instant CREATED_AT = Instant.parse("2026-12-01T08:00:00Z");

    private static TodoService newService() {
        return new TodoService(Clock.fixed(CREATED_AT, ZoneOffset.UTC));
    }

    @Test
    void should_returnCreatedItem_when_nameAndDescriptionValid() {
        // Arrange
        TodoService service = newService();

        // Act
        TodoItem item = service.createTodo("写周报", "整理本周进展");

        // Assert
        assertThat(item.getId()).isEqualTo("TODO-1");
        assertThat(item.getName()).isEqualTo("写周报");
        assertThat(item.getDescription()).isEqualTo("整理本周进展");
        assertThat(item.getCreatedAt()).isEqualTo(CREATED_AT);
    }

    @Test
    void should_generateIncrementingId_when_createTodoCalledTwice() {
        // Arrange
        TodoService service = newService();

        // Act
        TodoItem first = service.createTodo("写周报", null);
        TodoItem second = service.createTodo("预约会议", null);

        // Assert
        assertThat(first.getId()).isEqualTo("TODO-1");
        assertThat(second.getId()).isEqualTo("TODO-2");
    }

    @Test
    void should_keepIdsDistinct_when_sameNameCreatedTwice() {
        // Arrange
        TodoService service = newService();

        // Act
        TodoItem first = service.createTodo("写周报", null);
        TodoItem second = service.createTodo("写周报", null);

        // Assert
        assertThat(first.getId()).isNotEqualTo(second.getId());
    }

    @Test
    void should_setEmptyDescription_when_descriptionOmitted() {
        // Arrange
        TodoService service = newService();

        // Act
        TodoItem item = service.createTodo("写周报", null);

        // Assert
        assertThat(item.getDescription()).isEmpty();
    }

    @Test
    void should_throwException_when_nameIsBlank() {
        // Arrange
        TodoService service = newService();

        // Act & Assert
        assertThatThrownBy(() -> service.createTodo("   ", "整理本周进展"))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessage("待办事项名称不能为空");
    }

    @Test
    void should_throwException_when_clockIsNull() {
        assertThatThrownBy(() -> new TodoService(null))
                .isInstanceOf(NullPointerException.class)
                .hasMessage("clock");
    }
}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `mvn -q test -Dtest=TodoServiceTest`
Expected: 编译失败（FAIL），报错信息包含 `cannot find symbol: class TodoService`。

- [ ] **Step 3: Write minimal implementation**

创建 `src/main/java/com/antdigital/todo/TodoService.java`：

```java
package com.antdigital.todo;

import java.time.Clock;
import java.time.Instant;
import java.util.Objects;
import java.util.concurrent.atomic.AtomicLong;

/**
 * 待办事项创建服务。
 *
 * <p>为内部用户提供「新增待办事项」能力：校验名称与描述后，生成形如 {@code TODO-1}
 * 的唯一标识与当前创建时间，返回完整待办事项。服务仅在进程内维护标识序号，
 * 不负责持久化与查询（属最小闭环范围外）。
 *
 * @author AiWork
 * @date 2026/12/01
 */
public final class TodoService {

    /** 待办事项标识前缀 */
    private static final String ID_PREFIX = "TODO-";

    /** 进程内自增序号，保证同一服务实例下标识唯一 */
    private final AtomicLong sequence = new AtomicLong();

    /** 创建时间来源，可注入以支持测试 */
    private final Clock clock;

    /**
     * 使用系统 UTC 时钟构造服务。
     */
    public TodoService() {
        this(Clock.systemUTC());
    }

    /**
     * 使用指定时钟构造服务。
     *
     * @param clock 创建时间来源；null 抛 {@link NullPointerException}
     */
    public TodoService(Clock clock) {
        this.clock = Objects.requireNonNull(clock, "clock");
    }

    /**
     * 新增待办事项。
     *
     * @param name        事项名称；null、空白或超长抛 {@link IllegalArgumentException}
     * @param description 事项描述；可缺省，超长抛 {@link IllegalArgumentException}
     * @return 创建成功的待办事项
     */
    public TodoItem createTodo(String name, String description) {
        String id = ID_PREFIX + sequence.incrementAndGet();
        Instant createdAt = Instant.now(clock);
        return TodoItem.of(id, name, description, createdAt);
    }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `mvn -q test -Dtest=TodoServiceTest`
Expected: PASS，输出显示 `Tests run: 6, Failures: 0, Errors: 0, Skipped: 0`。

- [ ] **Step 5: Commit**

```bash
git add src/main/java/com/antdigital/todo/TodoService.java src/test/java/com/antdigital/todo/TodoServiceTest.java
git commit -m "feat(todo): 新增待办事项创建服务"
```

---

## 验收清单

- [ ] 全量测试：`mvn -q test`，期望 `BUILD SUCCESS`，`TodoItemTest` 12 个 + `TodoServiceTest` 6 个用例全部通过，且原有 `SortUtilTest` 用例保持通过。
- [ ] 创建闭环：调用 `new TodoService().createTodo("写周报", "整理本周进展")`，返回对象的 `id` 形如 `TODO-1`、`name`/`description` 与输入一致、`createdAt` 非空。
- [ ] 边界：名称为 null/空白/101 字符、描述 501 字符、描述为 null 五种输入分别表现为「抛 IllegalArgumentException」或「描述为空串」。
- [ ] 变更面：`git status --short` 仅出现 `com/antdigital/todo` 下新增文件与 `docs/superpowers/plans/2026-12-01-todo-creation.md`，`pom.xml` 与 `com/antdigital/sort` 无改动。

## 风险与后续

- `mvn` 不可用时（当前容器未安装 JDK/Maven），测试步骤无法执行，需先安装工具链；否则按降级协议做静态审查并在实现报告中标注 `[降级说明]`。
- 标识仅在单个 `TodoService` 实例内自增；未来若需多实例或持久化，应改为持久层生成（如数据库序列/UUID），本计划不实现。
- 需求后续扩展查询、完成状态、持久化时，应新增独立计划，避免在 `TodoService` 中堆积职责。
