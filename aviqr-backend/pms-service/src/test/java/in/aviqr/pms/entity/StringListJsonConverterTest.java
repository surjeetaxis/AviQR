package in.aviqr.pms.entity;

import org.junit.jupiter.api.Test;
import java.util.List;
import static org.assertj.core.api.Assertions.*;

class StringListJsonConverterTest {
    private final StringListJsonConverter converter = new StringListJsonConverter();

    @Test
    void roundTripsAList() {
        String json = converter.convertToDatabaseColumn(List.of("https://a/1.jpg", "https://a/2.jpg"));
        assertThat(converter.convertToEntityAttribute(json)).containsExactly("https://a/1.jpg", "https://a/2.jpg");
    }

    @Test
    void emptyOrMissingIsStoredAsNullAndReadAsEmpty() {
        assertThat(converter.convertToDatabaseColumn(List.of())).isNull();
        assertThat(converter.convertToDatabaseColumn(null)).isNull();
        assertThat(converter.convertToEntityAttribute(null)).isEmpty();
        assertThat(converter.convertToEntityAttribute("not json")).isEmpty();
    }
}
