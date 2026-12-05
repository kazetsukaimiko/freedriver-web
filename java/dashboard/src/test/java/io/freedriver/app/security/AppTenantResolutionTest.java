package io.freedriver.app.security;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

/** Path and bearer choice for the one tenant resolver. No second resolver bean. */
class AppTenantResolutionTest {

    @Test
    void bearer_on_me_is_app_only_while_the_tenant_is_on() {
        assertEquals("app", InternalTenant.tenantId(true, "Bearer token", "/api/me"));
        assertEquals("app", InternalTenant.tenantId(true, "Bearer token", "/api/me/tenant-probe"));
        assertNull(InternalTenant.tenantId(false, "Bearer token", "/api/me"));
        assertNull(InternalTenant.tenantId(false, "Bearer token", "/api/me/tenant-probe"));
    }

    @Test
    void a_request_without_a_bearer_stays_on_the_default_tenant() {
        assertNull(InternalTenant.tenantId(true, null, "/api/me"));
        assertNull(InternalTenant.tenantId(true, "", "/api/me/tenant-probe"));
        assertNull(InternalTenant.tenantId(true, "Basic abc", "/api/me"));
    }

    @Test
    void internal_paths_stay_internal_and_other_paths_stay_default() {
        assertEquals("internal", InternalTenant.tenantId(true, "Bearer token", "/api/mcp"));
        assertEquals("internal", InternalTenant.tenantId(true, "Bearer token", "/api/appliances"));
        assertEquals("internal", InternalTenant.tenantId(true, "Bearer token", "/api/appliance-commands"));
        assertEquals("internal", InternalTenant.tenantId(false, "Bearer token", "/api/mcp/appliances"));
        assertNull(InternalTenant.tenantId(true, "Bearer token", "/api/hello"));
        assertNull(InternalTenant.tenantId(true, "Bearer token", "/api/metrics"));
    }
}
