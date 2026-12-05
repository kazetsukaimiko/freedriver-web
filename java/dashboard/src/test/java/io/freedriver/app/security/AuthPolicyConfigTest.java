package io.freedriver.app.security;

import org.eclipse.microprofile.config.ConfigProvider;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;

import io.freedriver.app.appliances.AppliancesConfig;
import io.quarkus.test.junit.QuarkusTest;
import jakarta.inject.Inject;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Auth permissions and the @RateLimited allowance still load, from the code-owned file. */
@QuarkusTest
class AuthPolicyConfigTest {

    @Inject
    AppliancesConfig appliances;

    @Test
    void each_permission_and_the_rate_limit_match_the_moved_file() throws IOException {
        String auth = Files.readString(Path.of("src/main/resources/auth-policy.properties"));
        assertTrue(auth.contains("quarkus.http.auth.permission.public.paths=/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.public.policy=permit"));
        assertTrue(auth.contains("quarkus.http.auth.permission.appliances.paths=/api/appliances,/api/appliances/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.appliances.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.changelog.paths=/api/changelog,/api/changelog/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.changelog.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.login.paths=/login"));
        assertTrue(auth.contains("quarkus.http.auth.permission.login.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.logout.paths=/logout"));
        assertTrue(auth.contains("quarkus.http.auth.permission.logout.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.invites.paths=/api/invites\n"));
        assertTrue(auth.contains("quarkus.http.auth.permission.invites.policy=authenticated"));
        assertFalse(auth.contains("invite-use"));
        assertFalse(auth.contains("invite-redeem"));
        assertTrue(auth.contains("quarkus.http.auth.permission.phones.paths=/api/phones,/api/phones/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.phones.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.sign-ins.paths=/api/sign-ins,/api/sign-ins/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.sign-ins.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.jobs.paths=/api/jobs,/api/jobs/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.jobs.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.instances.paths=/api/instances,/api/instances/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.instances.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.mcp-ops.paths=/api/mcp,/api/mcp/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.mcp-ops.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.account.paths=/api/account,/api/account/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.account.policy=authenticated"));
        assertTrue(auth.contains("quarkus.http.auth.permission.me.paths=/api/me,/api/me/*"));
        assertTrue(auth.contains("quarkus.http.auth.permission.me.policy=authenticated"));
        assertTrue(auth.contains("quarkus.oidc.app.tenant-enabled=${FREEDRIVER_APP_TENANT_ENABLED:false}"));
        assertFalse(auth.contains("quarkus.oidc.app.token.required-claims.azp"));
        assertFalse(auth.contains("quarkus.oidc.mcp."));
        assertFalse(auth.contains("quarkus.http.auth.permission.mcp."));
        assertTrue(auth.contains("freedriver.instances.client-id=freedriver-instances"));
        assertTrue(auth.contains("freedriver.instances.client-secret=${FREEDRIVER_INSTANCES_CLIENT_SECRET:}"));
        assertTrue(auth.contains("freedriver.appliances.rate-limit.permits=30"));
        assertTrue(auth.contains("freedriver.appliances.rate-limit.window=60s"));
        assertTrue(auth.contains("%test.freedriver.appliances.rate-limit.permits=8"));
        assertTrue(auth.contains("%test.freedriver.appliances.rate-limit.window=60s"));

        var config = ConfigProvider.getConfig();
        assertEquals("/*", config.getValue("quarkus.http.auth.permission.public.paths", String.class));
        assertEquals("permit", config.getValue("quarkus.http.auth.permission.public.policy", String.class));
        assertEquals(
                "/api/appliances,/api/appliances/*",
                config.getValue("quarkus.http.auth.permission.appliances.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.appliances.policy", String.class));
        assertEquals(
                "/api/changelog,/api/changelog/*",
                config.getValue("quarkus.http.auth.permission.changelog.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.changelog.policy", String.class));
        assertEquals("/login", config.getValue("quarkus.http.auth.permission.login.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.login.policy", String.class));
        assertEquals("/logout", config.getValue("quarkus.http.auth.permission.logout.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.logout.policy", String.class));
        assertEquals(
                "/api/invites",
                config.getValue("quarkus.http.auth.permission.invites.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.invites.policy", String.class));
        assertTrue(config.getOptionalValue("quarkus.http.auth.permission.invite-use.paths", String.class).isEmpty());
        assertTrue(config.getOptionalValue("quarkus.http.auth.permission.invite-redeem.paths", String.class).isEmpty());
        assertEquals(
                "/api/phones,/api/phones/*",
                config.getValue("quarkus.http.auth.permission.phones.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.phones.policy", String.class));
        assertEquals(
                "/api/sign-ins,/api/sign-ins/*",
                config.getValue("quarkus.http.auth.permission.sign-ins.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.sign-ins.policy", String.class));
        assertEquals(
                "/api/jobs,/api/jobs/*",
                config.getValue("quarkus.http.auth.permission.jobs.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.jobs.policy", String.class));
        assertEquals(
                "/api/instances,/api/instances/*",
                config.getValue("quarkus.http.auth.permission.instances.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.instances.policy", String.class));
        assertEquals(
                "/api/mcp,/api/mcp/*",
                config.getValue("quarkus.http.auth.permission.mcp-ops.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.mcp-ops.policy", String.class));
        assertEquals(
                "/api/account,/api/account/*",
                config.getValue("quarkus.http.auth.permission.account.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.account.policy", String.class));
        assertEquals(
                "/api/me,/api/me/*",
                config.getValue("quarkus.http.auth.permission.me.paths", String.class));
        assertEquals("authenticated", config.getValue("quarkus.http.auth.permission.me.policy", String.class));
        assertEquals("false", config.getValue("quarkus.oidc.app.tenant-enabled", String.class));
        assertTrue(config.getOptionalValue("quarkus.oidc.mcp.client-id", String.class).isEmpty());
        assertTrue(config.getOptionalValue("quarkus.http.auth.permission.mcp.paths", String.class).isEmpty());
        assertEquals("freedriver-instances", config.getValue("freedriver.instances.client-id", String.class));
        assertEquals(8, appliances.rateLimit().permits());
        assertEquals(Duration.ofSeconds(60), appliances.rateLimit().window());
        assertFalse(config.getValue("quarkus.oidc.enabled", Boolean.class));
    }
}
