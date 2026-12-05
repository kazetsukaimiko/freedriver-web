package io.freedriver.app.commandlists.service;

import io.freedriver.mqtt.contract.ScheduledCommandsMessage;

import java.util.UUID;

/** A valid scheduled snapshot from one house. Only that house's list wait may complete from it. */
public record ScheduledSnapshotRouted(UUID instanceId, ScheduledCommandsMessage message) {
}
