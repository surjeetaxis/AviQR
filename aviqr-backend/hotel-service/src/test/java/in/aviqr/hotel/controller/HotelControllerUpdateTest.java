package in.aviqr.hotel.controller;

import in.aviqr.hotel.entity.Hotel;
import in.aviqr.hotel.repository.HotelRepository;
import in.aviqr.hotel.service.HotelAccessService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;

import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
class HotelControllerUpdateTest {

    @Mock HotelRepository hotelRepo;
    @Mock HotelAccessService accessService;
    @InjectMocks HotelController controller;

    private final UUID id = UUID.randomUUID();
    private Hotel stored;

    @BeforeEach
    void setUp() {
        stored = Hotel.builder().id(id).name("Sacpri House").city("Manali").totalRooms(4).build();
        when(hotelRepo.findById(id)).thenReturn(Optional.of(stored));
        when(hotelRepo.save(any(Hotel.class))).thenAnswer(inv -> inv.getArgument(0));
        when(accessService.hasAccess(id, "owner", "HOTEL")).thenReturn(true);
    }

    private Hotel request() { return Hotel.builder().name("Sacpri House").build(); }

    @Test
    void savesRoomCountAndCity() {
        Hotel req = request(); req.setTotalRooms(3); req.setCity(" Haripur ");
        var res = controller.updateHotel(id, req, "owner", "HOTEL");
        assertThat(res.getStatusCode().value()).isEqualTo(200);
        assertThat(stored.getTotalRooms()).isEqualTo(3);
        assertThat(stored.getCity()).isEqualTo("Haripur");
    }

    @Test
    void leavesRoomCountAndCityAloneWhenNotSent() {
        Hotel req = request(); req.setTotalRooms(null); req.setCity(null);
        controller.updateHotel(id, req, "owner", "HOTEL");
        assertThat(stored.getTotalRooms()).isEqualTo(4);
        assertThat(stored.getCity()).isEqualTo("Manali");
    }

    @Test
    void rejectsImpossibleRoomCount() {
        Hotel req = request(); req.setTotalRooms(-1);
        var res = controller.updateHotel(id, req, "owner", "HOTEL");
        assertThat(res.getStatusCode().value()).isEqualTo(400);
        assertThat(stored.getTotalRooms()).isEqualTo(4);
        verify(hotelRepo, never()).save(any());
    }

    @Test
    void forbiddenWithoutAccess() {
        Hotel req = request(); req.setTotalRooms(3);
        var res = controller.updateHotel(id, req, "stranger", "HOTEL");
        assertThat(res.getStatusCode().value()).isEqualTo(403);
        assertThat(stored.getTotalRooms()).isEqualTo(4);
    }
}
