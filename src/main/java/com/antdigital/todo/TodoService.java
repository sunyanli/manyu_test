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
