package io.freedriver.app.appliances;

import java.util.UUID;

/**
 * In-code model of the opposite-ACL contract the broker must enforce (Techops / CI own the
 * live broker ACL). ACL topics are keyed by {@code instanceId} only:
 * {@code freedriver/v1/{instanceId}/appliances}, {@code .../commands}, and {@code .../metrics}.
 * {@code instanceName} is a display label. Autonomy publishes metrics; the API subscribes.
 */
public final class MqttAcl {
    public enum Identity {
        AUTONOMY,
        API,
        ANONYMOUS,
        OTHER
    }

    private MqttAcl() {
    }

    public static boolean canPublish(Identity identity, String topic, boolean retain) {
        if (identity == Identity.AUTONOMY && isAppliancesTopic(topic)) {
            return !retain;
        }
        if (identity == Identity.AUTONOMY && isMetricsTopic(topic)) {
            return !retain;
        }
        if (identity == Identity.API && isCommandsTopic(topic)) {
            return !retain;
        }
        if (identity == Identity.API && isCommandListsTopic(topic)) {
            return !retain;
        }
        if (identity == Identity.AUTONOMY && isScheduledTopic(topic)) {
            return !retain;
        }
        return false;
    }

    public static boolean canSubscribe(Identity identity, String topic) {
        if (identity == Identity.AUTONOMY) {
            return isCommandsTopic(topic) || isCommandListsTopic(topic);
        }
        if (identity == Identity.API) {
            return isAppliancesTopic(topic) || isMetricsTopic(topic) || isScheduledTopic(topic);
        }
        return false;
    }

    static boolean isAppliancesTopic(String topic) {
        return instanceIdFrom(topic, "appliances") != null;
    }

    static boolean isCommandsTopic(String topic) {
        return instanceIdFrom(topic, "commands") != null;
    }

    static boolean isMetricsTopic(String topic) {
        return instanceIdFrom(topic, "metrics") != null;
    }

    static boolean isCommandListsTopic(String topic) {
        return instanceIdFrom(topic, "command-lists") != null;
    }

    static boolean isScheduledTopic(String topic) {
        return instanceIdFrom(topic, "scheduled") != null;
    }

    public static UUID instanceIdFrom(String topic, String lastSegment) {
        if (topic == null) {
            return null;
        }
        String prefix = "freedriver/v1/";
        String suffix = "/" + lastSegment;
        if (!topic.startsWith(prefix) || !topic.endsWith(suffix)) {
            return null;
        }
        String id = topic.substring(prefix.length(), topic.length() - suffix.length());
        if (id.isBlank() || id.contains("/")) {
            return null;
        }
        try {
            return UUID.fromString(id);
        } catch (IllegalArgumentException e) {
            return null;
        }
    }
}
