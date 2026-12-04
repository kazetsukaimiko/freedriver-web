package io.freedriver.dashboard.commandlists.impl.jackson;

import io.freedriver.dashboard.model.api.ApplianceCommandListRequest;
import io.freedriver.mqtt.contract.ApplianceSchemas;
import org.junit.jupiter.api.Test;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Strict tokens and the #755 limits, against {@link JacksonCommandListReader}. */
class JacksonCommandListReaderTest {

    private final JacksonCommandListReader reader = new JacksonCommandListReader();

    @Test
    void a_list_keeps_an_immediate_entry_and_a_delayed_entry() {
        ApplianceCommandListRequest body = read("""
                {"commands":[
                  {"applianceName":"hallway","on":true},
                  {"applianceName":"porch","on":false,"delay":"PT0S"},
                  {"applianceName":"lamp","on":true,"delay":"PT5M"}
                ]}""");
        assertTrue(body.commands().get(0).immediate());
        assertNull(body.commands().get(0).delay());
        assertEquals(Duration.ZERO, body.commands().get(1).delay());
        assertEquals(Duration.ofMinutes(5), body.commands().get(2).delay());
        ApplianceCommandListRequest nullDelay = read("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":null}]}""");
        assertNull(nullDelay.commands().get(0).delay());
        assertTrue(nullDelay.commands().get(0).immediate());
    }

    @Test
    void a_string_boolean_a_numeric_delay_and_an_unknown_field_are_refused() {
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"hallway","on":"true"}]}"""));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":5}]}"""));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"hallway","on":1}]}"""));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"hallway","on":true,"extra":1}]}"""));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"hallway","on":true}],"listId":"x"}"""));
    }

    @Test
    void a_body_outside_the_limits_is_refused() {
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[]}"""));
        assertThrows(InvalidCommandListException.class, () -> read(listOf(33)));
        read(listOf(32));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"","on":true}]}"""));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"%s","on":true}]}"""
                .formatted("n".repeat(ApplianceSchemas.NAME_MAX + 1))));
        read("""
                {"commands":[{"applianceName":"%s","on":true}]}"""
                .formatted("n".repeat(ApplianceSchemas.NAME_MAX)));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":"PT0.5S"}]}"""));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":"PT86401S"}]}"""));
        read("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":"PT86400S"}]}""");
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[
                  {"applianceName":"hallway","on":true},
                  {"applianceName":"hallway","on":false,"delay":"PT0S"}
                ]}"""));
        assertThrows(InvalidCommandListException.class, () -> read("""
                {"commands":[
                  {"applianceName":"hallway","on":true,"delay":"PT1S"},
                  {"applianceName":"hallway","on":false,"delay":"PT1S"}
                ]}"""));
        read("""
                {"commands":[
                  {"applianceName":"hallway","on":true,"delay":"PT1S"},
                  {"applianceName":"hallway","on":false,"delay":"PT2S"},
                  {"applianceName":"porch","on":true,"delay":"PT1S"}
                ]}""");
    }

    private ApplianceCommandListRequest read(String json) {
        return reader.read(new ByteArrayInputStream(json.getBytes(StandardCharsets.UTF_8)));
    }

    private static String listOf(int count) {
        List<String> entries = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            entries.add("{\"applianceName\":\"a" + i + "\",\"on\":true}");
        }
        return "{\"commands\":[" + String.join(",", entries) + "]}";
    }
}
