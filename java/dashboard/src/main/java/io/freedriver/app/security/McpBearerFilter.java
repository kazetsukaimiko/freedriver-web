package io.freedriver.app.security;

import io.quarkus.vertx.http.runtime.filters.Filters;
import io.vertx.ext.web.RoutingContext;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Observes;
import jakarta.inject.Inject;
import org.eclipse.microprofile.config.inject.ConfigProperty;

/**
 * The portal takes a session cookie, not a bearer: while OIDC is on, a request with a Bearer
 * token is 401 on every dashboard route except the internal paths ({@code /api/mcp},
 * {@code /api/appliances}, {@code /api/appliance-commands}) and, when the app tenant is enabled,
 * {@code /api/me} and {@code /api/me/*}. While that tenant is off, a Bearer on {@code /api/me}
 * is 401 here. The internal paths take autonomy-mcp's exchanged token for the connecting user.
 */
@ApplicationScoped
public class McpBearerFilter {

    private final boolean oidcEnabled;
    private final boolean appTenantEnabled;

    @Inject
    public McpBearerFilter(
            @ConfigProperty(name = "quarkus.oidc.enabled", defaultValue = "false") boolean oidcEnabled,
            @ConfigProperty(name = "quarkus.oidc.app.tenant-enabled", defaultValue = "false")
            boolean appTenantEnabled) {
        this.oidcEnabled = oidcEnabled;
        this.appTenantEnabled = appTenantEnabled;
    }

    void register(@Observes Filters filters) {
        filters.register(this::filter, 160);
    }

    void filter(RoutingContext rc) {
        if (oidcEnabled && BearerHeaders.hasBearer(rc.request().getHeader("Authorization"))
                && !bearerPath(rc.normalizedPath())) {
            rc.response()
                    .setStatusCode(401)
                    .putHeader("Content-Type", "application/json")
                    .end("{}");
            return;
        }
        rc.next();
    }

    private boolean bearerPath(String path) {
        return InternalTenant.internalPath(path)
                || (appTenantEnabled && InternalTenant.appPath(path));
    }
}
