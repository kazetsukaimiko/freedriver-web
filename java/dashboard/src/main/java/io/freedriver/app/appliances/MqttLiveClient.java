package io.freedriver.app.appliances;

import io.freedriver.app.metrics.IoTimer;
import io.freedriver.app.metrics.MqttHandlerTimer;
import io.freedriver.app.mqttlog.HouseMqttLog;
import io.freedriver.app.commandlists.service.CommandListRouted;
import io.freedriver.app.commandlists.service.ScheduledSnapshotRouted;
import io.freedriver.dashboard.commandlists.api.LatestScheduled;
import io.freedriver.mqtt.MqttConnection;
import io.freedriver.mqtt.contract.ApplianceCommandList;
import io.freedriver.mqtt.contract.ApplianceJson;
import io.freedriver.mqtt.contract.ApplianceSchemas;
import io.freedriver.mqtt.contract.ApplianceStateMessage;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import io.micrometer.core.annotation.Timed;
import io.quarkus.runtime.StartupEvent;
import jakarta.annotation.PreDestroy;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Event;
import jakarta.enterprise.event.Observes;
import jakarta.enterprise.inject.Instance;
import jakarta.inject.Inject;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Live MQTT adapter on the same CDI bus as {@link MockAutonomy}.
 * {@link SubscribedHouses} holds the houses whose appliance state it follows; the session
 * connects when the first house is followed. Command publishing stays behind
 * {@code live-commands}. A failed state connection or a failed state write does not stop the
 * portal. Logs on {@code io.freedriver.mqtt}.
 */
@Timed(IoTimer.BLOCKING)
@ApplicationScoped
public class MqttLiveClient {

    /** State payloads larger than this are dropped before they are parsed. */
    static final int MAX_STATE_BYTES = 64 * 1024;

    private final AppliancesConfig appliances;
    private final SubscribedHouses subscriptions;
    private final Instance<MqttConnection> connections;
    private final Event<ApplianceStateRouted> states;
    private final Event<CommandListRouted> lists;
    private final Event<ScheduledSnapshotRouted> scheduled;
    private final LatestScheduled latestScheduled;
    private final MqttHandlerTimer handlers;
    private final ConcurrentHashMap<UUID, Traffic> traffic = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, Pending> pending = new ConcurrentHashMap<>();
    private final Set<UUID> scheduledFollowed = ConcurrentHashMap.newKeySet();
    private final Set<UUID> scheduledLogged = ConcurrentHashMap.newKeySet();
    private MqttConnection connection;
    private ScheduledExecutorService scheduler;

    @Inject
    public MqttLiveClient(
            AppliancesConfig appliances,
            SubscribedHouses subscriptions,
            Instance<MqttConnection> connections,
            Event<ApplianceStateRouted> states,
            Event<CommandListRouted> lists,
            Event<ScheduledSnapshotRouted> scheduled,
            LatestScheduled latestScheduled,
            MqttHandlerTimer handlers) {
        this.appliances = appliances;
        this.subscriptions = subscriptions;
        this.connections = connections;
        this.states = states;
        this.lists = lists;
        this.scheduled = scheduled;
        this.latestScheduled = latestScheduled;
        this.handlers = handlers;
    }

    void start(@Observes StartupEvent event) {
        if (appliances.liveCommands() && appliances.mock()) {
            throw new IllegalStateException("live MQTT must not run with mock=true");
        }
    }

    /**
     * Subscribes to one house's appliance state, connecting the session first when this is the
     * first house. A failed connect closes the session and throws; the next call tries again.
     */
    synchronized void follow(UUID instanceId) {
        connect();
        connection.subscribe(ApplianceSchemas.appliancesTopic(instanceId), ApplianceSchemas.QOS,
                handlers.timed(MqttLiveClient.class, this::onBrokerMessage));
        followScheduled(instanceId);
    }

