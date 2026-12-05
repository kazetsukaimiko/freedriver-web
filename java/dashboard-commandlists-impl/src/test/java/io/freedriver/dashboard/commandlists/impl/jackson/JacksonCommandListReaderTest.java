package io.freedriver.dashboard.commandlists.impl.jackson;

import io.freedriver.mqtt.contract.ApplianceSchemas;
import io.quarkus.test.junit.QuarkusTest;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static io.restassured.RestAssured.given;
import static org.junit.jupiter.api.Assertions.assertEquals;

/** Strict tokens and the #755 limits, through a POST the reader and {@code @Valid} answer. */
@QuarkusTest
class JacksonCommandListReaderTest {

    @Test
    void a_list_keeps_an_immediate_entry_and_a_delayed_entry() {
        assertEquals("hallway:true:null:true;porch:false:PT0S:true;lamp:true:PT5M:false", postOk("""
                {"commands":[
                  {"applianceName":"hallway","on":true},
                  {"applianceName":"porch","on":false,"delay":"PT0S"},
                  {"applianceName":"lamp","on":true,"delay":"PT5M"}
                ]}"""));
        assertEquals("hallway:true:null:true", postOk("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":null}]}"""));
    }

    @Test
    void a_string_boolean_a_numeric_delay_and_an_unknown_field_are_refused() {
        refused("""
                {"commands":[{"applianceName":"hallway","on":"true"}]}""");
        refused("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":5}]}""");
        refused("""
                {"commands":[{"applianceName":"hallway","on":1}]}""");
        refused("""
                {"commands":[{"applianceName":"hallway","on":true,"extra":1}]}""");
        refused("""
                {"commands":[{"applianceName":"hallway","on":true}],"listId":"x"}""");
    }

    @Test
    void a_body_outside_the_limits_is_refused() {
        refused("""
                {"commands":[]}""");
        refused(listOf(33));
        assertEquals(names(32), postOk(listOf(32)));
        refused("""
                {"commands":[{"applianceName":"","on":true}]}""");
        refused("""
                {"commands":[{"applianceName":"%s","on":true}]}"""
                .formatted("n".repeat(ApplianceSchemas.NAME_MAX + 1)));
        assertEquals("n".repeat(ApplianceSchemas.NAME_MAX) + ":true:null:true", postOk("""
                {"commands":[{"applianceName":"%s","on":true}]}"""
                .formatted("n".repeat(ApplianceSchemas.NAME_MAX))));
        refused("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":"PT0.5S"}]}""");
        refused("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":"PT86401S"}]}""");
        assertEquals("hallway:true:PT24H:false", postOk("""
                {"commands":[{"applianceName":"hallway","on":true,"delay":"PT86400S"}]}"""));
        refused("""
                {"commands":[
                  {"applianceName":"hallway","on":true},
                  {"applianceName":"hallway","on":false,"delay":"PT0S"}
                ]}""");
        refused("""
                {"commands":[
                  {"applianceName":"hallway","on":true,"delay":"PT1S"},
                  {"applianceName":"hallway","on":false,"delay":"PT1S"}
                ]}""");
        assertEquals("hallway:true:PT1S:false;hallway:false:PT2S:false;porch:true:PT1S:false", postOk("""
                {"commands":[
                  {"applianceName":"hallway","on":true,"delay":"PT1S"},
                  {"applianceName":"hallway","on":false,"delay":"PT2S"},
                  {"applianceName":"porch","on":true,"delay":"PT1S"}
                ]}"""));
    }

    private static String postOk(String json) {
        return given()
                .contentType("application/json")
                .body(json)
                .post("/command-list-probe")
                .then()
                .statusCode(200)
                .extract()
                .asString();
    }

    private static void refused(String json) {
        given()
                .contentType("application/json")
                .body(json)
                .post("/command-list-probe")
                .then()
                .statusCode(400);
    }

    private static String names(int count) {
        List<String> entries = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            entries.add("a" + i + ":true:null:true");
        }
        return String.join(";", entries);
    }

    private static String listOf(int count) {
        List<String> entries = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            entries.add("{\"applianceName\":\"a" + i + "\",\"on\":true}");
        }
        return "{\"commands\":[" + String.join(",", entries) + "]}";
    }
}
