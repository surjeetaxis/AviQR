package in.aviqr.pms.entity;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.AttributeConverter;
import jakarta.persistence.Converter;
import java.util.ArrayList;
import java.util.List;

/** Stores a short list of strings (e.g. photo URLs) as a JSON array in one text column. */
@Converter
public class StringListJsonConverter implements AttributeConverter<List<String>, String> {
    private static final ObjectMapper MAPPER = new ObjectMapper();
    private static final TypeReference<List<String>> TYPE = new TypeReference<>() {};

    @Override public String convertToDatabaseColumn(List<String> values) {
        if (values == null || values.isEmpty()) return null;
        try { return MAPPER.writeValueAsString(values); }
        catch (Exception e) { throw new IllegalArgumentException("Could not store list", e); }
    }

    @Override public List<String> convertToEntityAttribute(String json) {
        if (json == null || json.isBlank()) return new ArrayList<>();
        try { return new ArrayList<>(MAPPER.readValue(json, TYPE)); }
        catch (Exception e) { return new ArrayList<>(); }
    }
}
