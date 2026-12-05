package io.freedriver.app.commandlists.service;

import jakarta.enterprise.context.ApplicationScoped;
import jakarta.ws.rs.core.Response;
import org.jboss.resteasy.reactive.server.ServerExceptionMapper;

/** The never-scheduled 409 has no entity. Stale and pending-cap stay on {@code ErrorMappers}. */
@ApplicationScoped
public class CommandListErrorMapper {

    /**
     * The house has a roster row and a fresh appliance snapshot, and it has never stored a scheduled
     * snapshot. The list route answers 409 with no entity and publishes nothing.
     * Nested here so the package-role rule and the one-exception-package rule both hold.
     */
    public static class NeverScheduledException extends RuntimeException {
    }

    @ServerExceptionMapper
    public Response neverScheduled(NeverScheduledException exception) {
        return Response.status(Response.Status.CONFLICT).build();
    }
}
