package io.freedriver.app.appliances;

import io.freedriver.mqtt.contract.ApplianceCommandMessage;
import io.freedriver.mqtt.contract.ApplianceStateMessage;
import io.freedriver.mqtt.contract.PendingCommand;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Event;
import jakarta.enterprise.event.Observes;
import jakarta.inject.Inject;
import lombok.NonNull;

import java.time.Duration;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

/**
 * The single appliance router. {@link MockAutonomy} and {@link MqttLiveClient} both talk to
 * this bean over the CDI bus. Instance rows live in {@link ApplianceRoster}.
 */
@ApplicationScoped
public class ApplianceControl {

    @Inject
    Event<ApplianceCommandRouted> commands;

    private final ApplianceRoster roster;
    private final ConcurrentHashMap<String, CompletableFuture<ApplianceSnapshot>> waiters = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, ListWait> listWaits = new ConcurrentHashMap<>();

    @Inject
    ApplianceControl(ApplianceRoster roster) {
        this.roster = roster;
    }

    /** One read of the instance's row: its name and last snapshot. */
    public Optional<ApplianceRoster.Row> instance(@NonNull UUID instanceId) {
        return roster.find(instanceId);
    }

    /** One read of every row. Map key = instanceId. */
    public Map<UUID, ApplianceRoster.Row> instances() {
        return roster.list();
    }

    public Optional<String> instanceName(@NonNull UUID instanceId) {
        return roster.find(instanceId).map(ApplianceRoster.Row::instanceName);
    }

    public Optional<ApplianceSnapshot> instanceSnapshot(@NonNull UUID instanceId) {
        return roster.find(instanceId).map(ApplianceRoster.Row::snapshot);
    }

    /**
     * @return true if this instance is known and the command was fired on the bus
     */
    public boolean publishCommand(@NonNull UUID instanceId, @NonNull ApplianceCommandMessage command) {
        if (roster.find(instanceId).isEmpty()) {
            return false;
        }
        commands.fire(new ApplianceCommandRouted(instanceId, command));
        return true;
    }

    public Optional<ApplianceSnapshot> publishCommandAndWait(
            @NonNull UUID instanceId, @NonNull ApplianceCommandMessage command, Duration timeout) {
        if (roster.find(instanceId).isEmpty()) {
            return Optional.empty();
        }
        return publishKnownAndWait(instanceId, command, timeout);
    }

    /**
     * Fires the command for an instance the caller has already read, and waits for the state that
     * applies it. Reads no row.
     */
    public Optional<ApplianceSnapshot> publishKnownAndWait(
            @NonNull UUID instanceId, @NonNull ApplianceCommandMessage command, Duration timeout) {
        CompletableFuture<ApplianceSnapshot> future = new CompletableFuture<>();
        waiters.put(command.commandId(), future);
        try {
            commands.fire(new ApplianceCommandRouted(instanceId, command));
            return Optional.of(future.get(timeout.toMillis(), TimeUnit.MILLISECONDS));
        } catch (TimeoutException e) {
            return Optional.empty();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return Optional.empty();
        } catch (ExecutionException e) {
            return Optional.empty();
        } finally {
            waiters.remove(command.commandId());
        }
    }

    /**
     * Arms one list wait before the publish. Immediate ids complete from a state message of this
     * house whose {@code appliedCommandId} is {@code listId}. Delayed ids complete from a scheduled
     * message of this house that names them. A message from another house does not.
     */
    public void armList(@NonNull UUID instanceId, @NonNull String listId,
                        @NonNull Set<String> immediateIds, @NonNull Set<String> delayedIds) {
        listWaits.put(waitKey(instanceId, listId), new ListWait(instanceId, listId, immediateIds, delayedIds));
    }

    /** Waits once, for the same clamped command timeout as a single command. */
    public ListSettlement awaitList(@NonNull UUID instanceId, @NonNull String listId, Duration timeout) {
        String key = waitKey(instanceId, listId);
        ListWait wait = listWaits.get(key);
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
            listWaits.remove(key);
        }
        return wait.settlement();
    }

    private static String waitKey(UUID instanceId, String listId) {
        return instanceId + "\n" + listId;
    }

    /** Map key = instanceId. Each instanceName is a dashboard tab. */
    public Map<UUID, ApplianceSnapshot> allKnownInstances() {
        Map<UUID, ApplianceSnapshot> out = new LinkedHashMap<>();
        roster.list().forEach((id, row) -> out.put(id, row.snapshot()));
        return Map.copyOf(out);
    }

    public Map<UUID, String> instanceNames() {
        Map<UUID, String> out = new LinkedHashMap<>();
        roster.list().forEach((id, row) -> out.put(id, row.instanceName()));
        return Map.copyOf(out);
    }

    void onState(@Observes ApplianceStateRouted routed) {
        UUID instanceId = routed.instanceId();
        ApplianceStateMessage state = routed.state();
        if (instanceId == null || state.instanceName() == null || state.instanceName().isBlank()) {
            return;
        }
        Instant when = Instant.now();
        ApplianceSnapshot snapshot = new ApplianceSnapshot(when, state.appliances());
        roster.save(instanceId, state.instanceName(), snapshot);
        String applied = state.appliedCommandId();
        if (applied != null) {
            CompletableFuture<ApplianceSnapshot> waiter = waiters.get(applied);
            if (waiter != null) {
                waiter.complete(snapshot);
            }
            noteListState(instanceId, applied);
        }
    }

    void noteListState(UUID instanceId, String appliedCommandId) {
        if (appliedCommandId == null) {
            return;
        }
        for (ListWait wait : listWaits.values()) {
            wait.noteState(instanceId, appliedCommandId);
        }
    }

    void onScheduled(@Observes ScheduledSnapshotRouted routed) {
        if (routed == null || routed.message() == null || routed.message().pending() == null) {
            return;
        }
        for (ListWait wait : listWaits.values()) {
            wait.noteScheduled(routed.instanceId(), routed.message().pending());
        }
    }

    private static final class ListWait {
        private final UUID house;
        private final String listId;
        private final Set<String> immediateIds;
        private final Set<String> delayedIds;
        private final ConcurrentHashMap<String, Instant> dueById = new ConcurrentHashMap<>();
        private final CompletableFuture<Void> done = new CompletableFuture<>();
        private volatile boolean confirmed;

        private ListWait(UUID house, String listId, Set<String> immediateIds, Set<String> delayedIds) {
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

        private void noteScheduled(UUID from, java.util.List<PendingCommand> pending) {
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
