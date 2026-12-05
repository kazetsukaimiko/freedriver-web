package io.freedriver.app.commandlists.service;

import io.freedriver.app.appliances.ApplianceControl;
import io.freedriver.app.appliances.ApplianceRoster;
import io.freedriver.app.appliances.ApplianceInstanceNotFoundException;
import io.freedriver.app.appliances.ApplianceNotFoundException;
import io.freedriver.app.appliances.ApplianceSnapshot;
import io.freedriver.app.appliances.ApplianceStaleException;
import io.freedriver.app.appliances.AppliancesConfig;
import io.freedriver.app.appliances.MqttLiveClient;
import io.freedriver.app.errors.PendingCapException;
import io.freedriver.dashboard.commandlists.api.LatestScheduled;
import io.freedriver.dashboard.model.api.ApplianceCommandEntryRequest;
import io.freedriver.dashboard.model.api.ApplianceCommandListRequest;
import io.freedriver.dashboard.model.api.ApplianceCommandResult;
import io.freedriver.dashboard.model.api.CommandListOutcome;
import io.freedriver.mqtt.contract.ApplianceCommandEntry;
import io.freedriver.mqtt.contract.ApplianceCommandList;
import io.freedriver.mqtt.contract.ApplianceSchemas;
import io.freedriver.mqtt.contract.CommandListEntry;
import io.freedriver.mqtt.contract.PendingCommand;
import io.freedriver.mqtt.contract.ScheduledCommandsMessage;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.function.Supplier;

/** One list POST: roster, stale, scheduled snapshot, targets, pending cap, then one publish and one wait. */
@ApplicationScoped
public class CommandListService {

    private final AppliancesConfig config;
    private final ApplianceControl control;
    private final LatestScheduled scheduled;
    private final MqttLiveClient mqtt;
    private final CommandListWait waits;
    private final CommandListAudit audit;
    private final Supplier<UUID> ids;

    @Inject
    public CommandListService(AppliancesConfig config, ApplianceControl control, LatestScheduled scheduled,
                              MqttLiveClient mqtt, CommandListWait waits, CommandListAudit audit) {
        this(config, control, scheduled, mqtt, waits, audit, UUID::randomUUID);
    }

    CommandListService(AppliancesConfig config, ApplianceControl control, LatestScheduled scheduled,
                       MqttLiveClient mqtt, CommandListWait waits, CommandListAudit audit, Supplier<UUID> ids) {
        this.config = config;
        this.control = control;
        this.scheduled = scheduled;
        this.mqtt = mqtt;
        this.waits = waits;
        this.audit = audit;
        this.ids = ids;
    }

    public List<ApplianceCommandResult> send(UUID instanceId, ApplianceCommandListRequest body, String subject) {
        Instant now = Instant.now();
        Optional<ApplianceRoster.Row> row = control.instance(instanceId);
        if (row.isEmpty()) {
            throw new ApplianceInstanceNotFoundException(instanceId);
        }
        ApplianceSnapshot snapshot = row.get().snapshot();
        if (snapshot.stale(config.staleAfter(), now)) {
            throw new ApplianceStaleException(instanceId, snapshot);
        }
        Optional<ScheduledCommandsMessage> stored = scheduled.latest(instanceId);
        if (stored.isEmpty()) {
            throw new CommandListErrorMapper.NeverScheduledException();
        }
        for (ApplianceCommandEntryRequest entry : body.commands()) {
            if (snapshot.find(entry.applianceName()).isEmpty()) {
                throw new ApplianceNotFoundException(entry.applianceName());
            }
        }
        List<PendingCommand> pending = stored.get().pending();
        Set<String> taken = new HashSet<>();
        for (PendingCommand command : pending) {
            taken.add(command.id());
        }
        int delayed = 0;
        for (ApplianceCommandEntryRequest entry : body.commands()) {
            if (!entry.immediate()) {
                delayed++;
            }
        }
        if (pending.size() + delayed > ApplianceSchemas.MAX_PENDING) {
            throw new PendingCapException();
        }

        String listId = mint(taken, ids).toString();
        taken.add(listId);
        List<CommandListEntry> commands = new ArrayList<>();
        List<String> entryIds = new ArrayList<>();
        Set<String> immediateIds = new LinkedHashSet<>();
        Set<String> delayedIds = new LinkedHashSet<>();
        for (ApplianceCommandEntryRequest entry : body.commands()) {
            String id = mint(taken, ids).toString();
            taken.add(id);
            entryIds.add(id);
            Duration delay = entry.immediate() ? null : entry.delay();
            commands.add(new ApplianceCommandEntry(id, entry.applianceName(), entry.on(), delay));
            if (entry.immediate()) {
                immediateIds.add(id);
            } else {
                delayedIds.add(id);
            }
        }
        ApplianceCommandList list = new ApplianceCommandList(listId, Instant.now(), commands);
        waits.arm(instanceId, listId, immediateIds, delayedIds);
        boolean published = false;
        ListSettlement settled = ListSettlement.none();
        try {
            published = mqtt.publishCommandList(instanceId, list);
            if (published) {
                settled = waits.await(instanceId, listId, config.boundedCommandTimeout());
            }
        } finally {
            if (!published) {
                waits.discard(instanceId, listId);
            }
        }

        Instant auditedAt = Instant.now();
        List<ApplianceCommandResult> results = new ArrayList<>();
        for (int i = 0; i < body.commands().size(); i++) {
            ApplianceCommandEntryRequest entry = body.commands().get(i);
            String id = entryIds.get(i);
            CommandListOutcome outcome;
            Instant dueAt = null;
            if (entry.immediate()) {
                outcome = settled.confirmed() ? CommandListOutcome.CONFIRMED : CommandListOutcome.TIMEOUT;
            } else {
                dueAt = settled.dueById().get(id);
                outcome = dueAt == null ? CommandListOutcome.SENT : CommandListOutcome.SCHEDULED;
            }
            audit.record(new CommandListAudit.ListEvent(
                    auditedAt, instanceId, entry.applianceName(), id, outcome.name().toLowerCase(Locale.ROOT), subject));
            results.add(new ApplianceCommandResult(id, entry.applianceName(), outcome, dueAt));
        }
        return List.copyOf(results);
    }

    /** A fresh id. An id already pending, or already minted for this list, is minted again. */
    static UUID mint(Set<String> taken, Supplier<UUID> ids) {
        UUID id;
        do {
            id = ids.get();
        } while (id == null || taken.contains(id.toString()));
        return id;
    }
}
