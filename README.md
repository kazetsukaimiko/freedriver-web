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

## Groomed issue contract

The contract module is `.github/scripts/groomed_issue_contract.py`. It holds the brief parser, the criteria digest, the two versioned records, the generation rule and the shared names. The gate is unpublished. Later cards import this module.

The parser follows HTE plugin commit `1cba7a300802cd2ef373303e24001ec184f47bc8` (`hte_board/markdown_brief.py`). Frozen expectations live in `.github/scripts/fixtures/groomed_issue/`, including that commit in `PLUGIN_COMMIT`. The Web CI maintainer updates the module and the fixtures together when the plugin's parsing rule changes. A CRLF heading yields no brief. Normalization runs inside the fingerprint, after the heading search. A wrapped list line joins with one space. A bold label outside the plugin's six labels stays inside the current section.

`criteria-digest v1` is the SHA-256 hex of the parsed acceptance-criteria items joined by one newline. An empty criteria list has no digest.

`grooming_revision` is the 16-hex fingerprint in the signed brief marker, the revision the reviewer saw. A fresh approval is required when the current issue differs. A missing marker cannot attest to a reviewed revision. `marker_revision` returns that marker only when it is 16 lowercase hex, and returns nothing otherwise. A present brief with no usable marker is `stale_brief` with a null `grooming_revision`. `missing_brief` stays the case where the brief section is absent. An approval attests the criteria and the freeform text. Goal, scope, out of scope, design notes and open questions sit outside that attestation.

Approval version `grooming-approval-v1`, zip member `approval.json`, artifact name `grooming-approval-v1-{owner}-{repo}-{issue_number}-a{attempt}`. Each retry keeps its own name. Fields, all present: `version`, `repository`, `issue_node_id`, `issue_number`, `criteria_digest`, `grooming_revision`.

Evaluation version `grooming-evaluation-v1`, zip member `evaluation.json`, artifact name `grooming-evaluation-v1-pr-{pr_number}-a{run_attempt}`. The review path, the scan and the manual dispatch share that name shape. Fields: `version`, `repository`, `pr_number`, `head_sha`, `issue_repository`, `issue_node_id`, `issue_number`, `eligibility`, `criteria_digest`, `grooming_revision`, `result`, `reason`, `run_id`, `run_attempt`. Every key is present. A value is null only where the reason table says so.

| Kind | Workflow | Event |
| --- | --- | --- |
| approval | `.github/workflows/grooming-approval.yml` | `workflow_dispatch` |
| review evaluation | `.github/workflows/groomed-issue.yml` | `workflow_run` |
| scan evaluation | `.github/workflows/groomed-issue-scan.yml` | `schedule` |
| manual evaluation | `.github/workflows/groomed-issue-scan.yml` | `workflow_dispatch` |

Trusted ref: `refs/heads/main`. The review `workflow_run` source is `.github/workflows/ci.yml` with action `requested`.

Generations order by run id, then attempt, as integers, so 10 ranks after 9. The input key is head SHA, governing issue node id, eligibility, criteria digest and grooming revision, read from one evaluation record. Two keys are equal when all five fields are equal. Change detection compares the result, the reason and the input key of two evaluation records. When identical inputs still fail and the diagnosis changes, the consumer publishes the new reason.

Publication group `groomed-issue-pr-{pr_number}` applies to the two evaluation workflows. Every writer in the group sets `cancel-in-progress: false` and `queue: max`. The approval workflow stays outside the group. [GitHub concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency) gives `queue: max` a pending limit of 100; further runs are cancelled, and FIFO order is not guaranteed.

Status contexts: `Groomed Issue` and `Acceptance Criteria Review`. Passing board Status values are Todo, In progress and In review.

Field forms apply to non-null values. Repository strings match `owner/name`. A head SHA is 40 lowercase hex, a criteria digest is 64 lowercase hex, and a grooming revision is 16 lowercase hex. Numbers and generation are positive integers. JSON `true` and `false` are rejected. An issue node id is `I_` plus letters, digits, `_` or `-`, or legacy base64 of the ASCII text `05:Issue` plus digits.

| Reason | Result | Issue identity | Eligibility | Criteria digest | Grooming revision |
| --- | --- | --- | --- | --- | --- |
| ok | success | present | Todo, In progress or In review | present | present |
| no_reference | failure | null | null | null | null |
| multiple_references | failure | null | null | null | null |
| pr_lookup_failed | failure | null | null | null | null |
| unreadable_issue | failure | null | null | null | null |
| cross_repository | failure | present | null | null | null |
| closed_issue | failure | present | null | null | null |
| board_lookup_failed | failure | present | null | null | null |
| missing_token | failure | present | null | null | null |
| off_board | failure | present | null | null | null |
| ineligible_status | failure | present | Other, Grooming, Waiting, Running epics or Done | null | null |
| missing_brief | failure | present | Todo, In progress or In review | null | null |
| stale_brief | failure | present | Todo, In progress or In review | null | null or 16 hex |
| empty_criteria | failure | present | Todo, In progress or In review | null | present |
| missing_approval | failure | present | a listed Status | present | present |
| approval_mismatch | failure | present | a listed Status | present | present |
| self_approval | failure | present | a listed Status | present | present |
| approval_lookup_failed | failure | present | a listed Status | present | present |
| inputs_changed | failure | all present or all null | null or a listed Status | null or 64 hex | null or 16 hex |

