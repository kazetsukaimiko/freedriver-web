package io.freedriver.app.security;

import io.quarkus.oidc.runtime.OidcUtils;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/** Path and bearer choice for the one tenant resolver. No second resolver bean. */
class AppTenantResolutionTest {

    @Test
    void bearer_on_me_is_app_only_while_the_tenant_is_on() {
        assertEquals("app", InternalTenant.tenantId(true, "Bearer token", "/api/me"));
        assertEquals("app", InternalTenant.tenantId(true, "Bearer token", "/api/me/tenant-probe"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(false, "Bearer token", "/api/me"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(false, "Bearer token", "/api/me/tenant-probe"));
    }

    @Test
    void a_request_without_a_bearer_stays_on_the_default_tenant() {
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, null, "/api/me"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, "", "/api/me/tenant-probe"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, "Basic abc", "/api/me"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, null, "/api/account/app"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(false, null, "/api/changelog/internal"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, null, null));
    }

    @Test
    void internal_paths_stay_internal_and_other_paths_stay_default() {
        assertEquals("internal", InternalTenant.tenantId(true, "Bearer token", "/api/mcp"));
        assertEquals("internal", InternalTenant.tenantId(true, "Bearer token", "/api/appliances"));
        assertEquals("internal", InternalTenant.tenantId(true, "Bearer token", "/api/appliance-commands"));
        assertEquals("internal", InternalTenant.tenantId(false, "Bearer token", "/api/mcp/appliances"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, "Bearer token", "/api/hello"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, "Bearer token", "/api/hello/app"));
        assertEquals(OidcUtils.DEFAULT_TENANT_ID, InternalTenant.tenantId(true, "Bearer token", "/api/metrics"));
    }
}
