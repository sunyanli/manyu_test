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
