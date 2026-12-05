package io.freedriver.app.security;

import io.quarkus.oidc.TenantResolver;
import io.quarkus.oidc.runtime.OidcUtils;
import io.quarkus.security.identity.SecurityIdentity;
import io.vertx.ext.web.RoutingContext;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import org.eclipse.microprofile.config.inject.ConfigProperty;

/**
 * One resolver for the bearer tenants. {@code internal} is the service tenant for autonomy-mcp,
 * which calls the dashboard as the connecting user with that user's token exchanged at Keycloak
 * (audience {@code freedriver-api}, azp {@code freedriver-autonomy-mcp}). A Bearer on
 * {@code /api/mcp}, {@code /api/appliances}, or {@code /api/appliance-commands} resolves there.
 * {@code app} is the service tenant for a Bearer on {@code /api/me} and {@code /api/me/*} whose
 * audience is {@code freedriver-api}. It has no azp pin: the user's own roles decide. It resolves
 * only while {@code quarkus.oidc.app.tenant-enabled} is true ({@code FREEDRIVER_APP_TENANT_ENABLED},
 * default false). Every other request, including one with no Bearer, resolves to
 * {@link OidcUtils#DEFAULT_TENANT_ID}. Returning null would let Quarkus pick a static tenant
 * from a path segment, so a browser path ending in {@code /app} or {@code /internal} would
 * hit a service tenant. {@code @RolesAllowed} on the APIs then judges the user's own roles.
 */
@ApplicationScoped
public class InternalTenant implements TenantResolver {

    public static final String ID = "internal";

    /** App bearer tenant. No azp requirement. */
    public static final String APP = "app";

    private final boolean appTenantEnabled;

    @Inject
    public InternalTenant(
            @ConfigProperty(name = "quarkus.oidc.app.tenant-enabled", defaultValue = "false")
            boolean appTenantEnabled) {
        this.appTenantEnabled = appTenantEnabled;
    }

    @Override
    public String resolve(RoutingContext context) {
        return tenantId(
                appTenantEnabled,
                context.request().getHeader("Authorization"),
                context.normalizedPath());
    }

    /**
     * {@code internal}, {@code app}, or {@link OidcUtils#DEFAULT_TENANT_ID}. Never null: a null
     * result lets Quarkus select a tenant whose id is a path segment. {@code app} is never
     * returned while the app tenant is off.
     */
    static String tenantId(boolean appTenantEnabled, String authorization, String path) {
        if (BearerHeaders.hasBearer(authorization) && path != null) {
            if (internalPath(path)) {
                return ID;
            }
            if (appTenantEnabled && appPath(path)) {
                return APP;
            }
        }
        return OidcUtils.DEFAULT_TENANT_ID;
    }

    static boolean internalPath(String path) {
        return path != null && (under(path, "/api/mcp")
                || under(path, "/api/appliances")
                || under(path, "/api/appliance-commands"));
    }

    /** True for {@code /api/me} and paths under it. The app tenant covers no other path. */
    static boolean appPath(String path) {
        return path != null && under(path, "/api/me");
    }

    /** True when quarkus-oidc authenticated this identity through the internal tenant. */
    static boolean authenticated(SecurityIdentity identity) {
        return identity != null && ID.equals(identity.getAttribute(OidcUtils.TENANT_ID_ATTRIBUTE));
    }

    private static boolean under(String path, String prefix) {
        return path.equals(prefix) || path.startsWith(prefix + "/");
    }
}
