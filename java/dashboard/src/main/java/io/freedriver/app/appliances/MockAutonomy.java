package io.freedriver.app.appliances;

import io.freedriver.app.commandlists.service.CommandListRouted;
import io.freedriver.app.commandlists.service.ScheduledSnapshotRouted;
import io.freedriver.dashboard.commandlists.api.LatestScheduled;
import io.freedriver.mqtt.contract.Appliance;
import io.freedriver.mqtt.contract.ApplianceCommandEntry;
import io.freedriver.mqtt.contract.ApplianceCommandList;
import io.freedriver.mqtt.contract.ApplianceCommandMessage;
import io.freedriver.mqtt.contract.ApplianceStateMessage;
import io.freedriver.mqtt.contract.CommandListEntry;
import io.freedriver.mqtt.contract.PendingCommand;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import io.quarkus.logging.Log;
import io.quarkus.runtime.StartupEvent;
import jakarta.annotation.PreDestroy;
import io.quarkus.arc.profile.IfBuildProfile;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Event;
import jakarta.enterprise.event.Observes;
import jakarta.inject.Inject;

import java.time.Instant;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

/**
 * Event source that talks to {@link ApplianceControl} over the same CDI bus as the MQTT adapter.
 * Disable with {@code freedriver.appliances.mock=false}. That one setting turns the practice list off.
 * Startup refuses to run when {@code live-commands} is also true, so this path never opens a broker.
 * <p>
 * Holds a map of autonomy instance id to instance name and appliance on/off.
 * Startup seeds the Cabin fixture only. A command for an unknown instance id is ignored.
 * Each fixture name ends with {@code (test)}, for example {@code Hallway (test)}.
 */
@ApplicationScoped
@IfBuildProfile(anyOf = {"dev", "test"})
public class MockAutonomy {

    public static final UUID INSTANCE_ID = UUID.fromString("550e8400-e29b-41d4-a716-446655440000");
    public static final String INSTANCE_NAME = "Cabin";
    public static final String TEST_SUFFIX = " (test)";
    public static final List<String> FIXTURE_NAMES = List.of(
            "Hallway" + TEST_SUFFIX,
            "Kitchen" + TEST_SUFFIX,
            "Living room" + TEST_SUFFIX,
            "Bedroom" + TEST_SUFFIX,
            "Garage" + TEST_SUFFIX,
            "Porch" + TEST_SUFFIX);

    @Inject
    AppliancesConfig config;

    @Inject
    Event<ApplianceStateRouted> states;

    @Inject
    Event<ScheduledSnapshotRouted> scheduledEvents;

    @Inject
    LatestScheduled latestScheduled;

    private final Object lock = new Object();
    private final Map<UUID, InstanceSlot> instances = new LinkedHashMap<>();
    private final List<ApplianceCommandRouted> published = new CopyOnWriteArrayList<>();
    private final List<CommandListRouted> publishedLists = new CopyOnWriteArrayList<>();
    private volatile boolean confirmCommands = true;
    private ScheduledExecutorService refresh;

    void start(@Observes StartupEvent event) {
        if (config.mock() && config.liveCommands()) {
            throw new IllegalStateException("mock-autonomy must not run with live-commands=true");
        }
        if (!config.mock()) {
            return;
        }
        restoreFixtures();
        emit(INSTANCE_ID, null);
        if (config.mockRefresh()) {
            refresh = Executors.newSingleThreadScheduledExecutor(r -> {
                Thread t = new Thread(r, "mock-autonomy-refresh");
                t.setDaemon(true);
                return t;
            });
            refresh.scheduleAtFixedRate(this::republishCurrent, 10, 10, TimeUnit.SECONDS);
        }
    }

    @PreDestroy
    void stop() {
        if (refresh != null) {
            refresh.shutdownNow();
        }
    }

    void onCommand(@Observes ApplianceCommandRouted routed) {
        if (!config.mock()) {
            return;
        }
        synchronized (lock) {
            if (!instances.containsKey(routed.instanceId())) {
                return;
            }
        }
        published.add(routed);
        if (!confirmCommands) {
            return;
        }
        apply(routed.instanceId(), routed.command());
    }