    /**
     * Subscribes to the house's scheduled topic. A refusal is logged once and leaves the appliance
     * subscription in place. A later refresh calls this again until it succeeds.
     */
    synchronized void followScheduled(UUID instanceId) {
        if (connection == null || scheduledFollowed.contains(instanceId)) {
            return;
        }
        String topic = ApplianceSchemas.scheduledTopic(instanceId);
        try {
            connection.subscribe(topic, ApplianceSchemas.QOS,
                    handlers.timed(MqttLiveClient.class, this::onScheduledMessage));
            scheduledFollowed.add(instanceId);
            scheduledLogged.remove(instanceId);
        } catch (RuntimeException e) {
            if (scheduledLogged.add(instanceId)) {
                HouseMqttLog.scheduledRejected(topic, "subscribe-failed");
            }
        }
    }

    /** Stops one house's appliance state and scheduled topic. The session stays open for the other houses. */
    synchronized void unfollow(UUID instanceId) {
        if (connection != null) {
            connection.unsubscribe(ApplianceSchemas.appliancesTopic(instanceId));
            if (scheduledFollowed.remove(instanceId)) {
                connection.unsubscribe(ApplianceSchemas.scheduledTopic(instanceId));
            }
        }
        scheduledLogged.remove(instanceId);
    }

    private void connect() {
        if (connection != null) {
            return;
        }
        try {
            MqttConnection opened = connections.get();
            opened.connect();
            connection = opened;
        } catch (RuntimeException e) {
            HouseMqttLog.connectFailed();
            stop();
            throw e;
        }
        scheduler = Executors.newSingleThreadScheduledExecutor(r -> {
            Thread thread = new Thread(r, "mqtt-live");
            thread.setDaemon(true);
            return thread;
        });
        scheduler.scheduleAtFixedRate(this::logStateSummary, 1, 1, TimeUnit.MINUTES);
    }

    public boolean acceptsCommands() {
        return appliances.liveCommands() && connection != null;
    }

    /** True while the MQTT session is connected to the broker, not only opened. */
    public boolean brokerConnected() {
        MqttConnection current = connection;
        return current != null && current.connected();
    }

    public void onCommand(ApplianceCommandRouted routed, String actor) {
        if (!appliances.liveCommands() || connection == null) {
            return;
        }
        String commandId = routed.command().commandId();
        UUID instanceId = routed.instanceId();
        String appliance = routed.command().applianceName();
        boolean state = routed.command().state();
        String user = actor == null || actor.isBlank() ? "unknown" : actor;
        long timeoutMs = appliances.boundedCommandTimeout().toMillis();
        Pending tracked = new Pending(commandId, instanceId, appliance, state, user, timeoutMs);
        pending.put(commandId, tracked);
        String topic = ApplianceSchemas.commandsTopic(instanceId);
        try {
            connection.publish(
                    topic,
                    ApplianceJson.writeCommand(routed.command()).getBytes(StandardCharsets.UTF_8),
                    ApplianceSchemas.QOS,
                    ApplianceSchemas.RETAIN);
        } catch (RuntimeException e) {
            pending.remove(commandId, tracked);
            HouseMqttLog.commandFailed(commandId, instanceId);
            return;
        }
        HouseMqttLog.commandSent(commandId, instanceId, appliance, state, user);
        ScheduledExecutorService exec = scheduler;
        if (exec == null) {
            return;
        }
        exec.schedule(() -> {
            if (pending.remove(commandId, tracked)) {
                HouseMqttLog.commandUnacknowledged(commandId, instanceId, appliance, state, user, timeoutMs);
            }
        }, timeoutMs, TimeUnit.MILLISECONDS);
    }

    /**
     * Publishes one list, QoS 1, not retained. Mock mode hands it to {@link MockAutonomy} and does
     * not touch the broker. Live commands off, or no session, publishes nothing.
     */
    /** True when the list was handed to mock autonomy or accepted by the broker. */
    public boolean publishCommandList(UUID instanceId, ApplianceCommandList list) {
        if (appliances.mock()) {
            lists.fire(new CommandListRouted(instanceId, list));
            return true;
        }
        if (!appliances.liveCommands() || connection == null) {
            return false;
        }
        try {
            connection.publish(
                    ApplianceSchemas.commandListsTopic(instanceId),
                    ApplianceJson.writeCommandList(list).getBytes(StandardCharsets.UTF_8),
                    ApplianceSchemas.QOS,
                    false);
            return true;
        } catch (RuntimeException e) {
            HouseMqttLog.commandFailed(list.listId(), instanceId);
            return false;
        }
    }

