# Appliance map and command API

Portal REST/product surface for the appliance map. **Live MQTT command publish turns on after [#25](https://github.com/kazetsukaimiko/freedriver-web/issues/25) (Keycloak admin + Grafana lockdown) is Done and Security signs off on [#27](https://github.com/kazetsukaimiko/freedriver-web/issues/27).**

The browser speaks REST. Quarkus is the portal's MQTT client, connecting to the docker-network Mosquitto broker once live commands are on.

This page is the portal REST contract. MQTT topics, JSON, TLS, and passwords: [autonomy-mqtt.md](autonomy-mqtt.md). Broker, ACL, and first-house apply: [mqtt-connect.md](mqtt-connect.md). Wire types: [mqtt-contract-consume.md](mqtt-contract-consume.md) (`io.freedriver:freedriver-mqtt-contract`). Grok MCP for the same house: [autonomy-mcp.md](autonomy-mcp.md).

`ApplianceControl` is the one router, keyed by `instanceId`. Mock event sources and the MQTT client fire/observe the same CDI bus. The last snapshot for each instance is a document in `appliance-roster`, so another dashboard process lists that instance.

## REST

Roles: `dashboard` **or** `portal-admin`.

CORS allowlist: `https://app.freedriver.io` (dev adds localhost origins).

| Method | Path | Body | Success |
| --- | --- | --- | --- |
| GET | `/api/appliances` | — | 200 `{ "instances": [ ... ], "csrfToken": "..." }` |
| POST | `/api/appliances/{instanceId}/{applianceName}` | `{ "on": false }` plus `X-CSRF-Token` | 200 that instance |
| POST | `/api/appliance-commands/{instanceId}/lists` | `{ "commands": [ { "applianceName", "on", "delay"? } ] }` plus `X-CSRF-Token` | 200 one result per entry |
| GET | `/api/appliance-commands/{instanceId}/scheduled` | — | 200 the stored pending list, or `[]` |
| DELETE | `/api/appliance-commands/{instanceId}/scheduled?applianceName=` | `X-CSRF-Token` | 204 |
| DELETE | `/api/appliance-commands/{instanceId}/scheduled/{id}` | `X-CSRF-Token` | 204 |

`instanceId` is a UUID. `applianceName` is the alias. The POST body is exactly `{ "on": bool }`. `commandId` is minted in Quarkus. HTTP keeps `on`; MQTT uses `state`.

GET:

```json
{
  "csrfToken": "…",
  "instances": [
    {
      "instanceId": "550e8400-e29b-41d4-a716-446655440000",
      "instanceName": "Cabin",
      "lastUpdated": "2026-08-26T00:00:00Z",
      "stale": false,
      "timeout": false,
      "appliances": [
        { "applianceName": "hallway", "on": false }
      ]
    }
  ]
}
```

Before any instance reports:

```json
{ "csrfToken": "…", "instances": [] }
```

Each `instanceName` is a dashboard tab. GET returns `csrfToken`. POST requires `X-CSRF-Token` matching the HttpOnly `freedriver-csrf` cookie, and so do the command-list POST and both of its DELETEs. The cookie is `Secure` in `%prod` and omits `Secure` in `%dev` on `http://localhost` and `http://127.0.0.1`. A bad or missing token is 400 with the JSON body `{}`; that one call fails and the session continues.

### Status codes

| Case | GET | POST |
| --- | --- | --- |
| No session | 401 | 401 |
| Wrong role | 403 | 403 |
| Extra JSON fields | — | 400 |
| Missing or wrong CSRF | — | 400, command dropped, body `{}` |
| Unknown `instanceId` | — | 404, command dropped |
| Unknown `applianceName` | — | 404, command dropped |
| Known instance, stale | 200, that instance `stale: true` | 409, command dropped |
| Confirmed | — | 200, `timeout: false` |
| Wait expired | — | 200, `timeout: true`, last map unchanged |
| Rate limited | — | 429 |
| Feature disabled (prod default) | 404 | 404 |

Command lists use the same session rules. A missing or wrong CSRF token on the list POST and both DELETEs is 400 with the body `{}`.

| Case | POST lists | GET scheduled | DELETE scheduled |
| --- | --- | --- | --- |
| No session | 401 | 401 | 401 |
| Wrong role | 403 | 403 | 403 |
| String boolean, numeric delay, unknown field, or a body outside the limits | 400, nothing published | — | — |
| Missing or wrong CSRF | 400, body `{}` | — | 400, body `{}` |
| Unknown house | 404, nothing published | 200 `[]` | 204, nothing published |
| Stale snapshot | 409, `InstanceView` with `stale: true`, nothing published | — | — |
| No scheduled snapshot stored | 409, no body, nothing published | 200 `[]` | — |
| Missing target | 404, nothing published | — | — |
| Pending cap full | 429, empty, `X-Freedriver-Pending-Cap: full` | — | — |
| Spent `appliances.commands` window | 429, empty, no pending-cap header | — | — |
| Feature disabled | 404 | 404 | 404 |
| Blank `applianceName`, or an id that is not a canonical UUID | — | — | 400, nothing published |

One list spends one `appliances.commands` permit. A list of 32 undelayed entries waits once, for the command timeout above, plus the publish.

After a Quarkus restart the map is empty until the next state event. The stored scheduled snapshot is in Mongo and remains.

## MQTT

Topics, JSON, retain, and the `commandId` / `appliedCommandId` handshake: [autonomy-mqtt.md](autonomy-mqtt.md).

On the portal side:

- `instanceId` is the topic segment and the REST path key. `instanceName` is the dashboard tab label.
- `appliedCommandId` completes the POST waiter.
- The portal owns reconnect / latest-per-alias behavior.

## BFF / session

Quarkus owns the OIDC code flow (`application-type=web-app`). The browser gets an HTTP-only, Secure, SameSite=Lax session cookie (Lax so the Keycloak return from auth.freedriver.io to app.freedriver.io keeps the session). The confidential client secret is `QUARKUS_OIDC_CREDENTIALS_SECRET` on the server.

Dashboard API requests send `X-Requested-With: JavaScript` (one shared fetch helper, `webui/src/api.ts`). With `java-script-auto-redirect=false`, a request without a session gets 499. The dashboard then stops polling and sends the whole page to `/login`; a switch command still waiting shows "Couldn't confirm. Check it after you sign in." for two seconds first. Sign-in returns to `/login`, which sends the browser to `/`, the dashboard. A browser opening an API path directly gets the redirect to sign-in.

Sign-out is a full page load of `GET /logout` (`quarkus.oidc.logout.path`). Quarkus clears `q_session` and redirects to Keycloak's end-session endpoint with `id_token_hint`. Keycloak returns the browser to `https://app.freedriver.io/`. An anonymous `GET /` then goes to `/login`, which shows the Keycloak sign-in form.

Map and command are fail-closed (status table above). CSRF protection is the `X-CSRF-Token` check. Sign-in is on in the prod profile (`%prod.quarkus.oidc.enabled=true`, #154).

## lastUpdated / stale / timeout

- `lastUpdated` is when **Quarkus received** a valid Topic A payload (ISO-8601 UTC).
- **Stale** = more than 20 seconds since the last valid state, or before the first one.
- POST waits up to 5 seconds (`FREEDRIVER_COMMAND_TIMEOUT`, default `5s`, hard-capped at 30s) for a state event whose `appliedCommandId` matches the command just issued. Waiters live in `ApplianceControl`.
- A command list waits once, for that same timeout. Immediate entries complete when state from that house carries `appliedCommandId` equal to the list id. Delayed entries complete when a scheduled message from that house names them. Thirty-two undelayed entries still take one wait, so the longest answer is the 30 second cap plus the time to publish the list. This does not change the timeout.
- The audit line is `when`, `instance`, `appliance`, `on`, `commandId`, `result` (`confirmed` or `timeout`), and `subject`. `subject` is the caller's OIDC `sub` (the identity `sub` attribute, otherwise the JWT subject), and it is empty when that subject is missing. The line does not include the principal name, cookies, the session id, or the MQTT password.

## Production safety

Default profile:

```
freedriver.appliances.enabled=false
freedriver.appliances.live-commands=false
freedriver.appliances.mock=false
quarkus.oidc.enabled=false
%prod.quarkus.oidc.enabled=true
```

Prod profile (`application-prod.properties`):

```
freedriver.appliances.enabled=true
freedriver.appliances.mock=false
freedriver.appliances.live-commands=true
```

Live commands are on in production (MVP). Startup refuses mock when live-commands is on.

Sign-in is on. Host-file precedence for that state is in [mqtt-connect.md](mqtt-connect.md#quarkus).

`./mvnw -pl java/dashboard -am quarkus:dev` runs **mock-autonomy** in-process on the same `ApplianceControl` bus (`%dev`): `/api/hello` and `/api/health` return 200, and `/api/appliances` serves the mock event source (one Cabin instance, six named appliances).

### One `%dev` auth path

Authorization stays **on** in `%dev` (`quarkus.security.auth.enabled-in-dev-mode` keeps its default, true). `DevOpenAuthAugmentor` in `io.freedriver.app.security` is the single open-auth type, gated with `@IfBuildProfile("dev")`. It grants principal `dev` and role `dashboard` to anonymous callers so `@RolesAllowed` runs. Appliance auth is `@RolesAllowed` in every profile.

`AppliancesDisabledFilter` in `io.freedriver.app.security` owns the feature-off URL tree (404).

`%test` uses `@TestSecurity`.

Live MQTT is `io.freedriver:freedriver-mqtt`, the session interface and its Eclipse Paho client. The app CDI adapter (`MqttLiveClient`) talks to the same `ApplianceControl` bus, connects when `freedriver.mqtt.instance-ids` is set or, if that is blank, when the host instance-id file names an appliances topic. Startup still fails when `live-commands` and `mock` are both true. A failed state connection does not stop the portal. `MqttBrokers` requires a docker-network host (`freedriver.io` names throw), port 8883, TLS, and exact topics. `freedriver.mqtt` is a mapped object (host, port, tls, username, trust-certificate). Host and env vars: [mqtt-connect.md](mqtt-connect.md#quarkus).

App MQTT logs use the logger `io.freedriver.mqtt`. No line includes a password, a payload, or an exception message. State logs appear when `freedriver.mqtt.instance-ids` is set. Command logs are on when live-commands is on (prod).

- INFO `mqtt connecting`, `mqtt connected` (first session and every reconnect, from Paho `connectComplete`), and `mqtt disconnected reason=`.
- INFO `mqtt resubscribed topics=` after every reconnect. A clean session drops broker subscriptions, so the stored topics are subscribed again off the Paho comms thread.
- DEBUG `mqtt state received instance= appliances=` for each accepted state message. INFO `mqtt state summary instance= messages= lastHeardAgo=` once a minute for each configured instance (`lastHeardAgo=never` when that home has not reported).
- WARN `mqtt state rejected topic= reason=schema|unknown-instance`.
- INFO `mqtt command sent commandId= instance= appliance= state= user=` when a command is published. The user is the signed-in principal name, read on the request and passed to the adapter as a string. WARN `mqtt command unacknowledged ... timeoutMs=` when no matching state arrives within the same clamped `command-timeout` the confirm wait uses. WARN `mqtt command failed commandId= instance= reason=publish-failed` when a live command does not publish. The audit line above is the acknowledgement.
- WARN `mqtt connect failed reason=connect-failed` when the session does not connect. WARN `mqtt config unreadable name= reason=read-failed` when the instance-id file or the api password file cannot be read.
- WARN `mqtt resubscribe failed topic= reason=subscribe-failed` when a stored topic is not subscribed again after reconnect.
- INFO `mqtt instance subscription instance= outcome=` when a house's topics are subscribed, unsubscribed, or that subscribe fails. WARN `mqtt instances refresh failed reason=not-configured`, `reason=group-missing`, `reason=list-failed status=<code>`, or `reason=transport` when the house list cannot be read. An empty reason is `reason=list-failed`.
- DEBUG `mqtt metrics received instance=` for each accepted metrics message. WARN `mqtt metrics rejected topic= reason=` when a metrics message is dropped.
- INFO `mqtt house instance= outcome=` when a house is created, reset, or refused.
