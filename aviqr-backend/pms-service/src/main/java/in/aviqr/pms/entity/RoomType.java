package in.aviqr.pms.entity;

import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.CreationTimestamp;
import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

/** Rate/category master. hotel-service's Room.roomType (a plain string) is matched
 *  against {@link #name} to derive physical inventory for a given type. */
@Entity @Table(name="pms_room_types") @Getter @Setter @NoArgsConstructor @AllArgsConstructor @Builder
public class RoomType {
    @Id @GeneratedValue(strategy=GenerationType.UUID) private UUID id;
    @Column(nullable=false) private UUID hotelId;
    @Column(nullable=false) private String name;
    private String description;
    @Builder.Default private Integer maxOccupancy = 2;
    @Builder.Default private Boolean active = true;
    /** Guest-facing photos, in display order: the first is the cover. https URLs only
     *  (see RoomTypePhotos); shown by the public booking engine. */
    @Convert(converter=StringListJsonConverter.class) @Column(name="photo_urls", columnDefinition="text")
    private List<String> photoUrls;
    @CreationTimestamp private LocalDateTime createdAt;
}