Pull request identity (`repository`, `pr_number`, `head_sha`) and generation (`run_id`, `run_attempt`) are present on every evaluation record. `inputs_changed` records the newly observed snapshot. `changed_reason` returns the current reason when the result, the reason, or the input key differs, and returns nothing when all three match. Identical inputs that still fail with a new reason publish that reason.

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

## Main Merge ruleset recovery

This section is the recovery for repository ruleset **Main Merge**, id `20889115`, when a repair pull request is blocked because a required grooming context is itself broken. The two contexts are `Groomed Issue` and `Acceptance Criteria Review`, named in [Groomed issue contract](#groomed-issue-contract). Changing the ruleset needs the repository's Administration permission. Sysadmin performs every ruleset read and write below with an installation token of the `lonewatt-sysadmin` GitHub App, issued for this repository only. No personal token and no other role's token is used. `kazetsukaimiko` records a separate typed approval for each incident before any setting changes. The window relaxes the gate for every pull request, so the steps stay inside the approval and a 15-minute limit.

A plain re-run, a repair that can pass the gate, and every other failed Action follow [Failed Actions](AGENTS.md#failed-actions). This recovery applies only when the repair pull request cannot pass one or both of those two grooming contexts because the context is broken. Recovery for any other required context waits on the owner widening this section.

The update API replaces the rules array. Each change and the restore send a body built from the admin read taken in the capture step: `name`, `target`, `enforcement`, `bypass_actors`, `conditions`, and the full `rules` array (deletion, non_fast_forward, pull_request with its parameters, and required_status_checks with `strict_required_status_checks_policy` and each context's `integration_id`). The temporary body matches that restore body. The only difference is that the approved failing contexts are omitted from `required_status_checks`. `bypass_actors` stays `[]`. The pull request rule (code-owner review and stale-review dismissal), the deletion rule, and the non-fast-forward rule stay as captured. The repair pull request still needs every remaining required check and its code-owner review.

### 1. Typed approval

On the incident issue, before any ruleset read is acted on and before any setting change, `kazetsukaimiko` writes the approval in a comment. The comment names the repair pull request, its exact head SHA (40 lowercase hex), the failing context or contexts (each one of `Groomed Issue` and `Acceptance Criteria Review`), and the expiry time as an absolute UTC timestamp. One incident, one approval. A later head, a different pull request, or a different context needs a new comment.

Ask for that approval on a head that already contains `main` and whose remaining required checks and code-owner review are already green. Required checks are strict, and a fresh run outlasts the 15-minute window. The approval still names whatever head `kazetsukaimiko` writes down; a later push is a new head under step 5.

### 2. Capture the baseline

Sysadmin reads the ruleset with that installation token and saves the response on the incident issue before building either body. A read whose `bypass_actors` is null was made without the Administration permission and is the wrong credential. Continue only when `bypass_actors` is an empty list. Stop on any other value, including null, and leave the ruleset as it is. A non-empty list is a bypass grant this procedure does not cover. Record the entry on the incident issue, change nothing, and report it to `kazetsukaimiko`.

```bash
gh api -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  /repos/kazetsukaimiko/freedriver-web/rulesets/20889115 > baseline.json
jq -e '.bypass_actors == []' baseline.json
jq '{name, target, enforcement, bypass_actors, conditions, rules}' baseline.json > restore.json
```

`restore.json` is the restore body. Save it on the incident issue before the protection change. Build the temporary body from `restore.json` and from the contexts named in the approval, stored as a JSON array in `DROP` (one or both of the two grooming names, each present on the captured checks list):

```bash
jq -e --argjson drop "$DROP" '
  ($drop | length) >= 1
  and ($drop | all(. == "Groomed Issue" or . == "Acceptance Criteria Review"))
  and ([.rules[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context] as $have
    | $drop | all(. as $c | $have | index($c) != null))
' restore.json
jq --argjson drop "$DROP" '
  .rules |= map(
    if .type == "required_status_checks" then
      .parameters.required_status_checks |= map(select(.context as $c | $drop | index($c) | not))
    else . end)
' restore.json > change.json
```

Compare `change.json` to `restore.json`. The diff is only the omission of the approved contexts. Any other difference stops the procedure before the PUT.

### 3. Freeze merges and pause auto-merge

Before the PUT, comment on the incident issue that a manual merge freeze is in force: only the approved repair pull request may merge until the ruleset is restored and this comment says the freeze has ended. Mention every account that merges: the author of each open pull request, `lonewatt-techops`, and the owner of the Release pull request. Merging the Release pull request starts [Deploy](#deploy).

Record every open pull request's auto-merge state and method, including the repair:

```bash
gh pr list -R kazetsukaimiko/freedriver-web --state open --limit 200 \
  --json number,author,autoMergeRequest,headRefOid,title,url > open-prs.json
```

Save `open-prs.json` on the incident issue. `autoMergeRequest` null means auto-merge is off. A non-null value holds `mergeMethod`. Turn auto-merge off on every open pull request where it is on, the repair included:

```bash
jq -r '.[] | select(.autoMergeRequest != null) | .number' open-prs.json \
  | while read -r n; do gh pr merge -R kazetsukaimiko/freedriver-web "$n" --disable-auto; done
```

Immediately before the PUT, list open pull requests again, including any opened since the first list. Disable auto-merge on any that still have it, and repeat until one list shows `autoMergeRequest` null on every open pull request. That list is the one that stands at the change.

### 4. Change the ruleset and read it back

The 15-minute timer starts when this PUT succeeds. Record `updated_at` from the fresh read-back below as the change time. The deadline is the earliest of that time plus 15 minutes, the approval's expiry, and the moment the repair merge completes. An approval whose expiry is later than 15 minutes after the change still ends at 15 minutes.

```bash
gh api --method PUT -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  /repos/kazetsukaimiko/freedriver-web/rulesets/20889115 \
  --input change.json
gh api -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  /repos/kazetsukaimiko/freedriver-web/rulesets/20889115 > readback.json
```

The read-back is admin-visible (`bypass_actors` is an empty list, the same rule as the capture) and matches `change.json` on `name`, `target`, `enforcement`, `bypass_actors`, `conditions`, and `rules`:

```bash
jq -e --slurpfile want change.json '
  def core: {name, target, enforcement, bypass_actors, conditions, rules};
  (.bypass_actors == []) and (core == ($want[0] | core))
' readback.json
```

An unreadable ruleset, a null `bypass_actors`, or any other difference stops the merge. PUT `restore.json` with the same request shape, then verify with the restore check in step 6 before any further attempt.

### 5. Merge the approved head

Merge only the repair pull request, only at the approved SHA, and only while the read-back in step 4 still matches. `headRefOid` equals the approved SHA, `reviewDecision` is `APPROVED`, and every context still required on the temporary ruleset is green on that SHA. The account that opened the repair pull request merges it, as [Who opens, who reviews, who merges](AGENTS.md#who-opens-who-reviews-who-merges) requires. Sysadmin's App changes the ruleset and does not merge.

```bash
gh pr view REPAIR -R kazetsukaimiko/freedriver-web \
  --json headRefOid,reviewDecision,statusCheckRollup
gh pr merge REPAIR -R kazetsukaimiko/freedriver-web \
  --squash --match-head-commit APPROVED_SHA
```

`--match-head-commit` refuses a head other than `APPROVED_SHA`. On that refusal, or if the head has moved since the approval, skip the merge. Restore and verify immediately (step 6), and wait for a new typed approval before another attempt. After a merge, one `gh pr view` records the head that was approved, the commit that landed, and the merge time. `headRefOid` must equal `APPROVED_SHA`.

```bash
gh pr view REPAIR -R kazetsukaimiko/freedriver-web \
  --json headRefOid,mergeCommit,mergedAt
```

A push to the repair branch during the window is a new head. Leave auto-merge off on the repair for the whole window so a later push cannot merge itself when the remaining checks go green.

### 6. Restore and verify

Restore at the earliest of the repair merge, the approval expiry, or 15 minutes after the change time, including when the repair is still open. PUT the saved `restore.json`:

```bash
gh api --method PUT -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  /repos/kazetsukaimiko/freedriver-web/rulesets/20889115 \
  --input restore.json
gh api -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  /repos/kazetsukaimiko/freedriver-web/rulesets/20889115 > restored.json
jq -e --slurpfile base baseline.json '
  def core: {name, target, enforcement, bypass_actors, conditions, rules};
  (.bypass_actors == []) and (core == ($base[0] | core))
' restored.json
```

The freeze and the auto-merge pause stay until that check succeeds. A failed or unreadable read is another restore from the same `restore.json` and another fresh GET. The pause stays through that retry.

After the check succeeds, list commits on `main` since the change time and record each SHA on the incident issue:

```bash
gh api -H "Accept: application/vnd.github+json" \
  "/repos/kazetsukaimiko/freedriver-web/commits?sha=main&since=CHANGE_TIME" \
  --paginate --jq '.[] | {sha, message: .commit.message, date: .commit.committer.date}'
```

The approved repair squash is the expected merge. Investigate every other SHA. When one is the Release pull request, check whether Deploy started and record the runs plus the live build stamp:

```bash
gh run list -R kazetsukaimiko/freedriver-web --workflow Deploy \
  --created ">=CHANGE_TIME" --json databaseId,headSha,status,conclusion,event,url
curl -fsS https://app.freedriver.io/api/build
```

Reconcile auto-merge from the saved `open-prs.json`. For each pull request that is still open and had `autoMergeRequest` set, turn auto-merge back on with the recorded `mergeMethod`. A pull request that merged or closed during the window stays as it is. Then comment on the incident issue that the freeze has ended, mentioning the same accounts as the freeze comment.
