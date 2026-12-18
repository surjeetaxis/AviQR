-- database: aviqr_pms
-- Guest-facing room photos per room type (JSON array of https URLs, first = cover),
-- shown by the public booking engine. Additive and nullable: existing rows have none.
ALTER TABLE pms_room_types ADD COLUMN IF NOT EXISTS photo_urls TEXT;
