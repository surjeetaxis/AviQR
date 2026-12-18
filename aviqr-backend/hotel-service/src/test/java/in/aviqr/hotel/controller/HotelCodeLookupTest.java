package in.aviqr.hotel.controller;

import in.aviqr.hotel.entity.BookingEngineVisibility;
import in.aviqr.hotel.entity.Hotel;
import in.aviqr.hotel.repository.HotelRepository;
import in.aviqr.hotel.service.HotelAccessService;
import in.aviqr.hotel.service.HotelCodes;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
class HotelCodeLookupTest {
    @Mock HotelRepository hotelRepo;
    @Mock HotelAccessService accessService;
    @InjectMocks HotelController controller;

    private Hotel privateHotel() {
        Hotel h = Hotel.builder().id(UUID.randomUUID()).code(100245L).name("Sacpri House").active(true)
            .bookingEngineEnabled(true).bookingEngineVisibility(BookingEngineVisibility.PRIVATE)
            .bookingEngineSlug("sacpri-house").build();
        ReflectionTestUtils.setField(controller, "bookingEnginePublicBaseUrl", "https://bm.aviqr.com");
        return h;
    }

    @Test
    void parsesOnlyAllDigitCodes() {
        assertThat(HotelCodes.parse("100245")).contains(100245L);
        assertThat(HotelCodes.parse(" 100245 ")).contains(100245L);
        assertThat(HotelCodes.parse("sacpri-house")).isEmpty();
        assertThat(HotelCodes.parse("12345")).isEmpty();
        assertThat(HotelCodes.parse("1e5")).isEmpty();
        assertThat(HotelCodes.parse(null)).isEmpty();
    }

    @Test
    void storefrontConfigResolvesByCode() {
        Hotel h = privateHotel();
        when(hotelRepo.findFirstByCode(100245L)).thenReturn(Optional.of(h));
        var res = controller.publicBookingEngineConfig("", "100245");
        Map<String, Object> cfg = res.getBody().getData();
        assertThat(cfg.get("mode")).isEqualTo("TENANT");
        assertThat(cfg.get("propertyId")).isEqualTo(h.getId().toString());
        assertThat(cfg.get("hotelCode")).isEqualTo("100245");
        verify(hotelRepo, never()).findFirstByBookingEngineSlugIgnoreCase(any());
    }

    @Test
    void privatePropertyOpensWithItsCodeButNotAnotherOne() {
        Hotel h = privateHotel();
        when(hotelRepo.findById(h.getId())).thenReturn(Optional.of(h));
        assertThat(controller.publicBookingEngineProperty(h.getId(), "", "100245").getStatusCode().value()).isEqualTo(200);
        assertThat(controller.publicBookingEngineProperty(h.getId(), "", "sacpri-house").getStatusCode().value()).isEqualTo(200);
        assertThat(controller.publicBookingEngineProperty(h.getId(), "", "100246").getStatusCode().value()).isEqualTo(404);
    }
}
