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
 * default false). A request without a Bearer stays on the default web-app tenant.
 * {@code @RolesAllowed} on the APIs then judges the user's own roles.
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
     * {@code internal}, {@code app}, or null for the default web-app tenant. {@code app} is never
     * returned while the app tenant is off.
     */
    static String tenantId(boolean appTenantEnabled, String authorization, String path) {
        if (!BearerHeaders.hasBearer(authorization) || path == null) {
            return null;
        }
        if (internalPath(path)) {
            return ID;
        }
        if (appTenantEnabled && appPath(path)) {
            return APP;
        }
        return null;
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
