package io.freedriver.app.commandlists.service;

import io.freedriver.app.security.OidcSubjects;
import io.freedriver.dashboard.api.ApplianceCommandsApi;
import io.freedriver.dashboard.model.api.ApplianceCommandListRequest;
import io.freedriver.dashboard.model.api.ApplianceCommandResult;
import io.freedriver.dashboard.model.api.PendingApplianceCommand;
import io.quarkus.security.identity.SecurityIdentity;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.ws.rs.Path;

import java.util.List;
import java.util.UUID;

@ApplicationScoped
@Path("/api/appliance-commands")
public class ApplianceCommandsResource implements ApplianceCommandsApi {

    @Inject
    CommandListService lists;

    @Inject
    PendingCommandsService pending;

    @Inject
    SecurityIdentity identity;

    @Override
    public List<ApplianceCommandResult> commands(UUID instanceId, ApplianceCommandListRequest body) {
        return lists.send(instanceId, body, OidcSubjects.subject(identity));
    }

    @Override
    public List<PendingApplianceCommand> scheduled(UUID instanceId) {
        return pending.list(instanceId);
    }

    @Override
    public void cancelByAppliance(UUID instanceId, String applianceName) {
        pending.cancelByAppliance(instanceId, applianceName, OidcSubjects.subject(identity));
    }

    @Override
    public void cancel(UUID instanceId, String id) {
        pending.cancel(instanceId, id, OidcSubjects.subject(identity));
    }
}
