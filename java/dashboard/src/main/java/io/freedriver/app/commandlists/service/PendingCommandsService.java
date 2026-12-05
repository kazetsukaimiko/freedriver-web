package io.freedriver.app.commandlists.service;

import io.freedriver.app.appliances.ApplianceAudit;
import io.freedriver.app.appliances.ApplianceControl;
import io.freedriver.app.appliances.MqttLiveClient;
import io.freedriver.dashboard.commandlists.api.LatestScheduled;
import io.freedriver.dashboard.model.api.PendingApplianceCommand;
import io.freedriver.mqtt.contract.ApplianceCommandList;
import io.freedriver.mqtt.contract.CancelCommandEntry;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

/** Pending delayed commands, and the two cancels. A missing roster publishes nothing and still answers 204. */
@ApplicationScoped
public class PendingCommandsService {

    private final ApplianceControl control;
    private final LatestScheduled scheduled;
    private final MqttLiveClient mqtt;
    private final ApplianceAudit audit;

    @Inject
    public PendingCommandsService(ApplianceControl control, LatestScheduled scheduled, MqttLiveClient mqtt,
                                  ApplianceAudit audit) {
        this.control = control;
        this.scheduled = scheduled;
        this.mqtt = mqtt;
        this.audit = audit;
    }

    public List<PendingApplianceCommand> list(UUID instanceId) {
        return scheduled.latest(instanceId)
                .map(message -> message.pending().stream()
                        .map(pending -> new PendingApplianceCommand(
                                pending.id(), pending.target(), pending.state(), pending.dueAt()))
                        .toList())
                .orElse(List.of());
    }

    public void cancelByAppliance(UUID instanceId, String applianceName, String subject) {
        if (control.instance(instanceId).isEmpty()) {
            auditCancel(instanceId, applianceName, null, subject);
            return;
        }
        String entryId = UUID.randomUUID().toString();
        publish(instanceId, new CancelCommandEntry(entryId, applianceName, null));
        auditCancel(instanceId, applianceName, entryId, subject);
    }

    public void cancel(UUID instanceId, String id, String subject) {
        if (control.instance(instanceId).isEmpty()) {
            auditCancel(instanceId, null, id, subject);
            return;
        }
        String entryId = UUID.randomUUID().toString();
        publish(instanceId, new CancelCommandEntry(entryId, null, id));
        auditCancel(instanceId, null, id, subject);
    }

    private void publish(UUID instanceId, CancelCommandEntry entry) {
        ApplianceCommandList list = new ApplianceCommandList(
                UUID.randomUUID().toString(), Instant.now(), List.of(entry));
        mqtt.publishCommandList(instanceId, list);
    }

    private void auditCancel(UUID instanceId, String applianceName, String id, String subject) {
        audit.recordList(new ApplianceAudit.ListEvent(
                Instant.now(), instanceId, applianceName, id, "cancel", subject));
    }
}
