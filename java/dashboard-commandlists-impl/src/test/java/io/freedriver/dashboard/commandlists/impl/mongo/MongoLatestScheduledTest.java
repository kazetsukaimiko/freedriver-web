package io.freedriver.dashboard.commandlists.impl.mongo;

import io.freedriver.mqtt.contract.PendingCommand;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.UUID;

import static com.mongodb.client.model.Filters.eq;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The scheduled snapshot store on the Dev Services Mongo container, also from a second instance. */
@QuarkusTest
class MongoLatestScheduledTest {

    private static final String PENDING_ID = "00000000-0000-4000-8000-000000000001";

    @Inject
    MongoLatestScheduled scheduled;

    @Inject
    ScheduledSnapshotRepository snapshots;

    @Test
    void an_older_snapshot_after_a_newer_one_leaves_one_document() {
        UUID house = UUID.randomUUID();
        Instant newerAt = Instant.parse("2026-11-22T15:04:05.123Z").truncatedTo(ChronoUnit.MILLIS);
        Instant olderAt = newerAt.minusSeconds(30);
        ScheduledCommandsMessage newer = message(newerAt, "hallway", true);
        ScheduledCommandsMessage older = message(olderAt, "porch", false);
        ScheduledCommandsMessage empty = new ScheduledCommandsMessage(newerAt.plusSeconds(10), List.of());

        assertTrue(scheduled.replaceIfNewer(house, newer));
        assertEquals(newer, scheduled.latest(house).orElseThrow());
        assertEquals(1, snapshots.mongoCollection().countDocuments(eq("_id", house.toString())));

        assertFalse(scheduled.replaceIfNewer(house, older));
        assertEquals(newer, scheduled.latest(house).orElseThrow());
        assertEquals(1, snapshots.mongoCollection().countDocuments(eq("_id", house.toString())));

        assertFalse(scheduled.replaceIfNewer(house, new ScheduledCommandsMessage(newerAt, List.of())));
        assertEquals(newer, scheduled.latest(house).orElseThrow());

        assertTrue(scheduled.replaceIfNewer(house, empty));
        assertEquals(empty, scheduled.latest(house).orElseThrow());
        assertFalse(scheduled.replaceIfNewer(house, newer));
        assertEquals(empty, scheduled.latest(house).orElseThrow());
        assertEquals(1, snapshots.mongoCollection().countDocuments(eq("_id", house.toString())));
    }

    @Test
    void a_second_replica_reads_the_stored_snapshot() {
        MongoLatestScheduled other = new MongoLatestScheduled(new ScheduledSnapshotRepository());
        UUID house = UUID.randomUUID();
        ScheduledCommandsMessage message = message(Instant.parse("2026-11-22T16:00:00Z"), "fridge", false);

        assertTrue(scheduled.replaceIfNewer(house, message));
        assertEquals(message, other.latest(house).orElseThrow());
        assertFalse(other.replaceIfNewer(house, message(message.publishedAt().minusSeconds(1), "fridge", true)));
        assertEquals(message, scheduled.latest(house).orElseThrow());
        assertEquals(1, snapshots.mongoCollection().countDocuments(eq("_id", house.toString())));
    }

    private static ScheduledCommandsMessage message(Instant publishedAt, String target, boolean state) {
        return new ScheduledCommandsMessage(publishedAt, List.of(
                new PendingCommand(PENDING_ID, target, state, publishedAt.plusSeconds(60))));
    }
}
