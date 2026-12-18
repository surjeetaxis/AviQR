package in.aviqr.pms.service;

import org.junit.jupiter.api.Test;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import static org.assertj.core.api.Assertions.*;

class RoomTypePhotosTest {

    @Test
    void keepsHttpsLinksInOrderAndDropsBlanksAndDuplicates() {
        List<String> cleaned = RoomTypePhotos.clean(Arrays.asList(
            " https://cdn.example.com/a.jpg ", "", null, "https://cdn.example.com/b.jpg", "https://cdn.example.com/a.jpg"));
        assertThat(cleaned).containsExactly("https://cdn.example.com/a.jpg", "https://cdn.example.com/b.jpg");
    }

    @Test
    void nullMeansNoPhotos() {
        assertThat(RoomTypePhotos.clean(null)).isEmpty();
    }

    @Test
    void rejectsNonHttpsAndCredentialLinks() {
        for (String bad : List.of("http://cdn.example.com/a.jpg", "javascript:alert(1)", "data:image/png;base64,AAA",
                "https://user:pass@cdn.example.com/a.jpg", "/relative.jpg", "https://")) {
            assertThatThrownBy(() -> RoomTypePhotos.clean(List.of(bad)))
                .as(bad).isInstanceOf(IllegalArgumentException.class);
        }
    }

    @Test
    void rejectsTooManyOrTooLongLinks() {
        List<String> many = new ArrayList<>();
        for (int i = 0; i <= RoomTypePhotos.MAX_PHOTOS; i++) many.add("https://cdn.example.com/" + i + ".jpg");
        assertThatThrownBy(() -> RoomTypePhotos.clean(many)).isInstanceOf(IllegalArgumentException.class);

        String longUrl = "https://cdn.example.com/" + String.join("", Collections.nCopies(RoomTypePhotos.MAX_URL_LENGTH, "a"));
        assertThatThrownBy(() -> RoomTypePhotos.clean(List.of(longUrl))).isInstanceOf(IllegalArgumentException.class);
    }
}
