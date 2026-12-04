package io.freedriver.dashboard.commandlists.impl.mongo;

import io.freedriver.mqtt.contract.PendingCommand;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import io.quarkus.mongodb.panache.common.MongoEntity;
import org.bson.codecs.pojo.annotations.BsonId;

import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;

/**
 * One house's latest scheduled snapshot. {@code _id} is the instance id, so a house has one document.
 */
@MongoEntity(collection = ScheduledSnapshotDocument.COLLECTION)
public class ScheduledSnapshotDocument {

    static final String COLLECTION = "scheduled-snapshots";

    @BsonId
    public String id;
    public Instant publishedAt;
    public List<StoredPending> pending;

    /** One pending command as stored. BSON Date keeps milliseconds. */
    public static class StoredPending {
        public String id;
        public String target;
        public Boolean state;
        public Instant dueAt;
    }

    static ScheduledSnapshotDocument of(String instanceId, ScheduledCommandsMessage message) {
        ScheduledSnapshotDocument document = new ScheduledSnapshotDocument();
        document.id = instanceId;
        document.publishedAt = millis(message.publishedAt());
        document.pending = new ArrayList<>();
        for (PendingCommand command : message.pending()) {
            StoredPending stored = new StoredPending();
            stored.id = command.id();
            stored.target = command.target();
            stored.state = command.state();
            stored.dueAt = millis(command.dueAt());
            document.pending.add(stored);
        }
        return document;
    }

    ScheduledCommandsMessage message() {
        List<PendingCommand> commands = new ArrayList<>();
        if (pending != null) {
            for (StoredPending stored : pending) {
                commands.add(new PendingCommand(stored.id, stored.target, stored.state, stored.dueAt));
            }
        }
        return new ScheduledCommandsMessage(publishedAt, commands);
    }

    /** BSON Date drops nanoseconds, so the stored instant and the filter share millisecond precision. */
    static Instant millis(Instant instant) {
        return instant.truncatedTo(ChronoUnit.MILLIS);
    }
}
