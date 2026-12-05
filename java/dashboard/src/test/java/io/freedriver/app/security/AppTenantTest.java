package io.freedriver.app.security;

import io.quarkus.test.common.QuarkusTestResource;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.junit.TestProfile;
import io.smallrye.jwt.build.Jwt;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.Set;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.is;

/**
 * The app tenant accepts a freedriver-realm bearer with audience {@code freedriver-api} on
 * {@code /api/me}. The user's roles decide. azp does not.
 */
@QuarkusTest
@TestProfile(PortalBearerTest.OidcOn.class)
@QuarkusTestResource(value = AppOidc.class, restrictToAnnotatedClass = true)
class AppTenantTest {

    private static final String AUDIENCE = "freedriver-api";
    private static final String ISSUER = "https://server.example.com";
    private static final String PROBE = "/api/me/tenant-probe";

    @Test
    void a_freedriver_ios_user_with_dashboard_is_accepted() {
        given().header("Authorization", "Bearer " + token("ios-ok", Set.of("dashboard"), AUDIENCE, ISSUER, "freedriver-ios", null))
                .when().get(PROBE)
                .then()
                .statusCode(200)
                .body(is("ok"));
    }

    @Test
    void another_audience_another_issuer_or_an_expired_token_is_401() {
        given().header("Authorization", "Bearer " + token("ios-aud", Set.of("dashboard"), "other-audience", ISSUER, "freedriver-ios", null))
                .when().get(PROBE)
                .then()
                .statusCode(401);
        given().header("Authorization", "Bearer " + token("ios-iss", Set.of("dashboard"), AUDIENCE, "https://other.example", "freedriver-ios", null))
                .when().get(PROBE)
                .then()
                .statusCode(401);
        given().header("Authorization", "Bearer " + token(
                        "ios-exp", Set.of("dashboard"), AUDIENCE, ISSUER, "freedriver-ios", Instant.now().minusSeconds(3600)))
                .when().get(PROBE)
                .then()
                .statusCode(401);
    }

    @Test
    void a_bearer_on_an_uncovered_path_is_401() {
        given().header("Authorization", "Bearer " + token("ios-hello", Set.of("dashboard"), AUDIENCE, ISSUER, "freedriver-ios", null))
                .when().get("/api/hello")
                .then()
                .statusCode(401);
    }

    @Test
    void the_ios_token_is_refused_on_the_internal_paths() {
        String bearer = token("ios-internal", Set.of("dashboard", "mcp-user"), AUDIENCE, ISSUER, "freedriver-ios", null);
        given().header("Authorization", "Bearer " + bearer)
                .when().get("/api/appliances")
                .then()
                .statusCode(401);
        given().header("Authorization", "Bearer " + bearer)
                .when().get("/api/mcp/appliances")
                .then()
                .statusCode(401);
    }

    @Test
    void an_autonomy_mcp_audience_token_is_accepted_on_me_by_the_users_roles() {
        given().header("Authorization", "Bearer " + token(
                        "mcp-me", Set.of("dashboard"), AUDIENCE, ISSUER, "freedriver-autonomy-mcp", null))
                .when().get(PROBE)
                .then()
                .statusCode(200)
                .body(is("ok"));
    }

    @Test
    void a_user_without_the_role_is_403_even_when_azp_is_freedriver_ios() {
        given().header("Authorization", "Bearer " + token("ios-norole", Set.of("mcp-user"), AUDIENCE, ISSUER, "freedriver-ios", null))
                .when().get(PROBE)
                .then()
                .statusCode(403);
    }

    @Test
    void a_path_ending_app_or_internal_without_a_bearer_stays_on_cookie_sign_in() {
        cookieSignIn("/api/account/app");
        cookieSignIn("/api/account/internal");
        cookieSignIn("/api/changelog/app");
        cookieSignIn("/api/changelog/internal");
        cookieSignIn("/api/me/app");
    }

    @Test
    void a_bearer_on_hello_app_is_still_401() {
        given().header("Authorization", "Bearer not-a-jwt")
                .when().get("/api/hello/app")
                .then()
                .statusCode(401)
                .body(is("{}"));
    }

    @Test
    void a_request_without_a_bearer_stays_on_cookie_sign_in() {
        given().header("X-Requested-With", "JavaScript")
                .redirects().follow(false)
                .when().get(PROBE)
                .then()
                .statusCode(499);
        given().redirects().follow(false)
                .when().get(PROBE)
                .then()
                .statusCode(302);
    }

    private static void cookieSignIn(String path) {
        given().header("X-Requested-With", "JavaScript")
                .redirects().follow(false)
                .when().get(path)
                .then()
                .statusCode(499);
        given().redirects().follow(false)
                .when().get(path)
                .then()
                .statusCode(302);
    }

    private static String token(
            String subject, Set<String> roles, String audience, String issuer, String azp, Instant expires) {
        var builder = Jwt.preferredUserName("ada")
                .groups(roles)
                .issuer(issuer)
                .subject(subject)
                .audience(audience)
                .claim("azp", azp)
                .claim("typ", "Bearer");
        if (expires != null) {
            builder = builder.expiresAt(expires);
        }
        return builder.jws().keyId("1").sign("privateKey.jwk");
    }
}
