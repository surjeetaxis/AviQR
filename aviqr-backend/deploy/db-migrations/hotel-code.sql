-- database: aviqr_hotel
-- Short public hotel numbers (100001, 100002, ...) for links like bm.aviqr.com/stay/100245.
-- Existing hotels are numbered in sign-up order; new hotels get the next number by default. Idempotent.
CREATE SEQUENCE IF NOT EXISTS hotel_code_seq START WITH 100001;
ALTER TABLE hotels ADD COLUMN IF NOT EXISTS hotel_code BIGINT;
WITH ordered AS (SELECT id, row_number() OVER (ORDER BY created_at NULLS FIRST, id) AS n FROM hotels WHERE hotel_code IS NULL) UPDATE hotels h SET hotel_code = (SELECT GREATEST(COALESCE(MAX(hotel_code), 100000), 100000) FROM hotels) + ordered.n FROM ordered WHERE h.id = ordered.id;
SELECT setval('hotel_code_seq', GREATEST((SELECT COALESCE(MAX(hotel_code), 100000) FROM hotels), 100000));
ALTER TABLE hotels ALTER COLUMN hotel_code SET DEFAULT nextval('hotel_code_seq');
CREATE UNIQUE INDEX IF NOT EXISTS hotels_hotel_code_key ON hotels (hotel_code);
