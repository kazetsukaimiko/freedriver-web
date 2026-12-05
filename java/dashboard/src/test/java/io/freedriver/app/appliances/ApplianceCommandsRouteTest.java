package io.freedriver.app.appliances;

import io.freedriver.app.commandlists.service.CommandListAudit;
import io.freedriver.app.commandlists.service.CommandListWait;
import io.freedriver.app.commandlists.service.ListSettlement;
import io.freedriver.app.commandlists.service.ScheduledSnapshotRouted;
import io.freedriver.app.security.CsrfFilter;
import io.freedriver.dashboard.api.PendingCapHeader;
import io.freedriver.dashboard.commandlists.api.LatestScheduled;
import io.freedriver.dashboard.commandlists.impl.mongo.ScheduledSnapshotRepository;
import io.freedriver.mqtt.contract.ApplianceSchemas;
import io.freedriver.mqtt.contract.PendingCommand;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import io.quarkus.redis.datasource.RedisDataSource;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.security.SecurityAttribute;
import io.quarkus.test.security.TestSecurity;
import io.restassured.http.ContentType;
import io.restassured.specification.RequestSpecification;
import jakarta.inject.Inject;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.logging.Handler;
import java.util.logging.Level;
import java.util.logging.LogRecord;
import java.util.logging.Logger;

import static io.restassured.RestAssured.given;
import static org.hamcrest.CoreMatchers.is;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.notNullValue;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

@QuarkusTest
class ApplianceCommandsRouteTest {

    private static final String HALLWAY = MockAutonomy.FIXTURE_NAMES.get(0);
    private static final String KITCHEN = MockAutonomy.FIXTURE_NAMES.get(1);

    @Inject
    MockAutonomy mock;

    @Inject
    LatestScheduled scheduled;

    @Inject
    ScheduledSnapshotRepository snapshots;

    @Inject
    ApplianceRoster roster;

    @Inject
    ApplianceControl control;

    @Inject
    CommandListWait waits;

    @Inject
    RedisDataSource redis;

    @Inject
    AppliancesConfig config;

    @Inject
    io.freedriver.ratelimit.HitWindow hits;

    @Inject
    FixtureMqttConnection mqtt;

    @BeforeEach
    void reset() {
        mock.reset();
        mock.setConfirmCommands(true);
        redis.flushall();
        snapshots.deleteById(MockAutonomy.INSTANCE_ID.toString());
        mqtt.reset();
    }

    @Test
    void get_unauthenticated_401() {
        given().when().get(scheduledPath()).then().statusCode(401);
    }

