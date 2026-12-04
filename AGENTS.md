# Agent rules

## Pull requests

Follow the PR follow-through mandate:

https://github.com/kazetsukaimiko/ai-tools/blob/main/sdlc/pr-follow-through/MANDATE.md

That file is the loop. It covers syncing the remote integration branch before every push, CI on the current SHA, the comment census, replies on every review surface, and staying with the pull request until it merges. The sections below are the host facts that mandate asks this repo to name. They do not relax the mandate.

## Integration branch

Fetch before any work. Branch from the first ref that exists, in this order:

1. `upstream/master`
2. `origin/master`
3. the remote HEAD (`origin/main` on this repo today)

A local `master` or `main` is that ref only after the fetch has updated it.

## Who opens, who reviews, who merges

Open the pull request as the GitHub user for your role. The default role is yuni (`kazetsukaiyuni`). A techops role uses `lonewatt-techops`. A security role uses `lonewatt-security`. Post replies as that same user.

Open the pull request as a draft.

`pr-ready-when-green` marks it ready when CI, Commitlint, and Grok review succeed on `main`. It leaves the pull request draft when the label is `keep-draft`, the base is not `main`, Grok's verdict on this head is `request-changes`, or Grok did not run.

When CI is green, read the automated review. [The Grok review on pull request 203](https://github.com/kazetsukaimiko/freedriver-web/pull/203#pullrequestreview-5579525971) is the shape of that comment. Settle it under the mandate.

The account that opened the pull request merges it by squash, once GitHub allows the merge and no review on the current head requests changes. The Release pull request is merged by TechOps.

A Coder pull request waits for the Architect's approval of its current head. The Architect does not merge it.

## Merge and deploy

Deploy starts when the Release pull request merges or when the Deploy workflow is run manually. After Deploy starts, watch GitHub Actions until it succeeds. What that workflow does, and how the build stamp is formed, is in the README under [Deploy](README.md#deploy) and [Build number](README.md#build-number).

## Confirm the running version

When Deploy succeeds, `GET https://app.freedriver.io/api/build` returns the stamp from that run. The response shape, and where the dashboard image records the stamp, is in the README under [Build number](README.md#build-number). The live `build` value has to equal that run's stamp.

## Failed Actions

When GitHub Actions fails, re-run the failed job. A failure that passes on a plain re-run, with no change to the repository, needs no issue and no pull request. When the re-run is Deploy and it passes, follow [Confirm the running version](#confirm-the-running-version).

An open pull request that causes its own red check is fixed by its author, who pushes the fix to that pull request under its existing issue.

A code repair no open pull request owns, such as a broken `main` or a failed Deploy, starts from one Project 8 issue. PM (`lonewatt-product`) files, grooms and signs that issue. The issue records the failed run, the cause and the minimum fix, and its acceptance criteria hold the acceptance test. The repair pull request closes exactly that issue.

The issue is open in freedriver-web, on Project 8, in Status Todo, In progress or In review, and carries a fresh signed brief. Detail is the [Groomed issue contract](README.md#groomed-issue-contract). The repair follows the required council depth, CODEOWNERS, Security Review and CI. The repairer checks eligibility against that contract and passes the checks the ruleset requires on the day of the repair. When the ruleset requires `Groomed Issue` and `Acceptance Criteria Review`, both pass on ordinary evidence, including a matching `grooming-approval-v1` from `kazetsukaimiko` or `lonewatt-product`, recorded independently of the pull request author.

Expedited grooming, decided on [#898](https://github.com/kazetsukaimiko/freedriver-web/issues/898), changes queue priority only. The repair issue and its pull request go ahead of other work in grooming and review. Code-owner review, Security Review and CI remain on the repair.

Open the fix as a pull request under [Pull requests](#pull-requests). After that pull request merges, follow [Merge and deploy](#merge-and-deploy). That post-merge check is part of the obligation for this repo.

When the failed Action is the gate itself and the repair cannot pass it, the repairer stops and hands the incident to Sysadmin's settings-recovery procedure in README.md. The repairer changes no ruleset, environment or secret.

## Engineering conventions

Each line names the mechanism this repo uses for that job. The [API quality gate](https://github.com/kazetsukaimiko/lonewatt-ops/blob/main/policies/architecture/api-quality-gate.md) (`kazetsukaimiko/lonewatt-ops` `policies/architecture/api-quality-gate.md`) is that rule, and that page holds its allowlists, exceptions and rollout. A class's role comes from its package: `io.freedriver.<project>[.<area>].api` holds contracts, `.impl.<name>` holds implementations, and `.service` holds service code. A module holds one role, and an artifact name needs no role suffix. Panache entities and repositories, and the Keycloak admin client, live in `impl.<name>` packages behind domain-shaped store APIs. ArchUnit enforces rules 1-4 in `mvn verify`. A new line in an ArchUnit frozen store passes only with the `freeze-new-violation` label, added by kazetsukaimiko. The `api-split` status (#748) fails a pull request that changes an API package and other main sources together. Its `api-split-override` label counts only when kazetsukaimiko adds it.

- **HTTP between services.** The JAX-RS interface in an `api` package is the contract. The server implements it. A caller injects a REST client built from that interface with `quarkus-rest-client-jackson`.
- **Roles on a contract.** An interface whose callers are signed-in users carries `@RolesAllowed`, and a REST client built from it checks that same user before the request leaves. An interface whose callers are services with their own credentials carries no role annotation. Its resource class carries `@RolesAllowed`, and Caddy answers 404 on its path. The dispatcher's host API (`/api/dispatcher/host`) is the exception: the host runs outside the compose network, so Caddy routes it, and `HostResource` still carries `@RolesAllowed("device")`.
- **Keycloak administration.** The Keycloak admin client lives in an `impl.<name>` package behind a domain-shaped store API. `quarkus-oidc-client` obtains service-account tokens.
- **Mongo.** Panache entities and repositories live in an `impl.<name>` package behind a domain-shaped store API. Filters, sorts, limits, and atomic updates run in Mongo. The repository's module creates its indexes at startup.
- **Redis.** Each service reaches Redis through `quarkus-redis-client` and its injected `RedisDataSource`.
- **MCP servers.** A tool is a `@Tool` method on `quarkus-mcp-server`. Bean Validation constraints on its arguments are the validation and the input schema. Security annotations carry its role checks.
- **MCP identity.** A tool call runs with the permissions of the user who connected.
- **Plain-Java modules.** `sms-client` runs inside Keycloak and `device-daemon` runs on user devices. Both use the JDK HTTP client and Jackson.

A pull request that hand-writes what a Quarkus extension provides says in its description what the extension lacks.
