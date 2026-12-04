package io.freedriver.dashboard.commandlists.impl.jackson;

import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.databind.DeserializationContext;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonDeserializer;
import com.fasterxml.jackson.databind.JsonMappingException;
import com.fasterxml.jackson.databind.MapperFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.module.SimpleModule;
import io.freedriver.dashboard.model.api.ApplianceCommandListRequest;
import io.freedriver.mqtt.contract.ApplianceSchemas;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validation;
import jakarta.validation.Validator;

import java.io.InputStream;
import java.time.Duration;
import java.time.format.DateTimeParseException;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * Reads a list POST body the way {@code ApplianceJson} reads a command list: scalar coercion off,
 * unknown properties fail, and {@code delay} is a JSON string parsed with {@link Duration#parse}.
 * Bean Validation then applies the #755 limits. A refusal is {@link InvalidCommandListException}.
 */
@ApplicationScoped
public class JacksonCommandListReader {

    private static final ObjectMapper JSON = mapper();
    private static final Validator VALIDATOR = Validation.buildDefaultValidatorFactory().getValidator();

    public ApplianceCommandListRequest read(InputStream json) {
        Objects.requireNonNull(json, "json");
        try {
            ApplianceCommandListRequest parsed = JSON.readValue(json, ApplianceCommandListRequest.class);
            Set<ConstraintViolation<ApplianceCommandListRequest>> violations = VALIDATOR.validate(parsed);
            if (!violations.isEmpty()) {
                String detail = violations.stream()
                        .map(violation -> violation.getPropertyPath() + " " + violation.getMessage())
                        .collect(Collectors.joining("; "));
                throw new InvalidCommandListException(detail);
            }
            return parsed;
        } catch (InvalidCommandListException ex) {
            throw ex;
        } catch (Exception ex) {
            throw new InvalidCommandListException(ex.getMessage(), ex);
        }
    }

    /**
     * {@link ApplianceSchemas#STRICT} with missing creator properties allowed and scalar coercion off.
     * A duration is a JSON string. A JSON null uses Jackson's null value and stays null.
     */
    private static ObjectMapper mapper() {
        ObjectMapper mapper = ApplianceSchemas.STRICT.copy();
        mapper.disable(DeserializationFeature.FAIL_ON_MISSING_CREATOR_PROPERTIES);
        mapper.disable(MapperFeature.ALLOW_COERCION_OF_SCALARS);
        SimpleModule time = new SimpleModule("command-list-delay");
        time.addDeserializer(Duration.class, new DurationTextReader());
        mapper.registerModule(time);
        return mapper;
    }

    /** Reads a duration with {@link Duration#parse(CharSequence)}. */
    static final class DurationTextReader extends JsonDeserializer<Duration> {

        @Override
        public Duration deserialize(JsonParser parser, DeserializationContext context) throws java.io.IOException {
            if (parser.currentToken() != JsonToken.VALUE_STRING) {
                throw context.wrongTokenException(parser, Duration.class, JsonToken.VALUE_STRING, "ISO-8601 duration");
            }
            String text = parser.getText();
            try {
                return Duration.parse(text);
            } catch (DateTimeParseException ex) {
                throw badText(context, text);
            }
        }

        private static JsonMappingException badText(DeserializationContext context, String text) {
            return context.weirdStringException(text, Duration.class, "ISO-8601 duration");
        }
    }
}
