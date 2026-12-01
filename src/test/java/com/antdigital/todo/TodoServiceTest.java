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
