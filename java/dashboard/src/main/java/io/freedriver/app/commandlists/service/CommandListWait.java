package io.freedriver.app.commandlists.service;

import io.freedriver.app.appliances.ApplianceStateRouted;
import io.freedriver.mqtt.contract.PendingCommand;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Observes;
import lombok.NonNull;

import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

/**
 * One in-process wait per house and list. Immediate ids complete from a state message of that
 * house whose {@code appliedCommandId} is the list id. Delayed ids complete from a scheduled
 * message of that house that names them. A message from another house does not.
 */
@ApplicationScoped
public class CommandListWait {

    private final ConcurrentHashMap<String, Slot> waits = new ConcurrentHashMap<>();

    public void arm(@NonNull UUID instanceId, @NonNull String listId,
                    @NonNull Set<String> immediateIds, @NonNull Set<String> delayedIds) {
        waits.put(key(instanceId, listId), new Slot(instanceId, listId, immediateIds, delayedIds));
    }

    /** Drops a wait that was armed and then not published. */
    public void discard(@NonNull UUID instanceId, @NonNull String listId) {
        waits.remove(key(instanceId, listId));
    }

    /** Waits once, for the same clamped command timeout as a single command. */
    public ListSettlement await(@NonNull UUID instanceId, @NonNull String listId, Duration timeout) {
        String id = key(instanceId, listId);
        Slot wait = waits.get(id);
        if (wait == null) {
            return ListSettlement.none();
        }
        try {
            if (!wait.satisfied()) {
                wait.done.get(timeout.toMillis(), TimeUnit.MILLISECONDS);
            }
        } catch (TimeoutException e) {
            return wait.settlement();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return wait.settlement();
        } catch (ExecutionException e) {
            return wait.settlement();
        } finally {
            waits.remove(id);
        }
        return wait.settlement();
    }

    /** A state confirmation for one house. Tests call this without saving a roster row. */
    public void noteState(UUID instanceId, String appliedCommandId) {
        if (appliedCommandId == null) {
            return;
        }
        for (Slot wait : waits.values()) {
            wait.noteState(instanceId, appliedCommandId);
        }
    }

    public void onScheduled(@Observes ScheduledSnapshotRouted routed) {
        if (routed == null || routed.message() == null || routed.message().pending() == null) {
            return;
        }
        for (Slot wait : waits.values()) {
            wait.noteScheduled(routed.instanceId(), routed.message().pending());
        }
    }

    void onState(@Observes ApplianceStateRouted routed) {
        if (routed == null || routed.state() == null || routed.instanceId() == null) {
            return;
        }
        if (routed.state().instanceName() == null || routed.state().instanceName().isBlank()) {
            return;
        }
        noteState(routed.instanceId(), routed.state().appliedCommandId());
    }

    private static String key(UUID instanceId, String listId) {
        return instanceId + "\n" + listId;
    }

    private static final class Slot {
        private final UUID house;
        private final String listId;
        private final Set<String> immediateIds;
        private final Set<String> delayedIds;
        private final ConcurrentHashMap<String, Instant> dueById = new ConcurrentHashMap<>();
        private final CompletableFuture<Void> done = new CompletableFuture<>();
        private volatile boolean confirmed;

        private Slot(UUID house, String listId, Set<String> immediateIds, Set<String> delayedIds) {
            this.house = house;
            this.listId = listId;
            this.immediateIds = Set.copyOf(immediateIds);
            this.delayedIds = Set.copyOf(delayedIds);
        }

        private void noteState(UUID from, String appliedCommandId) {
            if (house.equals(from) && listId.equals(appliedCommandId)) {
                confirmed = true;
                check();
            }
        }

        private void noteScheduled(UUID from, List<PendingCommand> pending) {
            if (!house.equals(from)) {
                return;
            }
            for (PendingCommand command : pending) {
                if (command.id() != null && delayedIds.contains(command.id()) && command.dueAt() != null) {
                    dueById.put(command.id(), command.dueAt());
                }
            }
            check();
        }

        private boolean satisfied() {
            return (immediateIds.isEmpty() || confirmed) && dueById.keySet().containsAll(delayedIds);
        }

        private void check() {
            if (satisfied()) {
                done.complete(null);
            }
        }

        private ListSettlement settlement() {
            return new ListSettlement(confirmed, dueById);
        }
    }
}
