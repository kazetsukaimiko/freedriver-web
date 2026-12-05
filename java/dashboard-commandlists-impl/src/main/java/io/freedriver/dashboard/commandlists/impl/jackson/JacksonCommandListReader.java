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
import jakarta.annotation.Priority;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.ws.rs.BadRequestException;
import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.Priorities;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.MultivaluedMap;
import jakarta.ws.rs.ext.MessageBodyReader;
import jakarta.ws.rs.ext.Provider;

import java.io.InputStream;
import java.lang.annotation.Annotation;
import java.lang.reflect.Type;
import java.time.Duration;
import java.time.format.DateTimeParseException;

/**
 * Reads a list POST body the way {@code ApplianceJson} reads a command list: scalar coercion off,
 * unknown properties fail, and {@code delay} is a JSON string parsed with {@link Duration#parse}.
 * The #755 limits stay on the route's {@code @Valid}. A body this reader refuses is a
 * {@link BadRequestException}.
 */
@Provider
@ApplicationScoped
@Consumes(MediaType.APPLICATION_JSON)
@Priority(Priorities.ENTITY_CODER - 1)
public class JacksonCommandListReader implements MessageBodyReader<ApplianceCommandListRequest> {

    private static final ObjectMapper JSON = mapper();

    @Override
    public boolean isReadable(Class<?> type, Type genericType, Annotation[] annotations, MediaType mediaType) {
        return type == ApplianceCommandListRequest.class;
    }

    @Override
    public ApplianceCommandListRequest readFrom(Class<ApplianceCommandListRequest> type, Type genericType,
                                                Annotation[] annotations, MediaType mediaType,
                                                MultivaluedMap<String, String> httpHeaders,
                                                InputStream entityStream) {
        try {
            return JSON.readValue(entityStream, ApplianceCommandListRequest.class);
        } catch (BadRequestException ex) {
            throw ex;
        } catch (Exception ex) {
            throw new BadRequestException(ex.getMessage(), ex);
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
