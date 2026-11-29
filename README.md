# freedriver-web

Public site for [freedriver.io](https://freedriver.io). Caddy terminates TLS and reverse-proxies apps. This repo is the proving-ground deploy; Lonewatt will copy the same pattern.

Designs are published at the [Freedriver docs site](https://kazetsukaimiko.github.io/freedriver-web/).

## VPS layout

```
/opt/freedriver-web/       this repo (rsync on deploy)
/opt/freedriver-secrets/   .env and other secrets (not in git)
/opt/freedriver-storage/   Docker bind mounts (Caddy certs, Postgres, Grafana, Loki, Prometheus, Mosquitto, sms, Redis)
```

The host stays thin (SSH + Docker). Deploy creates `/opt/freedriver-storage/{grafana,loki,prometheus,mosquitto,sms}` if they are missing. The sms directory is owned by uid 185.

## Stack

- Caddy 2 on 80/443
  - `freedriver.io` / `www` — 308 to `app.freedriver.io`
  - `auth.freedriver.io` — Keycloak 26
  - `app.freedriver.io` — Quinoa app behind Caddy. `/autonomy/mcp` and `/api/autonomy` go to `autonomy-mcp`.
  - `grafana.freedriver.io` — Caddy reverse-proxies Grafana (`grafana:3000`); sign-in is Keycloak OAuth
  - `mqtt.freedriver.io` — 404 on purpose (ACME HTTP-01). MQTTS is host 8883, not Caddy.
- Keycloak 26.7.5 + local Postgres 16. The image build compiles `sms-model`, `sms-api`, and `sms-client` from this checkout and adds the phone OTP provider at `/opt/keycloak/providers/freedriver-sms-otp.jar`. The jar manifest records that commit.
- `sms` — internal service at `http://sms:8080` on the compose network. The Quarkus service in `sms/` ([#107](https://github.com/kazetsukaimiko/freedriver-web/issues/107)) sends and checks sign-in codes through Twilio Verify. Compose builds `sms/src/main/docker/Dockerfile.compose`. Agreement records live on `/opt/freedriver-storage/sms`.
- Redis 7.4 on the compose network at `redis:6379` for sessions and SMS codes. Data on `/opt/freedriver-storage/redis`.
- Grafana + Loki + Prometheus + Alloy (see Observability)
- Mosquitto 2.1.2 MQTTS at `mqtt.freedriver.io:8883` (host 8883 is the public listener only; container 8883 is unpublished; no 1883). The image is `eclipse-mosquitto:2.1.2-alpine` with `iotinga/mosquitto-oauth-plugin`. Broker client id `freedriver-mqtt`. Connect notes: [docs/mqtt-connect.md](docs/mqtt-connect.md).

## Observability

Public Grafana is https://grafana.freedriver.io. Caddy reverse-proxies that host to `grafana:3000`. Sign-in is Keycloak generic OAuth (`freedriver-grafana`). Compose sets `GF_AUTH_DISABLE_LOGIN_FORM`. Break-glass is SSH to host `127.0.0.1:3000`, or `grafana cli` in the grafana container. The admin password is `GF_SECURITY_ADMIN_PASSWORD` in `/opt/freedriver-secrets/.env`. File-provisioned dashboards live under `observability/grafana/provisioning/dashboards/json/`: **Freedriver metrics** (Prometheus scrape, dashboard HTTP, JVM, Alloy Loki write, `freedriver_io_*`) and **Freedriver logs** (Loki by `compose_service`).

The Keycloak admin console listens on 127.0.0.1 on the VPS host:

```
ssh -L 3000:127.0.0.1:3000 -L 8081:127.0.0.1:8081 -i <key> <ops-user>@<DEPLOY_HOST>
```

Keycloak admin is http://127.0.0.1:8081/admin. Public `https://auth.freedriver.io/admin` returns 404; user login on that host is unchanged. `https://mqtt.freedriver.io` returns 404.

Alloy tails Docker container logs into Loki (14 days). It does not mount the Docker socket. `docker-logs-proxy` is the only Compose service with `/var/run/docker.sock`. It forwards container list and log streams, and the inspect fields Alloy needs to tail (running state and TTY), with environment and mounts removed. Prometheus keeps ~15 days and scrapes itself, Alloy, `dashboard:8080/q/metrics`, and `agent-dispatcher:8080/q/metrics` (those targets stay down until the Quarkus apps export Micrometer metrics). Loki, Prometheus, Alloy, and the proxy stay on the compose network. The proxy publishes no port. Grafana publishes `127.0.0.1:3000` for SSH break-glass. Keycloak admin binds 127.0.0.1 only.

`grafana.freedriver.io` A record is Sysadmin, same as `auth.freedriver.io`.

## App

The product app lives in `java/dashboard/`: Quarkus 3.38 (Java 23) with Quinoa serving a React TypeScript SPA. Shared Quarkus and Jackson versions live in `java/bom/`. It talks normal REST under `/api`. Auth is an OIDC BFF against Keycloak at `https://auth.freedriver.io`. It is on in the prod profile (`%prod.quarkus.oidc.enabled=true`) and off in the default, dev and test profiles, so the app starts locally with no secrets set. App details: [java/dashboard/README.md](java/dashboard/README.md).

`java/agent-dispatcher/` is the device queue on the same host. Caddy sends `/api/dispatcher`, `/mcp`, and `/dispatch/mcp` to that Compose service. OIDC is on in the prod profile and off in the default, dev, and test profiles. Contract: [`docs/device-dispatcher.md`](docs/device-dispatcher.md).

`java/autonomy-mcp/` is the appliance MCP server. Caddy sends `/autonomy/mcp` and `/api/autonomy` to that Compose service. Contract: [`docs/autonomy-mcp.md`](docs/autonomy-mcp.md).

`java/device-daemon/` is the PC client of that device API. The jar runs on the PC. The base URL is fixed at `https://app.freedriver.io`.

```shell
./mvnw -pl java/dashboard -am quarkus:dev
```

Requires Java 23. Quinoa can install Node for the UI build. Open http://localhost:8080 for the dashboard (`GET /api/hello` and `GET /api/build` are public). Production is `https://app.freedriver.io` via Caddy → the Compose `dashboard` service.

`mqtt-contract/` and `mqtt/` are reactor siblings (`io.freedriver:freedriver-mqtt-contract`, `freedriver-mqtt`). `freedriver-mqtt` holds the session interface and its Eclipse Paho client. The app builds the contract from this reactor ([docs/mqtt-contract-consume.md](docs/mqtt-contract-consume.md)).

## SMS OTP scaffold

Phone + code sign-in for house users. The `sms` service and the Keycloak `freedriver-sms-otp` authenticator share `SMS_OTP_SHARED_SECRET` from `/opt/freedriver-secrets/.env` on the VPS. `browser-freedriver` also offers WebAuthn passwordless as a later alternative after the phone/username form. Setup and flow steps: [docs/sms-otp.md](docs/sms-otp.md).

## Appliances API

`GET/POST /api/appliances` uses **mock-autonomy** for `quarkus:dev` and CI. The browser is REST only. Production serves broker state instead of that practice list. Contract: [`docs/appliances.md`](docs/appliances.md). Autonomy MQTT how-to: [`docs/autonomy-mqtt.md`](docs/autonomy-mqtt.md).

The live command route is blocked on [#25](https://github.com/kazetsukaimiko/freedriver-web/issues/25) and Security sign-off on [#27](https://github.com/kazetsukaimiko/freedriver-web/issues/27).

## Changelog

`GET /api/changelog` serves the changelog packaged in the jar at the classpath path `changelog/CHANGELOG.md` as plain text to the `portal-admin`, `dashboard` and `changelog` roles, and answers 404 while the jar has no changelog file. The portal shows it at `/changelog`, linked from the build stamp. Contract and file path for the release job: [`docs/changelog.md`](docs/changelog.md).

## Deploy

Merging the Release pull request starts **Deploy**. Running the **Deploy** workflow deploys the chosen ref. The runner builds every image this compose file builds, pushes those images to GHCR, and only then pulls them on the VPS and rsyncs this repo to `/opt/freedriver-web` as the dedicated user in `DEPLOY_USER`. A failed image build stops before that pull and before that rsync, so the VPS is left as it was. The pull stages the checkout in the deploy account's home and runs `sudo -n /usr/bin/docker compose ... pull --policy always`. A failed pull leaves `/opt/freedriver-web` unchanged. That account is not in the `docker` group. Passwordless sudo is `/usr/bin/docker compose` only, so Compose, including the pull, runs as root and reads `/opt/freedriver-secrets/.env`. The job token is not sent to the VPS. The production images are public. The VPS then runs `sudo /usr/bin/docker compose --env-file /opt/freedriver-secrets/.env --env-file .build-number.env -f docker-compose.yml -f docker-compose.ghcr.yml up -d --no-build`. The build stamp and the Keycloak provider source commit travel in `.build-number.env`, written on the host after rsync. The deploy checks that the Grafana, Loki, Prometheus, Mosquitto, and SMS storage directories exist with their expected owners, and that SMS is mode `700`. `${VAR}` interpolation reads the secrets file, not a `.env` in the git tree.

`docker-compose.ghcr.yml` holds the production image names.

Pull requests run the `prod-image` check: the full dashboard image from `java/dashboard/src/main/docker/Dockerfile.compose` with `--build-arg BUILD_NUMBER=ci`, the cert-sync image, and `docker compose config` against a dummy env file.

The image build compiles `mqtt-contract` and `mqtt` from this repo (no GitHub Packages pin). Do not commit a PAT or pass a token as a Docker ARG/ENV.

### Build number

A successful `main` deploy stamps the semver in `version.txt`. Example: `1.2.0`. The Release pull request, owned by release-please, bumps that file, the changelog heading, and `.release-please-manifest.json`. Deploy reads `version.txt` and ships that version.

That string is:

1. Written to `BUILD_NUMBER` (rsynced; not committed), used as the GHCR image tag, and passed as the Compose build arg
2. Baked into the image on the runner, before the VPS is contacted: Maven `versions:set` in the Docker builder (git POM stays `1.0.0-SNAPSHOT`) plus `-Dquarkus.application.version`
3. Annotated-tagged as `v1.2.0` on `GITHUB_SHA` **after** the VPS is up (not on PRs), when release-please has not already created that tag
4. Exposed for UX [#49](https://github.com/kazetsukaimiko/freedriver-web/issues/49) at public `GET /api/build` → `{"build":"1.2.0"}`

Local `./mvnw` and Compose builds without `BUILD_NUMBER` report `1.0.0-SNAPSHOT`. Read the stamp from `/api/build` (or `quarkus.application.version`); do not put MQTT or port 8883 in webui.

Required repository secrets:

| Secret | Value |
| --- | --- |
| `DEPLOY_HOST` | VPS host address |
| `DEPLOY_USER` | SSH login user for deploys on the VPS host |
| `DEPLOY_SSH_KEY` | private key whose public half is in the `DEPLOY_USER` account's `authorized_keys` |
| `DEPLOY_SSH_KNOWN_HOSTS` | output of `ssh-keyscan` against the `DEPLOY_HOST` address |

Pull requests also get an advisory Grok (xAI) review (`.github/workflows/grok-review.yml`). **Do not invent keys.** The grok-review environment already has `XAI_API_KEY`. A second workflow, `.github/workflows/grok-review-shadow.yml`, starts when CI is requested and publishes `Principled Engineering Review (next)` and `Security Review (next)` on the reviewed head. The required contexts stay on `grok-review.yml`. The shadow consumer logs the draft decision and the notice it would send, and the pull request stays at the readiness the production checks decide. A head with no review run, including a release pull request, gets a fresh CI run when the pull request is closed and reopened, and that requested run starts the shadow review. Re-running the existing CI jobs leaves the requested event unsent. [#614](https://github.com/kazetsukaimiko/freedriver-web/issues/614) also needs repository secrets `ANTHROPIC_API_KEY` and `OPENAI_API_KEY`, and repository variables `REVIEW_MODEL_GROK`, `REVIEW_MODEL_CLAUDE`, and `REVIEW_MODEL_GPT`. Optional Actions variable `XAI_MODEL` (default `grok-4`) remains until [#617](https://github.com/kazetsukaimiko/freedriver-web/issues/617) reads the `REVIEW_MODEL_*` names. The system prompt is kaze’s lock from [#64](https://github.com/kazetsukaimiko/freedriver-web/issues/64), copied verbatim into `.github/grok-review-prompt.md`. The job checks out the PR head and sends full touched files plus one-level-out neighbors; it is not a hunk-only marketplace action. Comments only: the job does not fail on findings, is not a merge gate, and does not count as the required human review.

Do not commit keys. Mail DNS (Proton) is owned by Sysadmin; leave it alone. `auth.freedriver.io`, `grafana.freedriver.io`, and `mqtt.freedriver.io` A records are also Sysadmin.
