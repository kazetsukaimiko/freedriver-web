package io.freedriver.app.commandlists.service;

import java.time.Instant;
import java.util.Map;

/**
 * What arrived for one list during its single wait.
 * {@code confirmed} is a state message from that house whose {@code appliedCommandId} is the list id.
 * {@code dueById} holds delayed entry ids named by a scheduled message from that same house.
 */
public record ListSettlement(boolean confirmed, Map<String, Instant> dueById) {

    public ListSettlement {
        dueById = dueById == null ? Map.of() : Map.copyOf(dueById);
    }

    static ListSettlement none() {
        return new ListSettlement(false, Map.of());
    }
}
