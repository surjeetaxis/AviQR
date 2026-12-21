package in.aviqr.pms.service;

import java.net.URI;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;

/** Cleans the photo list a hotel saves for a room type before it is stored and shown
 *  to guests: https links only (no credentials in the URL), at most {@link #MAX_PHOTOS},
 *  each at most {@link #MAX_URL_LENGTH} characters, duplicates and blanks dropped,
 *  order kept (the first photo is the cover). */
public final class RoomTypePhotos {
    public static final int MAX_PHOTOS = 12;
    public static final int MAX_URL_LENGTH = 1000;

    private RoomTypePhotos() {}

    public static List<String> clean(List<String> urls) {
        if (urls == null) return new ArrayList<>();
        LinkedHashSet<String> kept = new LinkedHashSet<>();
        for (String raw : urls) {
            if (raw == null) continue;
            String url = raw.trim();
            if (url.isEmpty()) continue;
            if (url.length() > MAX_URL_LENGTH || !isPublicHttps(url))
                throw new IllegalArgumentException("Photo links must be https:// image URLs");
            kept.add(url);
        }
        if (kept.size() > MAX_PHOTOS)
            throw new IllegalArgumentException("A room type can have at most " + MAX_PHOTOS + " photos");
        return new ArrayList<>(kept);
    }

    private static boolean isPublicHttps(String url) {
        try {
            URI uri = URI.create(url);
            return "https".equalsIgnoreCase(uri.getScheme()) && uri.getHost() != null && uri.getRawUserInfo() == null;
        } catch (IllegalArgumentException e) {
            return false;
        }
    }
}
