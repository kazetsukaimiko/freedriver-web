package io.freedriver.app.security;

import java.util.HashMap;
import java.util.Map;

/** Wiremock realm with the app tenant left disabled. */
public class AppTenantOffOidc extends InternalOidc {

    @Override
    public Map<String, String> start() {
        Map<String, String> conf = new HashMap<>(super.start());
        conf.put("quarkus.oidc.app.tenant-enabled", "false");
        conf.put("quarkus.oidc.app.auth-server-url", conf.get("quarkus.oidc.auth-server-url"));
        conf.put("quarkus.oidc.app.token.issuer", "https://server.example.com");
        return conf;
    }
}
