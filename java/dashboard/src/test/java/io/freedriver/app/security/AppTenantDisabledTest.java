package io.freedriver.app.security;

import io.quarkus.test.common.QuarkusTestResource;
import io.quarkus.test.junit.QuarkusTest;
import io.quarkus.test.junit.TestProfile;
import io.smallrye.jwt.build.Jwt;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.is;

/**
 * While the app tenant is off, a freedriver-ios bearer on {@code /api/me} is 401 from
 * {@link McpBearerFilter}. A request with no bearer still gets cookie sign-in.
 */
@QuarkusTest
@TestProfile(PortalBearerTest.OidcOn.class)
@QuarkusTestResource(value = AppTenantOffOidc.class, restrictToAnnotatedClass = true)
class AppTenantDisabledTest {

    @Test
    void a_freedriver_ios_bearer_is_401_while_the_tenant_is_off() {
        String token = Jwt.preferredUserName("ada")
                .groups(Set.of("dashboard"))
                .issuer("https://server.example.com")
                .subject("ios-off")
                .audience("freedriver-api")
                .claim("azp", "freedriver-ios")
                .claim("typ", "Bearer")
                .jws().keyId("1").sign("privateKey.jwk");
        given().header("Authorization", "Bearer " + token)
                .when().get("/api/me/tenant-probe")
                .then()
                .statusCode(401)
                .body(is("{}"));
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
    void a_request_without_a_bearer_still_gets_cookie_sign_in() {
        given().header("X-Requested-With", "JavaScript")
                .redirects().follow(false)
                .when().get("/api/me/tenant-probe")
                .then()
                .statusCode(499);
        given().redirects().follow(false)
                .when().get("/api/me/tenant-probe")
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
}