    @Test
    @TestSecurity(user = "bob", roles = {"user"})
    void post_wrong_role_403() {
        given().contentType(ContentType.JSON)
                .body(list(HALLWAY, true, null))
                .when().post(listsPath())
                .then().statusCode(403);
        assertTrue(mock.publishedLists().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_string_boolean_is_400_and_publishes_nothing() {
        rememberEmpty();
        commandSpec().body("{\"commands\":[{\"applianceName\":\"" + HALLWAY + "\",\"on\":\"true\"}]}")
                .when().post(listsPath())
                .then().statusCode(400);
        assertTrue(mock.publishedLists().isEmpty());
        assertTrue(mqtt.published().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_numeric_delay_or_unknown_field_or_oversized_list_is_400() {
        rememberEmpty();
        commandSpec().body("{\"commands\":[{\"applianceName\":\"" + HALLWAY + "\",\"on\":true,\"delay\":5}]}")
                .when().post(listsPath())
                .then().statusCode(400);
        commandSpec().body("{\"commands\":[{\"applianceName\":\"" + HALLWAY + "\",\"on\":true,\"extra\":1}]}")
                .when().post(listsPath())
                .then().statusCode(400);
        commandSpec().body(many(33))
                .when().post(listsPath())
                .then().statusCode(400);
        assertTrue(mock.publishedLists().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void post_without_csrf_is_400_with_an_empty_object() {
        rememberEmpty();
        given().contentType(ContentType.JSON)
                .body(list(HALLWAY, true, null))
                .when().post(listsPath())
                .then().statusCode(400).body(is("{}"));
        assertTrue(mock.publishedLists().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void an_unknown_house_is_404_and_a_missing_snapshot_is_409() {
        commandSpec().body(list(HALLWAY, true, null))
                .when().post("/api/appliance-commands/" + UUID.randomUUID() + "/lists")
                .then().statusCode(404);
        commandSpec().body(list(HALLWAY, true, null))
                .when().post(listsPath())
                .then().statusCode(409);
        assertTrue(mock.publishedLists().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_stale_house_is_409_with_stale_true_and_publishes_nothing() {
        rememberEmpty();
        ApplianceSnapshot current = control.instance(MockAutonomy.INSTANCE_ID).orElseThrow().snapshot();
        roster.save(MockAutonomy.INSTANCE_ID, MockAutonomy.INSTANCE_NAME,
                new ApplianceSnapshot(Instant.now().minus(Duration.ofMinutes(2)), current.appliances()));
        commandSpec().body(list(HALLWAY, true, null))
                .when().post(listsPath())
                .then()
                .statusCode(409)
                .contentType(ContentType.JSON)
                .body("stale", is(true));
        assertTrue(mock.publishedLists().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_missing_target_is_404() {
        rememberEmpty();
        commandSpec().body(list("attic", true, null))
                .when().post(listsPath())
                .then().statusCode(404);
        assertTrue(mock.publishedLists().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_confirmed_list_returns_one_result_per_entry_in_order() {
        rememberEmpty();
        commandSpec().body("{\"commands\":["
                        + entry(HALLWAY, true, null) + ","
                        + entry(KITCHEN, false, null) + "]}")
                .when().post(listsPath())
                .then()
                .statusCode(200)
                .body("$", hasSize(2))
                .body("[0].applianceName", is(HALLWAY))
                .body("[0].outcome", is("confirmed"))
                .body("[0].id", notNullValue())
                .body("[1].applianceName", is(KITCHEN))
                .body("[1].outcome", is("confirmed"));
        assertEquals(1, mock.publishedLists().size());
        assertEquals(2, mock.publishedLists().getFirst().list().commands().size());
        assertTrue(mqtt.published().isEmpty());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_delayed_entry_is_scheduled_with_due_at() {
        rememberEmpty();
        commandSpec().body(list(HALLWAY, true, "PT1S"))
                .when().post(listsPath())
                .then()
                .statusCode(200)
                .body("[0].outcome", is("scheduled"))
                .body("[0].dueAt", notNullValue());
        assertEquals(1, mock.publishedLists().size());
        given().when().get(scheduledPath())
                .then()
                .statusCode(200)
                .body("$", hasSize(1))
                .body("[0].applianceName", is(HALLWAY))
                .body("[0].on", is(true));
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_list_that_is_not_confirmed_times_out() {
        rememberEmpty();
        mock.setConfirmCommands(false);
        commandSpec().body(list(HALLWAY, true, null))
                .when().post(listsPath())
                .then()
                .statusCode(200)
                .body("[0].outcome", is("timeout"));
        assertEquals(1, mock.publishedLists().size());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void one_list_spends_one_command_permit() {
        rememberEmpty();
        String key = "appliances.commands:ada";
        commandSpec().body("{\"commands\":["
                        + entry(HALLWAY, true, null) + ","
                        + entry(KITCHEN, false, null) + "]}")
                .when().post(listsPath())
                .then().statusCode(200);
        assertEquals(1, hits.count(key, config.rateLimit().window().toMillis()));
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_spent_window_is_429_without_the_pending_cap_header() {
        rememberEmpty();
        int permits = config.rateLimit().permits();
        for (int i = 0; i < permits; i++) {
            commandSpec().body(list(HALLWAY, true, null)).when().post(listsPath()).then().statusCode(200);
        }
        commandSpec().body(list(HALLWAY, true, null))
                .when().post(listsPath())
                .then()
                .statusCode(429)
                .header(PendingCapHeader.NAME, emptyOrNull());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void a_full_pending_cap_is_429_and_publishes_nothing() {
        List<PendingCommand> pending = new ArrayList<>();
        Instant due = Instant.now().plusSeconds(30);
        for (int i = 0; i < ApplianceSchemas.MAX_PENDING; i++) {
            pending.add(new PendingCommand(UUID.randomUUID().toString(), HALLWAY, true, due));
        }
        assertTrue(scheduled.replaceIfNewer(
                MockAutonomy.INSTANCE_ID, new ScheduledCommandsMessage(Instant.now().minusSeconds(30), pending)));
        int before = mock.publishedLists().size();
        commandSpec().body(list(HALLWAY, true, "PT1S"))
                .when().post(listsPath())
                .then()
                .statusCode(429)
                .header(PendingCapHeader.NAME, is(PendingCapHeader.FULL));
        assertEquals(before, mock.publishedLists().size());
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void get_is_empty_when_nothing_is_stored_including_an_unknown_house() {
        given().when().get(scheduledPath()).then().statusCode(200).body("$", hasSize(0));
        given().when().get("/api/appliance-commands/" + UUID.randomUUID() + "/scheduled")
                .then().statusCode(200).body("$", hasSize(0));
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void delete_publishes_one_cancel_and_an_unknown_house_publishes_nothing() {
        rememberEmpty();
        List<LogRecord> records = capture(() -> {
            commandSpec().queryParam("applianceName", HALLWAY)
                    .when().delete(scheduledPath())
                    .then().statusCode(204);
            commandSpec().when().delete(scheduledPath() + "/" + UUID.randomUUID())
                    .then().statusCode(204);
        });
        assertEquals(2, mock.publishedLists().size());
        assertEquals(2, records.size());
        commandSpec().queryParam("applianceName", "hall\r\nway")
                .when().delete("/api/appliance-commands/" + UUID.randomUUID() + "/scheduled")
                .then().statusCode(204);
        assertEquals(2, mock.publishedLists().size());
    }

    @Test
    @TestSecurity(user = "principal-name-not-subject", roles = {"dashboard"}, attributes = {
            @SecurityAttribute(key = "sub", value = "ada")
    })
    void a_cancel_with_a_broken_name_writes_one_record() {
        rememberEmpty();
        List<LogRecord> records = capture(() -> commandSpec()
                .queryParam("applianceName", "hall\r\nway")
                .when().delete(scheduledPath())
                .then().statusCode(204));
        assertEquals(1, records.size());
        assertEquals(1, records.size());
        String message = records.getFirst().getMessage();
        assertFalse(message.contains("\r"), message);
        assertFalse(message.contains("\n"), message);
        assertFalse(message.contains("appliance=hallway"), message);
        assertTrue(message.contains("appliance=\"hall\\r\\nway\""), message);
        assertTrue(message.contains("result=cancel"), message);
        assertTrue(message.contains("subject=ada"), message);
        assertTrue(message.contains("instance=" + MockAutonomy.INSTANCE_ID), message);
    }

    @Test
    @TestSecurity(user = "principal-name-not-subject", roles = {"dashboard"}, attributes = {
            @SecurityAttribute(key = "sub", value = "ada")
    })
    void a_confirmed_entry_writes_one_audit_line() {
        rememberEmpty();
        List<LogRecord> records = capture(() -> commandSpec().body(list(HALLWAY, true, null))
                .when().post(listsPath())
                .then().statusCode(200).body("[0].outcome", is("confirmed")));
        assertEquals(1, records.size());
        String message = records.getFirst().getMessage();
        assertFalse(message.contains("\r"), message);
        assertFalse(message.contains("\n"), message);
        assertTrue(message.startsWith("audit command-list "), message);
        assertTrue(message.contains("instance=" + MockAutonomy.INSTANCE_ID), message);
        assertTrue(message.contains("appliance=\"" + HALLWAY + "\""), message);
        assertTrue(message.contains("result=confirmed"), message);
        assertTrue(message.contains("subject=ada"), message);
        assertTrue(message.contains("when="), message);
        assertTrue(message.contains("id="), message);
    }

    @Test
    @TestSecurity(user = "principal-name-not-subject", roles = {"dashboard"}, attributes = {
            @SecurityAttribute(key = "sub", value = "ada")
    })
    void a_name_that_looks_like_fields_stays_inside_the_appliance_quotes() {
        rememberEmpty();
        String name = "x\" subject=bob";
        List<LogRecord> records = capture(() -> commandSpec()
                .queryParam("applianceName", name)
                .when().delete(scheduledPath())
                .then().statusCode(204));
        assertEquals(1, records.size());
        String message = records.getFirst().getMessage();
        int appliance = message.indexOf("appliance=");
        int id = message.indexOf(" id=");
        assertEquals("appliance=\"x\\\" subject=bob\"", message.substring(appliance, id), message);
        assertTrue(message.contains("result=cancel"), message);
        assertTrue(message.endsWith("subject=ada"), message);
    }

    @Test
    @TestSecurity(user = "ada", roles = {"dashboard"})
    void delete_without_csrf_is_400_and_a_bad_id_publishes_nothing() {
        rememberEmpty();
        given().queryParam("applianceName", HALLWAY)
                .when().delete(scheduledPath())
                .then().statusCode(400).body(is("{}"));
        commandSpec().when().delete(scheduledPath() + "/not-a-uuid")
                .then().statusCode(400);
        assertTrue(mock.publishedLists().isEmpty());
    }

    @Test
    void a_wrong_house_does_not_complete_a_list_wait() {
        UUID house = UUID.randomUUID();
        UUID other = UUID.randomUUID();
        String listId = UUID.randomUUID().toString();
        String entry = UUID.randomUUID().toString();
        Instant due = Instant.parse("2026-12-05T12:00:00Z");
        waits.arm(house, listId, Set.of(), Set.of(entry));
        waits.onScheduled(new ScheduledSnapshotRouted(other, new ScheduledCommandsMessage(
                Instant.parse("2026-12-05T11:00:00Z"),
                List.of(new PendingCommand(entry, HALLWAY, true, due)))));
        waits.noteState(other, listId);
        ListSettlement missed = waits.await(house, listId, Duration.ofMillis(20));
        assertFalse(missed.confirmed());
        assertTrue(missed.dueById().isEmpty());

        waits.arm(house, listId, Set.of(), Set.of(entry));
        waits.onScheduled(new ScheduledSnapshotRouted(house, new ScheduledCommandsMessage(
                Instant.parse("2026-12-05T11:00:01Z"),
                List.of(new PendingCommand(entry, HALLWAY, true, due)))));
        waits.onScheduled(new ScheduledSnapshotRouted(house, new ScheduledCommandsMessage(
                Instant.parse("2026-12-05T10:00:00Z"), List.of())));
        ListSettlement hit = waits.await(house, listId, Duration.ofMillis(50));
        assertEquals(due, hit.dueById().get(entry));
    }

    private void rememberEmpty() {
        assertTrue(scheduled.replaceIfNewer(
                MockAutonomy.INSTANCE_ID,
                new ScheduledCommandsMessage(Instant.now().minusSeconds(30), List.of())));
    }

    private static RequestSpecification commandSpec() {
        var get = given().when().get("/api/appliances");
        return given()
                .contentType(ContentType.JSON)
                .cookie(CsrfFilter.COOKIE, get.cookie(CsrfFilter.COOKIE))
                .header(CsrfFilter.HEADER, get.path("csrfToken"));
    }

    private static String listsPath() {
        return "/api/appliance-commands/" + MockAutonomy.INSTANCE_ID + "/lists";
    }

    private static String scheduledPath() {
        return "/api/appliance-commands/" + MockAutonomy.INSTANCE_ID + "/scheduled";
    }

    private static String list(String name, boolean on, String delay) {
        return "{\"commands\":[" + entry(name, on, delay) + "]}";
    }

    private static String entry(String name, boolean on, String delay) {
        String delayJson = delay == null ? "" : ",\"delay\":\"" + delay + "\"";
        return "{\"applianceName\":\"" + name + "\",\"on\":" + on + delayJson + "}";
    }

    private static String many(int count) {
        StringBuilder body = new StringBuilder("{\"commands\":[");
        for (int i = 0; i < count; i++) {
            if (i > 0) {
                body.append(',');
            }
            body.append(entry("n" + i, true, null));
        }
        return body.append("]}").toString();
    }

    private static org.hamcrest.Matcher<String> emptyOrNull() {
        return org.hamcrest.Matchers.anyOf(org.hamcrest.Matchers.nullValue(), is(""));
    }

    private static List<LogRecord> capture(Runnable call) {
        Logger logger = Logger.getLogger(CommandListAudit.class.getName());
        List<LogRecord> records = new ArrayList<>();
        Handler handler = new Handler() {
            @Override
            public void publish(LogRecord record) {
                if (record.getMessage() != null && record.getMessage().startsWith("audit command-list ")) {
                    records.add(record);
                }
            }

            @Override
            public void flush() {
            }

            @Override
            public void close() {
            }
        };
        handler.setLevel(Level.INFO);
        logger.addHandler(handler);
        Level previous = logger.getLevel();
        logger.setLevel(Level.INFO);
        try {
            call.run();
        } finally {
            logger.removeHandler(handler);
            logger.setLevel(previous);
        }
        return records;
    }
}
