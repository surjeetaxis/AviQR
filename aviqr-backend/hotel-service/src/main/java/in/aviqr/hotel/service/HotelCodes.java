package in.aviqr.hotel.service;

import java.util.Optional;

/** Hotel codes are the short numbers in links like /stay/100245. */
public final class HotelCodes {
    private HotelCodes() {}

    /** The code in a link segment, if it is all digits (6–12 of them). */
    public static Optional<Long> parse(String value) {
        if (value == null) return Optional.empty();
        String v = value.trim();
        if (!v.matches("[0-9]{6,12}")) return Optional.empty();
        return Optional.of(Long.parseLong(v));
    }
}