    void onList(@Observes CommandListRouted routed) {
        if (!config.mock()) {
            return;
        }
        synchronized (lock) {
            if (!instances.containsKey(routed.instanceId())) {
                return;
            }
        }
        publishedLists.add(routed);
        if (!confirmCommands) {
            return;
        }
        ApplianceCommandList list = routed.list();
        List<PendingCommand> pending = new ArrayList<>();
        Instant dueBase = Instant.now();
        boolean appliance = false;
        for (CommandListEntry entry : list.commands()) {
            if (entry instanceof ApplianceCommandEntry command) {
                appliance = true;
                applyState(routed.instanceId(), command.target(), command.state());
                if (command.delay() != null && !command.delay().isZero()) {
                    pending.add(new PendingCommand(
                            command.id(), command.target(), command.state(), dueBase.plus(command.delay())));
                }
            }
        }
        if (appliance) {
            emit(routed.instanceId(), list.listId());
        }
        if (!pending.isEmpty()) {
            ScheduledCommandsMessage message = new ScheduledCommandsMessage(Instant.now(), pending);
            latestScheduled.replaceIfNewer(routed.instanceId(), message);
            scheduledEvents.fire(new ScheduledSnapshotRouted(routed.instanceId(), message));
        }
    }

    public List<ApplianceCommandRouted> publishedCommands() {
        return List.copyOf(published);
    }

    public List<CommandListRouted> publishedLists() {
        return List.copyOf(publishedLists);
    }

    public void reset() {
        confirmCommands = true;
        published.clear();
        publishedLists.clear();
        if (config.mock()) {
            restoreFixtures();
            emit(INSTANCE_ID, null);
        }
    }

    /**
     * Add or replace one simulated instance and publish its state on the existing bus.
     */
    public void seedInstance(UUID instanceId, String instanceName, List<String> applianceNames) {
        if (!config.mock()) {
            return;
        }
        synchronized (lock) {
            instances.put(instanceId, new InstanceSlot(instanceName, applianceNames));
        }
        emit(instanceId, null);
    }

    public void setConfirmCommands(boolean confirmCommands) {
        this.confirmCommands = confirmCommands;
    }

    private void apply(UUID instanceId, ApplianceCommandMessage command) {
        synchronized (lock) {
            InstanceSlot slot = instances.get(instanceId);
            if (slot == null || !slot.appliances.containsKey(command.applianceName())) {
                return;
            }
            slot.appliances.put(command.applianceName(), command.state());
        }
        emit(instanceId, command.commandId());
    }

    private void applyState(UUID instanceId, String applianceName, boolean on) {
        synchronized (lock) {
            InstanceSlot slot = instances.get(instanceId);
            if (slot == null || !slot.appliances.containsKey(applianceName)) {
                return;
            }
            slot.appliances.put(applianceName, on);
        }
    }

    private void restoreFixtures() {
        synchronized (lock) {
            instances.clear();
            instances.put(INSTANCE_ID, new InstanceSlot(INSTANCE_NAME, FIXTURE_NAMES));
        }
    }

    private void emit(UUID instanceId, String appliedCommandId) {
        String instanceName;
        List<Appliance> appliances;
        synchronized (lock) {
            InstanceSlot slot = instances.get(instanceId);
            if (slot == null) {
                return;
            }
            instanceName = slot.name;
            appliances = new ArrayList<>(slot.appliances.size());
            slot.appliances.forEach((name, on) -> appliances.add(new Appliance(name, on)));
        }
        states.fire(new ApplianceStateRouted(
                instanceId,
                new ApplianceStateMessage(instanceName, appliedCommandId, appliances)));
    }

    private void republishCurrent() {
        try {
            List<UUID> ids;
            synchronized (lock) {
                if (instances.isEmpty()) {
                    return;
                }
                ids = List.copyOf(instances.keySet());
            }
            for (UUID id : ids) {
                emit(id, null);
            }
        } catch (RuntimeException e) {
            Log.warn("mock-autonomy refresh failed", e);
        }
    }

    /** Name plus appliance on/off for one autonomy instance. */
    private static final class InstanceSlot {
        private final String name;
        private final LinkedHashMap<String, Boolean> appliances = new LinkedHashMap<>();

        private InstanceSlot(String name, List<String> applianceNames) {
            this.name = name;
            for (String applianceName : applianceNames) {
                appliances.put(applianceName, false);
            }
        }
    }
}