    void onBrokerMessage(String topic, byte[] payload) {
        UUID instanceId = MqttAcl.instanceIdFrom(topic, "appliances");
        if (instanceId == null || !subscriptions.contains(instanceId)) {
            HouseMqttLog.stateRejected(topic, "unknown-instance");
            return;
        }
        if (payload != null && payload.length > MAX_STATE_BYTES) {
            HouseMqttLog.stateRejected(topic, "size");
            return;
        }
        final ApplianceStateMessage state;
        try {
            String json = payload == null ? "" : new String(payload, StandardCharsets.UTF_8);
            state = ApplianceJson.readState(json);
        } catch (RuntimeException e) {
            HouseMqttLog.stateRejected(topic, "schema");
            return;
        }
        traffic.computeIfAbsent(instanceId, id -> new Traffic()).mark();
        HouseMqttLog.stateReceived(instanceId, state.appliances().size());
        if (state.appliedCommandId() != null) {
            pending.remove(state.appliedCommandId());
        }
        try {
            states.fire(new ApplianceStateRouted(instanceId, state));
        } catch (RuntimeException e) {
            // A failed store must not end the MQTT callback thread; the next message is handled.
            HouseMqttLog.stateRejected(topic, "store-failed");
        }
    }

    void onScheduledMessage(String topic, byte[] payload) {
        UUID instanceId = MqttAcl.instanceIdFrom(topic, "scheduled");
        if (instanceId == null || !subscriptions.contains(instanceId)) {
            HouseMqttLog.scheduledRejected(topic, "unknown-instance");
            return;
        }
        if (payload != null && payload.length > MAX_STATE_BYTES) {
            HouseMqttLog.scheduledRejected(topic, "size");
            return;
        }
        final ScheduledCommandsMessage message;
        try {
            String json = payload == null ? "" : new String(payload, StandardCharsets.UTF_8);
            message = ApplianceJson.readScheduled(json);
        } catch (RuntimeException e) {
            HouseMqttLog.scheduledRejected(topic, "schema");
            return;
        }
        try {
            latestScheduled.replaceIfNewer(instanceId, message);
            scheduled.fire(new ScheduledSnapshotRouted(instanceId, message));
        } catch (RuntimeException e) {
            HouseMqttLog.scheduledRejected(topic, "store-failed");
        }
    }

    /** Once a minute. A failed pass must not cancel the next one. */
    void logStateSummary() {
        try {
            logStateSummary(Instant.now());
        } catch (RuntimeException ignored) {
            // The next minute still runs.
        }
    }

    void logStateSummary(Instant now) {
        for (UUID instanceId : subscriptions.subscribed()) {
            Traffic heard = traffic.get(instanceId);
            long messages = heard == null ? 0 : heard.messages.get();
            long last = heard == null ? -1 : heard.lastHeardEpochMs.get();
            HouseMqttLog.stateSummary(instanceId, messages, lastHeardAgo(now, last));
        }
    }

    static String lastHeardAgo(Instant now, long epochMs) {
        if (epochMs < 0) {
            return "never";
        }
        long seconds = Duration.between(Instant.ofEpochMilli(epochMs), now).toSeconds();
        if (seconds < 0) {
            seconds = 0;
        }
        return seconds + "s";
    }

    @PreDestroy
    synchronized void stop() {
        if (scheduler != null) {
            scheduler.shutdownNow();
            scheduler = null;
        }
        if (connection != null) {
            connection.close();
            connection = null;
        }
    }

    private record Pending(
            String commandId,
            UUID instanceId,
            String appliance,
            boolean state,
            String user,
            long timeoutMs) {
    }

    private static final class Traffic {
        private final AtomicLong messages = new AtomicLong();
        private final AtomicLong lastHeardEpochMs = new AtomicLong(-1);

        void mark() {
            messages.incrementAndGet();
            lastHeardEpochMs.set(System.currentTimeMillis());
        }
    }
}
