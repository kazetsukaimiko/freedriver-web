package io.freedriver.dashboard.commandlists.impl.mongo;

import io.freedriver.dashboard.commandlists.api.LatestScheduled;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;

import java.util.Optional;
import java.util.UUID;

/**
 * {@link LatestScheduled} on {@link ScheduledSnapshotRepository}. Mongo driver types stay in the repository.
 */
@ApplicationScoped
public class MongoLatestScheduled implements LatestScheduled {

    private final ScheduledSnapshotRepository snapshots;

    @Inject
    public MongoLatestScheduled(ScheduledSnapshotRepository snapshots) {
        this.snapshots = snapshots;
    }

    @Override
    public boolean replaceIfNewer(UUID instanceId, ScheduledCommandsMessage message) {
        return snapshots.replaceIfNewer(instanceId, message);
    }

    @Override
    public Optional<ScheduledCommandsMessage> latest(UUID instanceId) {
        return snapshots.latest(instanceId);
    }
}
