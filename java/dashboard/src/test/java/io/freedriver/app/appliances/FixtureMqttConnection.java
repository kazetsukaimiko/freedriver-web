package io.freedriver.app.appliances;

import io.freedriver.mqtt.MqttBrokers;
import io.freedriver.mqtt.MqttConnection;
import io.quarkus.test.Mock;
import jakarta.enterprise.context.ApplicationScoped;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;

/** CI fixture publisher. Replaces the Paho client in tests. */
@Mock
@ApplicationScoped
public class FixtureMqttConnection implements MqttConnection {

    public record Published(String topic, byte[] payload, int qos, boolean retain) {
        String payloadUtf8() {
            return new String(payload, StandardCharsets.UTF_8);
        }
    }

    private final Map<String, MessageHandler> handlers = new ConcurrentHashMap<>();
    private final List<Published> published = new CopyOnWriteArrayList<>();
    private volatile boolean connected;
    private volatile String failSubscribeSuffix;

    @Override
    public void connect() {
        connected = true;
    }

    @Override
    public void subscribe(String topic, int qos, MessageHandler handler) {
        MqttBrokers.assertExactTopic(topic);
        if (failSubscribeSuffix != null && topic.endsWith(failSubscribeSuffix)) {
            throw new IllegalStateException("subscribe-failed");
        }
        handlers.put(topic, handler);
    }

    public void failSubscribeSuffix(String suffix) {
        this.failSubscribeSuffix = suffix;
    }

    @Override
    public void unsubscribe(String topic) {
        MqttBrokers.assertExactTopic(topic);
        handlers.remove(topic);
    }

    @Override
    public void publish(String topic, byte[] payload, int qos, boolean retain) {
        published.add(new Published(topic, payload, qos, retain));
    }

    @Override
    public void close() {
        connected = false;
        handlers.clear();
    }

    @Override
    public boolean connected() {
        return connected;
    }

    /** The broker dropped the session. Subscriptions stay, as Paho keeps them for its reconnect. */
    public void drop() {
        connected = false;
    }

    public List<Published> published() {
        return List.copyOf(published);
    }

    /** Clears published traffic. Leaves the session flag as connect, drop, or close set it. */
    public void reset() {
        published.clear();
        failSubscribeSuffix = null;
    }

    public void publishState(String topic, String payload) {
        MessageHandler handler = handlers.get(topic);
        if (handler == null) {
            throw new IllegalStateException("no subscriber for " + topic);
        }
        handler.onMessage(topic, payload.getBytes(StandardCharsets.UTF_8));
    }

    public List<String> subscriptions() {
        return new ArrayList<>(handlers.keySet());
    }
}
