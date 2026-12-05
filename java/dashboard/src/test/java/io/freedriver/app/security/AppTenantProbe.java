package io.freedriver.app.security;

import jakarta.annotation.security.RolesAllowed;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;

/**
 * Test-scope stand-in for the who-am-I route (#831). The production route is not part of this
 * change, and #831 may delete this probe once its own route covers the same checks.
 */
@Path("/api/me")
public class AppTenantProbe {

    @GET
    @Path("tenant-probe")
    @Produces(MediaType.TEXT_PLAIN)
    @RolesAllowed("dashboard")
    public String probe() {
        return "ok";
    }
}
