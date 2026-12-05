package io.freedriver.app.commandlists.service;

import io.freedriver.mqtt.contract.ApplianceCommandList;

import java.util.UUID;

/** A command list the dashboard accepted. The MQTT topic carries {@code instanceId}. */
public record CommandListRouted(UUID instanceId, ApplianceCommandList list) {
}
