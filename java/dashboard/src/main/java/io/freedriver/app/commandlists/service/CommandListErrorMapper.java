package io.freedriver.app.commandlists.service;

import io.freedriver.app.errors.NeverScheduledException;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.ws.rs.core.Response;
import org.jboss.resteasy.reactive.server.ServerExceptionMapper;

/** The never-scheduled 409 has no entity. Stale and pending-cap stay on {@code ErrorMappers}. */
@ApplicationScoped
public class CommandListErrorMapper {

    @ServerExceptionMapper
    public Response neverScheduled(NeverScheduledException exception) {
        return Response.status(Response.Status.CONFLICT).build();
    }
}
