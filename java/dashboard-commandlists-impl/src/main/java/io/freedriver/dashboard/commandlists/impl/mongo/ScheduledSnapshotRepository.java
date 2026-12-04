package io.freedriver.dashboard.commandlists.impl.mongo;

import com.mongodb.MongoException;
import com.mongodb.MongoWriteException;
import com.mongodb.client.model.ReplaceOptions;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import io.quarkus.mongodb.panache.PanacheMongoRepositoryBase;
import jakarta.enterprise.context.ApplicationScoped;

import java.time.Instant;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

import static com.mongodb.client.model.Filters.and;
import static com.mongodb.client.model.Filters.eq;
import static com.mongodb.client.model.Filters.lt;

/**
 * {@code scheduled-snapshots}. One document per house, keyed by the instance id.
 */
@ApplicationScoped
public class ScheduledSnapshotRepository implements PanacheMongoRepositoryBase<ScheduledSnapshotDocument, String> {

    private static final int DUPLICATE_KEY = 11000;

    /**
     * Stores {@code message} when the house has no document, or when its {@code publishedAt} is
     * strictly later than the stored one. The filter is {@code {_id, publishedAt: {$lt: incoming}}}
     * with upsert. A miss on an existing {@code _id} tries to insert and raises duplicate key 11000,
     * which means the stored snapshot is newer or equal, so this call leaves it unchanged.
     *
     * @return true when this call stored {@code message}
     */
    public boolean replaceIfNewer(UUID instanceId, ScheduledCommandsMessage message) {
        Objects.requireNonNull(instanceId, "instanceId");
        Objects.requireNonNull(message, "message");
        Objects.requireNonNull(message.publishedAt(), "message.publishedAt()");
        Objects.requireNonNull(message.pending(), "message.pending()");
        Instant publishedAt = ScheduledSnapshotDocument.millis(message.publishedAt());
        ScheduledSnapshotDocument document = ScheduledSnapshotDocument.of(instanceId.toString(), message);
        try {
            var result = mongoCollection().replaceOne(
                    and(eq("_id", document.id), lt("publishedAt", publishedAt)),
                    document,
                    new ReplaceOptions().upsert(true));
            return result.getUpsertedId() != null || result.getMatchedCount() > 0;
        } catch (MongoWriteException ex) {
            if (ex.getError().getCode() == DUPLICATE_KEY) {
                return false;
            }
            throw ex;
        } catch (MongoException ex) {
            if (ex.getCode() == DUPLICATE_KEY) {
                return false;
            }
            throw ex;
        }
    }

    /** The stored snapshot, or empty when the house has none. */
    public Optional<ScheduledCommandsMessage> latest(UUID instanceId) {
        Objects.requireNonNull(instanceId, "instanceId");
        return findByIdOptional(instanceId.toString()).map(ScheduledSnapshotDocument::message);
    }

    /** Documents whose {@code _id} is this instance id. The key is unique, so the count is 0 or 1. */
    public long documents(UUID instanceId) {
        Objects.requireNonNull(instanceId, "instanceId");
        return mongoCollection().countDocuments(eq("_id", instanceId.toString()));
    }
}
