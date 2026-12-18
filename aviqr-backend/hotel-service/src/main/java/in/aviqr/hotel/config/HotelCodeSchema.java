package in.aviqr.hotel.config;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/**
 * Gives every hotel a short number (hotels.hotel_code, from 100001) and makes new hotels get the next one
 * automatically. Same SQL as deploy/db-migrations/hotel-code.sql, and safe to run on every start: production
 * applies the migration before restarting, and this covers local databases built by ddl-auto=update.
 */
@Component @RequiredArgsConstructor @Slf4j
public class HotelCodeSchema implements ApplicationRunner {
    static final String[] SQL = {
        "CREATE SEQUENCE IF NOT EXISTS hotel_code_seq START WITH 100001",
        "ALTER TABLE hotels ADD COLUMN IF NOT EXISTS hotel_code BIGINT",
        "WITH ordered AS (SELECT id, row_number() OVER (ORDER BY created_at NULLS FIRST, id) AS n FROM hotels WHERE hotel_code IS NULL) "
            + "UPDATE hotels h SET hotel_code = (SELECT GREATEST(COALESCE(MAX(hotel_code), 100000), 100000) FROM hotels) + ordered.n "
            + "FROM ordered WHERE h.id = ordered.id",
        "SELECT setval('hotel_code_seq', GREATEST((SELECT COALESCE(MAX(hotel_code), 100000) FROM hotels), 100000))",
        "ALTER TABLE hotels ALTER COLUMN hotel_code SET DEFAULT nextval('hotel_code_seq')",
        "CREATE UNIQUE INDEX IF NOT EXISTS hotels_hotel_code_key ON hotels (hotel_code)",
    };

    private final JdbcTemplate jdbc;

    @Override
    public void run(ApplicationArguments args) {
        try {
            for (String sql : SQL) jdbc.execute(sql);
        } catch (Exception e) {
            // Never block startup: production's migration has already done this.
            log.warn("Hotel code schema check skipped: {}", e.getMessage());
        }
    }
}
