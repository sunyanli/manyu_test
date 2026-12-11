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
