# Changelog

## [1.11.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.10.0...v1.11.0) (2026-12-05)


### Features

* **dashboard:** add the command-list store and strict reader ([#931](https://github.com/kazetsukaimiko/freedriver-web/issues/931)) ([52c3e79](https://github.com/kazetsukaimiko/freedriver-web/commit/52c3e7938228f29c31970600eee2c1b31780a709))
* **dashboard:** serve appliance command lists ([#936](https://github.com/kazetsukaimiko/freedriver-web/issues/936)) ([a2659e2](https://github.com/kazetsukaimiko/freedriver-web/commit/a2659e246531aeec642c293d619daea39d364021))
* **keycloak:** define the freedriver-ios audience check ([#852](https://github.com/kazetsukaimiko/freedriver-web/issues/852)) ([e99e78b](https://github.com/kazetsukaimiko/freedriver-web/commit/e99e78bb570eea7818896b9aef24904da854a19d))


### Refactors

* **ci:** move MemoryHitWindow into io.freedriver.ratelimit.testing ([#928](https://github.com/kazetsukaimiko/freedriver-web/issues/928)) ([1acd349](https://github.com/kazetsukaimiko/freedriver-web/commit/1acd3495b7367ae5b182dd8d4b17f92eb9f84a40)), closes [#927](https://github.com/kazetsukaimiko/freedriver-web/issues/927)

## [1.10.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.9.0...v1.10.0) (2026-11-27)


### Features

* **ci:** count a lambda as its holding class ([#864](https://github.com/kazetsukaimiko/freedriver-web/issues/864)) ([6e25531](https://github.com/kazetsukaimiko/freedriver-web/commit/6e25531c19d9825e776d4fb77586b92a95138eda)), closes [#848](https://github.com/kazetsukaimiko/freedriver-web/issues/848)
* **dashboard:** add the latest scheduled snapshot store ([#815](https://github.com/kazetsukaimiko/freedriver-web/issues/815)) ([da61170](https://github.com/kazetsukaimiko/freedriver-web/commit/da611700baf9df83f19a33c67c7545e6ab851877))
* **dashboard:** declare GET /api/me for the signed-in caller ([#856](https://github.com/kazetsukaimiko/freedriver-web/issues/856)) ([6d0cf84](https://github.com/kazetsukaimiko/freedriver-web/commit/6d0cf847cc51358bc99ac53a7dd65032f83a0ebb)), closes [#831](https://github.com/kazetsukaimiko/freedriver-web/issues/831)
* **dispatcher:** mark fire-and-forget starts and carry the finish deadline in the host contract ([#795](https://github.com/kazetsukaimiko/freedriver-web/issues/795)) ([a445ee8](https://github.com/kazetsukaimiko/freedriver-web/commit/a445ee835164466423031141082c90a982b46fb7))
* **keycloak:** allow portal-admin on the kaze phone check ([#844](https://github.com/kazetsukaimiko/freedriver-web/issues/844)) ([3a6106a](https://github.com/kazetsukaimiko/freedriver-web/commit/3a6106a0c850770f56e03e5f2682481f3334e68b))


### Bug Fixes

* **ci:** count an anonymous API implementation on its holder ([#862](https://github.com/kazetsukaimiko/freedriver-web/issues/862)) ([2d1ad9c](https://github.com/kazetsukaimiko/freedriver-web/commit/2d1ad9cac19deb3875411f0da8ae3fad7fa22609)), closes [#840](https://github.com/kazetsukaimiko/freedriver-web/issues/840)
* **ci:** report an anonymous API implementation held by a contract type ([#863](https://github.com/kazetsukaimiko/freedriver-web/issues/863)) ([76dad9c](https://github.com/kazetsukaimiko/freedriver-web/commit/76dad9cf8e18fc4a6dc1f4459a90c54348fd5d71)), closes [#847](https://github.com/kazetsukaimiko/freedriver-web/issues/847)
* **ci:** report refused dependencies inside anonymous classes ([#859](https://github.com/kazetsukaimiko/freedriver-web/issues/859)) ([85a2c6e](https://github.com/kazetsukaimiko/freedriver-web/commit/85a2c6effa94946a6591fb86789b25df1395511d))

## [1.9.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.8.0...v1.9.0) (2026-11-24)


### Features

* **dashboard:** define the command-list HTTP contract ([#755](https://github.com/kazetsukaimiko/freedriver-web/issues/755)) ([faa5a22](https://github.com/kazetsukaimiko/freedriver-web/commit/faa5a22c968a458cdc618f2a927cbc93b73c4da0))
* **dashboard:** document the stale-snapshot refusal on the command-list route ([#812](https://github.com/kazetsukaimiko/freedriver-web/issues/812)) ([ed0b31e](https://github.com/kazetsukaimiko/freedriver-web/commit/ed0b31e7e89e5303b789f45aa27a8c20c59e43c5)), closes [#807](https://github.com/kazetsukaimiko/freedriver-web/issues/807)
* **dashboard:** reach Keycloak admin on the internal address ([#730](https://github.com/kazetsukaimiko/freedriver-web/issues/730)) ([a209c32](https://github.com/kazetsukaimiko/freedriver-web/commit/a209c322fe5424ac8e733c3365b7608a0837edd0))
* **dashboard:** speak a full pending cap apart from the rate window ([#727](https://github.com/kazetsukaimiko/freedriver-web/issues/727)) ([d15b928](https://github.com/kazetsukaimiko/freedriver-web/commit/d15b92831864b7bbd3ec4de746da7814346073e9))
* **dispatcher:** share list_agents state on listDevices ([#726](https://github.com/kazetsukaimiko/freedriver-web/issues/726)) ([218831f](https://github.com/kazetsukaimiko/freedriver-web/commit/218831f69e1e49575a5a0e359820aae22b063fda))
* **mqtt:** grant command-lists and scheduled topics ([#722](https://github.com/kazetsukaimiko/freedriver-web/issues/722)) ([0b7dbee](https://github.com/kazetsukaimiko/freedriver-web/commit/0b7dbee23dacfea80c2492994405a66fc8018ad8))


### Bug Fixes

* **dispatcher:** parse the roster report answer ([#739](https://github.com/kazetsukaimiko/freedriver-web/issues/739)) ([cdba152](https://github.com/kazetsukaimiko/freedriver-web/commit/cdba152989dd46b7859687d8daaf53df30253eb0)), closes [#735](https://github.com/kazetsukaimiko/freedriver-web/issues/735)
* **keycloak:** share one connector redirect URI ([#731](https://github.com/kazetsukaimiko/freedriver-web/issues/731)) ([bcd71ec](https://github.com/kazetsukaimiko/freedriver-web/commit/bcd71ec3708d351aa9d129cd6339a1d9ee52d3dd))


### Refactors

* **dispatcher:** refuse a retired daemon mode ([#734](https://github.com/kazetsukaimiko/freedriver-web/issues/734)) ([d4e6e62](https://github.com/kazetsukaimiko/freedriver-web/commit/d4e6e6276037cde006b9b16bdf657bc4ca26a8a1))

## [1.8.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.7.0...v1.8.0) (2026-11-21)


### Features

* **dashboard:** cap pending scheduled switches per subject ([#690](https://github.com/kazetsukaimiko/freedriver-web/issues/690)) ([b405f77](https://github.com/kazetsukaimiko/freedriver-web/commit/b405f775522fbd21fa68bd533c824b12420bb487))
* **dashboard:** rate-limit a stored appliance switch ([#675](https://github.com/kazetsukaimiko/freedriver-web/issues/675)) ([9b74ed2](https://github.com/kazetsukaimiko/freedriver-web/commit/9b74ed23a6ab2c739b73b69a8f5a0e72915441a3)), closes [#548](https://github.com/kazetsukaimiko/freedriver-web/issues/548)
* **dashboard:** switch several appliances in one MCP call ([#592](https://github.com/kazetsukaimiko/freedriver-web/issues/592)) ([e6c64ac](https://github.com/kazetsukaimiko/freedriver-web/commit/e6c64ac406858d7fb0267a2a59198f8398021f46)), closes [#584](https://github.com/kazetsukaimiko/freedriver-web/issues/584)
* **dashboard:** the MQTT broker handlers are timed under freedriver.mqtt.handler ([#604](https://github.com/kazetsukaimiko/freedriver-web/issues/604)) ([f723d79](https://github.com/kazetsukaimiko/freedriver-web/commit/f723d790d6f95f4eadd3c00b56af112649b2a62f)), closes [#594](https://github.com/kazetsukaimiko/freedriver-web/issues/594)
* **dispatcher:** every class declares its role, and a service holds no state in memory ([#611](https://github.com/kazetsukaimiko/freedriver-web/issues/611)) ([3e4bcd7](https://github.com/kazetsukaimiko/freedriver-web/commit/3e4bcd7e2c313d429201822e1e38d0a4b738c127)), closes [#608](https://github.com/kazetsukaimiko/freedriver-web/issues/608)
* **dispatcher:** list the seven OpenBot agents on the roster ([#649](https://github.com/kazetsukaimiko/freedriver-web/issues/649)) ([accd8cf](https://github.com/kazetsukaimiko/freedriver-web/commit/accd8cfc178fa4f28a613def138a64c3a4284315)), closes [#588](https://github.com/kazetsukaimiko/freedriver-web/issues/588)
* **dispatcher:** list_agents says how old its answer is and shows UNKNOWN or OFFLINE ([#606](https://github.com/kazetsukaimiko/freedriver-web/issues/606)) ([a99c61a](https://github.com/kazetsukaimiko/freedriver-web/commit/a99c61af65950820e3b07b662235bce5e9447075)), closes [#587](https://github.com/kazetsukaimiko/freedriver-web/issues/587)
* **dispatcher:** read the OpenBot webhook address from configuration ([#605](https://github.com/kazetsukaimiko/freedriver-web/issues/605)) ([30cf82e](https://github.com/kazetsukaimiko/freedriver-web/commit/30cf82e25ccdc1676eb6780c3a47334d48b73985)), closes [#541](https://github.com/kazetsukaimiko/freedriver-web/issues/541)
* **dispatcher:** the device daemon's OpenBot mode is the dispatch connector ([#607](https://github.com/kazetsukaimiko/freedriver-web/issues/607)) ([9f8e02e](https://github.com/kazetsukaimiko/freedriver-web/commit/9f8e02ec30a7628062c64c5fc8f60392fb7ed39b)), closes [#538](https://github.com/kazetsukaimiko/freedriver-web/issues/538)
* **keycloak:** apply one-year tokens when grok.com registers a client ([#640](https://github.com/kazetsukaimiko/freedriver-web/issues/640)) ([08a4493](https://github.com/kazetsukaimiko/freedriver-web/commit/08a4493255b1dc62b1024d35cca6d1c00d9eff0d)), closes [#566](https://github.com/kazetsukaimiko/freedriver-web/issues/566)
* **mqtt:** add command-list and scheduled contract types ([#659](https://github.com/kazetsukaimiko/freedriver-web/issues/659)) ([ac7dfe5](https://github.com/kazetsukaimiko/freedriver-web/commit/ac7dfe5a8d25c3d857dd6702f45806fccf5ee45b)), closes [#635](https://github.com/kazetsukaimiko/freedriver-web/issues/635)
* **sms:** one US phone number definition for dashboard, sms and Keycloak ([#643](https://github.com/kazetsukaimiko/freedriver-web/issues/643)) ([bdc7fcf](https://github.com/kazetsukaimiko/freedriver-web/commit/bdc7fcf6c53d91991bfb3d4a4c09438423f2a2b3)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)


### Bug Fixes

* **ci:** pair a reworded store rule with its old file ([#712](https://github.com/kazetsukaimiko/freedriver-web/issues/712)) ([2cd3808](https://github.com/kazetsukaimiko/freedriver-web/commit/2cd38086d35f7f457b7f5937e185b1880867d7aa)), closes [#685](https://github.com/kazetsukaimiko/freedriver-web/issues/685)
* **deploy:** the public app host answers 404 for the dashboard's management paths ([#601](https://github.com/kazetsukaimiko/freedriver-web/issues/601)) ([1e72957](https://github.com/kazetsukaimiko/freedriver-web/commit/1e72957d5db89e96c4779968529b2c61fbf4e59b)), closes [#593](https://github.com/kazetsukaimiko/freedriver-web/issues/593)
* **dispatcher:** the connector's finish on a finished job answers its state and keeps the agent's result ([#596](https://github.com/kazetsukaimiko/freedriver-web/issues/596)) ([20aad97](https://github.com/kazetsukaimiko/freedriver-web/commit/20aad970c38c6f1dfce2f6f65e0dea7716118c68))
* **keycloak:** match script and theme phone checks to the stored US form ([#677](https://github.com/kazetsukaimiko/freedriver-web/issues/677)) ([4b4c8a0](https://github.com/kazetsukaimiko/freedriver-web/commit/4b4c8a07f8c019c73ebccacc9f88e0f040f0f4b5)), closes [#641](https://github.com/kazetsukaimiko/freedriver-web/issues/641)
* **keycloak:** separate a failed provider list from a missing one ([#713](https://github.com/kazetsukaimiko/freedriver-web/issues/713)) ([08484ce](https://github.com/kazetsukaimiko/freedriver-web/commit/08484ce68882495ba1370d5423972c787fadefa6))


### Refactors

* **dashboard:** rate-limit buckets are an enum ([#645](https://github.com/kazetsukaimiko/freedriver-web/issues/645)) ([93d824c](https://github.com/kazetsukaimiko/freedriver-web/commit/93d824c3421877348823674b5b5636a70684361a)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)
* **dashboard:** time blocking I/O with Micrometer @Timed ([#599](https://github.com/kazetsukaimiko/freedriver-web/issues/599)) ([3b56b75](https://github.com/kazetsukaimiko/freedriver-web/commit/3b56b75219438d8c56b12665d5a648e9ad5dd380)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)
* **dispatcher:** find the layering edge by adapter role ([#663](https://github.com/kazetsukaimiko/freedriver-web/issues/663)) ([2af41b2](https://github.com/kazetsukaimiko/freedriver-web/commit/2af41b2d8a7d78cf400335b099a60b5963b19174)), closes [#647](https://github.com/kazetsukaimiko/freedriver-web/issues/647)
* **dispatcher:** name adapter roles in the layering because-texts ([#688](https://github.com/kazetsukaimiko/freedriver-web/issues/688)) ([e1ce456](https://github.com/kazetsukaimiko/freedriver-web/commit/e1ce45633fd965b1e17182973f50926af6de6285)), closes [#661](https://github.com/kazetsukaimiko/freedriver-web/issues/661)
* **dispatcher:** one package per architecture role ([#664](https://github.com/kazetsukaimiko/freedriver-web/issues/664)) ([112ff7e](https://github.com/kazetsukaimiko/freedriver-web/commit/112ff7eede0409ce73ad7c927a4ace3a97ee1909))
* **keycloak:** ship the login theme in the provider jar ([#653](https://github.com/kazetsukaimiko/freedriver-web/issues/653)) ([52a84af](https://github.com/kazetsukaimiko/freedriver-web/commit/52a84af2f0b401c11ae46933d951bf8c18a73b43)), closes [#626](https://github.com/kazetsukaimiko/freedriver-web/issues/626)
* **mqtt:** keep the session and the Paho client in one module ([#642](https://github.com/kazetsukaimiko/freedriver-web/issues/642)) ([ab1123a](https://github.com/kazetsukaimiko/freedriver-web/commit/ab1123ad3964adb3d4b39dbeb1abde994826010a)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)

## [1.7.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.6.0...v1.7.0) (2026-11-18)


### Features

* **keycloak:** a sign-in page left open renews itself instead of timing out ([#554](https://github.com/kazetsukaimiko/freedriver-web/issues/554)) ([f7b01c4](https://github.com/kazetsukaimiko/freedriver-web/commit/f7b01c4b59fa28b749ef8abc67f23799f089b6e8))
* **keycloak:** default offline_access on OpenBot MCP sign-in ([#543](https://github.com/kazetsukaimiko/freedriver-web/issues/543)) ([0c05358](https://github.com/kazetsukaimiko/freedriver-web/commit/0c05358470be588e1773fa7d71bdbedefd73239e)), closes [#534](https://github.com/kazetsukaimiko/freedriver-web/issues/534)


### Bug Fixes

* **dashboard:** log invite failures without a stack trace ([bb6549e](https://github.com/kazetsukaimiko/freedriver-web/commit/bb6549ecfae389302c627c79bb6505b36a188e94))
* **keycloak:** keep one-year tokens for OpenBot and grok.com ([#568](https://github.com/kazetsukaimiko/freedriver-web/issues/568)) ([f88c153](https://github.com/kazetsukaimiko/freedriver-web/commit/f88c153dc9e6aafaf67f91b6992a20c8ed953414)), closes [#565](https://github.com/kazetsukaimiko/freedriver-web/issues/565)

## [1.6.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.5.2...v1.6.0) (2026-11-16)


### Features

* **auth:** carry the connecting user's token from autonomy-mcp to the dashboard ([#518](https://github.com/kazetsukaimiko/freedriver-web/issues/518)) ([bde2077](https://github.com/kazetsukaimiko/freedriver-web/commit/bde2077c8930a4b5554077dbcca551502d202717)), closes [#475](https://github.com/kazetsukaimiko/freedriver-web/issues/475)
* **dashboard:** give each named rate limit its own window per caller ([#549](https://github.com/kazetsukaimiko/freedriver-web/issues/549)) ([1f8b84b](https://github.com/kazetsukaimiko/freedriver-web/commit/1f8b84ba6da88ab9e669931dcb2bd9c6cee30303)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)
* **dashboard:** remove the self-service invite flow ([#524](https://github.com/kazetsukaimiko/freedriver-web/issues/524)) ([44d12dc](https://github.com/kazetsukaimiko/freedriver-web/commit/44d12dcc8491a0a9cb7f502126acd4f61c812c53)), closes [#521](https://github.com/kazetsukaimiko/freedriver-web/issues/521)
* **dashboard:** subscribe MQTT to houses as they are provisioned ([#525](https://github.com/kazetsukaimiko/freedriver-web/issues/525)) ([18f83cd](https://github.com/kazetsukaimiko/freedriver-web/commit/18f83cd3a792e2cf2cb0eea0b27373f84024dd78)), closes [#483](https://github.com/kazetsukaimiko/freedriver-web/issues/483)
* **deploy:** set each service replica count with one number ([#519](https://github.com/kazetsukaimiko/freedriver-web/issues/519)) ([ec3fca7](https://github.com/kazetsukaimiko/freedriver-web/commit/ec3fca7831ff97fb282941731ba2226f937319da)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **dispatcher:** a host REST API where a program takes each job once ([#542](https://github.com/kazetsukaimiko/freedriver-web/issues/542)) ([bdbd52c](https://github.com/kazetsukaimiko/freedriver-web/commit/bdbd52c282007a64776b5c511729f2886294c6ff)), closes [#537](https://github.com/kazetsukaimiko/freedriver-web/issues/537)
* **dispatcher:** add quarkus-smallrye-health for in-network probes ([#489](https://github.com/kazetsukaimiko/freedriver-web/issues/489)) ([226c383](https://github.com/kazetsukaimiko/freedriver-web/commit/226c3838f3ed63887482a7ebee6eb7ec9e7921a2)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **keycloak:** enable token exchange for autonomy MCP ([#495](https://github.com/kazetsukaimiko/freedriver-web/issues/495)) ([4d37447](https://github.com/kazetsukaimiko/freedriver-web/commit/4d3744734b2b5415da3a6834da5687bdb3de599d)), closes [#491](https://github.com/kazetsukaimiko/freedriver-web/issues/491)
* **mosquitto:** grant api a pattern ACL for all houses ([#496](https://github.com/kazetsukaimiko/freedriver-web/issues/496)) ([808389d](https://github.com/kazetsukaimiko/freedriver-web/commit/808389d14936cb9a597f93b3828e41615022c8ab)), closes [#486](https://github.com/kazetsukaimiko/freedriver-web/issues/486)


### Bug Fixes

* **ci:** pin MCP replicas with a Caddy cookie ([115201d](https://github.com/kazetsukaimiko/freedriver-web/commit/115201d5db564341d6bbfe0cdc13640d65116e57)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **ci:** pin MCP stickiness with Authorization fallback ([b176b79](https://github.com/kazetsukaimiko/freedriver-web/commit/b176b79e53e2dbbe93fe0ef0fa53c54644c39fab)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **ci:** pin smoke dashboard Keycloak to compose listener ([9844465](https://github.com/kazetsukaimiko/freedriver-web/commit/984446554b43c6885b716d16982556dafc74a79b)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **ci:** POST invite SPI on the compose Keycloak listener ([bdd6256](https://github.com/kazetsukaimiko/freedriver-web/commit/bdd6256f53a4944729b77b6842eab1de918dd975)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **ci:** queue the smoke claim race with submitNow ([62e8ce8](https://github.com/kazetsukaimiko/freedriver-web/commit/62e8ce8a2e878d41c8a543cbf68f23425fee625b)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **ci:** read mongosh insert count past the prompt ([8746df2](https://github.com/kazetsukaimiko/freedriver-web/commit/8746df245a8e6b2673990147d07c19df0ec85b69)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **ci:** skip forbidden pr-ready convert ([#502](https://github.com/kazetsukaimiko/freedriver-web/issues/502)) ([5fa1c96](https://github.com/kazetsukaimiko/freedriver-web/commit/5fa1c968338c5bcf44a9dbe4dd3875ec0e39e3e0)), closes [#501](https://github.com/kazetsukaimiko/freedriver-web/issues/501)
* **ci:** skip hostname checks on the smoke invite TLS bucket ([8726e36](https://github.com/kazetsukaimiko/freedriver-web/commit/8726e360cb26c08bc95728deecaef6c25a7c1cd1)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **ci:** trust the smoke Caddy CA on the invite rest-client ([bdf390d](https://github.com/kazetsukaimiko/freedriver-web/commit/bdf390d80003f3b0e9f0ed22df55d9e5d86eaad5)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **keycloak:** index invite SPI as a CDI bean ([9708200](https://github.com/kazetsukaimiko/freedriver-web/commit/97082007325f081c248eb1acf61a62da298d3b98)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **keycloak:** index invite SPI with a class @Path ([06b1a8f](https://github.com/kazetsukaimiko/freedriver-web/commit/06b1a8fa3b619dd1fee40b21c1c07f7a04eb8c67)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **keycloak:** index invite SPI with Jandex, drop class @Path ([41d3a5c](https://github.com/kazetsukaimiko/freedriver-web/commit/41d3a5c0b2f460d647962018dba5343c65ef119a)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **keycloak:** index the invite realm resource for RESTEasy ([024579d](https://github.com/kazetsukaimiko/freedriver-web/commit/024579d4eccf913a3dc2f0742938736d517fe571)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **keycloak:** map realm roles onto OpenBot client-credentials tokens ([594bfc7](https://github.com/kazetsukaimiko/freedriver-web/commit/594bfc7bacc8f1131a99a365deced558fb376673)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)
* **keycloak:** pass portal-jobs scope mapping on stdin ([#507](https://github.com/kazetsukaimiko/freedriver-web/issues/507)) ([19dac05](https://github.com/kazetsukaimiko/freedriver-web/commit/19dac051d054fde1056a408677895a6beeb6d551)), closes [#481](https://github.com/kazetsukaimiko/freedriver-web/issues/481)
* **keycloak:** put dispatcher-admin on the portal-jobs access token ([#516](https://github.com/kazetsukaimiko/freedriver-web/issues/516)) ([d9d0f9b](https://github.com/kazetsukaimiko/freedriver-web/commit/d9d0f9b09c2342451572f39207f91815ac776466)), closes [#481](https://github.com/kazetsukaimiko/freedriver-web/issues/481)
* **keycloak:** return invite SPI as the indexed JAX-RS resource ([ce60816](https://github.com/kazetsukaimiko/freedriver-web/commit/ce608162529efeffd9be2c9187a5cd89fa463b50)), closes [#488](https://github.com/kazetsukaimiko/freedriver-web/issues/488)


### Refactors

* **dashboard:** one ServerExceptionMapper class per service ([#514](https://github.com/kazetsukaimiko/freedriver-web/issues/514)) ([5979d1f](https://github.com/kazetsukaimiko/freedriver-web/commit/5979d1f7a0338c10358b4bd467d30e4b5ba5d720)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)
* **dashboard:** put CDI on Quarkus mechanisms ([#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482) CDI group) ([#512](https://github.com/kazetsukaimiko/freedriver-web/issues/512)) ([2edcb59](https://github.com/kazetsukaimiko/freedriver-web/commit/2edcb59d5e9b22b15fe8f1d8146e8ab42192539f))
* **dashboard:** read feature settings through @ConfigMapping ([#517](https://github.com/kazetsukaimiko/freedriver-web/issues/517)) ([6fd7db4](https://github.com/kazetsukaimiko/freedriver-web/commit/6fd7db4d500aec9f7507512d779b2c7becc66981)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)
* **sms:** rate-limit phones with a CDI interceptor ([#520](https://github.com/kazetsukaimiko/freedriver-web/issues/520)) ([7a2aa4b](https://github.com/kazetsukaimiko/freedriver-web/commit/7a2aa4b1cb0482975fb0072e9666db9683905733)), closes [#482](https://github.com/kazetsukaimiko/freedriver-web/issues/482)

## [1.5.2](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.5.1...v1.5.2) (2026-11-14)


### Bug Fixes

* **ci:** ship the memory hit window as a module, not a test jar ([#506](https://github.com/kazetsukaimiko/freedriver-web/issues/506)) ([6adc2fd](https://github.com/kazetsukaimiko/freedriver-web/commit/6adc2fd2020ba0101197cf670da280745aa89555)), closes [#477](https://github.com/kazetsukaimiko/freedriver-web/issues/477)


### Refactors

* **dashboard:** call services through REST clients built from the JAX-RS interfaces ([#492](https://github.com/kazetsukaimiko/freedriver-web/issues/492)) ([1df098b](https://github.com/kazetsukaimiko/freedriver-web/commit/1df098ba728e05f3afad239f3bcf7b57682d71b9)), closes [#473](https://github.com/kazetsukaimiko/freedriver-web/issues/473)
* **dashboard:** claim scheduled switches in Mongo ([#497](https://github.com/kazetsukaimiko/freedriver-web/issues/497)) ([9c61460](https://github.com/kazetsukaimiko/freedriver-web/commit/9c614608777961005acadea55c8bd80c4558e5a4)), closes [#478](https://github.com/kazetsukaimiko/freedriver-web/issues/478)
* **dashboard:** make Keycloak admin calls with the Keycloak admin client ([#499](https://github.com/kazetsukaimiko/freedriver-web/issues/499)) ([7a130c6](https://github.com/kazetsukaimiko/freedriver-web/commit/7a130c649272aa221faa2f83e6d58482ecb1e7d4)), closes [#474](https://github.com/kazetsukaimiko/freedriver-web/issues/474)
* **dashboard:** read other services' rows through their APIs ([#503](https://github.com/kazetsukaimiko/freedriver-web/issues/503)) ([589e715](https://github.com/kazetsukaimiko/freedriver-web/commit/589e715d65faf1f23a82bd6bf30e9c27160ea9a7)), closes [#481](https://github.com/kazetsukaimiko/freedriver-web/issues/481)
* **dispatcher:** keep jobs in typed Mongo repositories with atomic transitions ([#494](https://github.com/kazetsukaimiko/freedriver-web/issues/494)) ([2965649](https://github.com/kazetsukaimiko/freedriver-web/commit/2965649f8cd5d87fce780e62132fa2df0437e48e)), closes [#476](https://github.com/kazetsukaimiko/freedriver-web/issues/476)
* **dispatcher:** serve both MCP servers from quarkus-mcp-server and share MCP support ([#509](https://github.com/kazetsukaimiko/freedriver-web/issues/509)) ([e8b33ca](https://github.com/kazetsukaimiko/freedriver-web/commit/e8b33ca90377c079e2fc24bc09e1f2dbd2479ad0)), closes [#443](https://github.com/kazetsukaimiko/freedriver-web/issues/443) [#479](https://github.com/kazetsukaimiko/freedriver-web/issues/479)
* **sms:** give each service one managed Redis client ([#498](https://github.com/kazetsukaimiko/freedriver-web/issues/498)) ([db7f83f](https://github.com/kazetsukaimiko/freedriver-web/commit/db7f83fc13e8bf81e35b076443fe2102a34de194)), closes [#477](https://github.com/kazetsukaimiko/freedriver-web/issues/477)
* **sms:** keep invites and SMS consents in Mongo through Panache ([#500](https://github.com/kazetsukaimiko/freedriver-web/issues/500)) ([d25c8a4](https://github.com/kazetsukaimiko/freedriver-web/commit/d25c8a4d8bd2d10783b15ad58a40836150f310df)), closes [#480](https://github.com/kazetsukaimiko/freedriver-web/issues/480)

## [1.5.1](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.5.0...v1.5.1) (2026-11-13)


### Bug Fixes

* **dashboard:** fire a delayed switch from mongo ([#467](https://github.com/kazetsukaimiko/freedriver-web/issues/467)) ([fb8f976](https://github.com/kazetsukaimiko/freedriver-web/commit/fb8f97620134c570b3f45a5749527a4a5c27c921))

## [1.5.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.4.0...v1.5.0) (2026-11-13)


### Features

* **dashboard:** return the house list from list appliances ([8db6780](https://github.com/kazetsukaimiko/freedriver-web/commit/8db6780407414a41cc9f745c2a0354ef903b9224))
* **dashboard:** return the house list from list appliances ([c85cf64](https://github.com/kazetsukaimiko/freedriver-web/commit/c85cf64f5aa2d30b0e2dcc12fa7cfe47456deb9b)), closes [#464](https://github.com/kazetsukaimiko/freedriver-web/issues/464)
* **dispatcher:** list jobs this caller submitted ([9a0940b](https://github.com/kazetsukaimiko/freedriver-web/commit/9a0940b14ba657cdf27a2464989c38d0db5e5f27))
* **dispatcher:** list jobs this caller submitted ([1bbc9d9](https://github.com/kazetsukaimiko/freedriver-web/commit/1bbc9d94ef5ce55cd94a876b39cc7dad1565e711)), closes [#460](https://github.com/kazetsukaimiko/freedriver-web/issues/460)
* **keycloak:** grant kaze mcp-user for autonomy MCP ([b51274e](https://github.com/kazetsukaimiko/freedriver-web/commit/b51274e9cce7038b6169f77536292a3c2f144130))
* **keycloak:** put autonomy MCP audience on Grok DCR tokens ([a840b5b](https://github.com/kazetsukaimiko/freedriver-web/commit/a840b5b2daf77ff5886fd748d7bc6fb265ef6dbc))
* **keycloak:** put autonomy MCP audience on Grok DCR tokens ([1b32f58](https://github.com/kazetsukaimiko/freedriver-web/commit/1b32f58b51120c380d74e413decfe378dca01e46)), closes [#462](https://github.com/kazetsukaimiko/freedriver-web/issues/462)

## [1.4.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.3.0...v1.4.0) (2026-11-12)


### Features

* **dashboard:** accept an optional delay on switch_appliance ([0966026](https://github.com/kazetsukaimiko/freedriver-web/commit/096602641c535fd0a4780016e34a48a1beaf07f2))
* **dashboard:** accept an optional delay on switch_appliance ([db29919](https://github.com/kazetsukaimiko/freedriver-web/commit/db299191c18fae00b4b0143361ac6b0cba1a5cbb))
* **keycloak:** map mcp-user onto DCR autonomy tokens ([556176a](https://github.com/kazetsukaimiko/freedriver-web/commit/556176a9584bd0411e1f4e20862b13103f2895a3))
* **keycloak:** map mcp-user onto DCR autonomy tokens ([1437405](https://github.com/kazetsukaimiko/freedriver-web/commit/1437405475f861fd28a9923136b169a2e8f10e43)), closes [#453](https://github.com/kazetsukaimiko/freedriver-web/issues/453)
* **keycloak:** trust grok.com for anonymous DCR ([047b60b](https://github.com/kazetsukaimiko/freedriver-web/commit/047b60bbc9754d91a0f9ed8390d1c747429ba653))
* **keycloak:** trust grok.com for anonymous DCR ([b3a3a20](https://github.com/kazetsukaimiko/freedriver-web/commit/b3a3a200fe04cccdb7676791b808904fbb23dcfa)), closes [#112](https://github.com/kazetsukaimiko/freedriver-web/issues/112)


### Bug Fixes

* **dashboard:** accept DCR client ids on autonomy MCP ([05c91ce](https://github.com/kazetsukaimiko/freedriver-web/commit/05c91ce76ec90f6a98eda025819e80ef7a1a7602))
* **dashboard:** accept DCR client ids on autonomy MCP ([1854b7b](https://github.com/kazetsukaimiko/freedriver-web/commit/1854b7b1d84a890a3ef6755a697faae0655b1e08))

## [1.3.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.2.0...v1.3.0) (2026-11-12)


### Features

* **dashboard:** store autonomy MCP sessions in Redis ([9a28bbc](https://github.com/kazetsukaimiko/freedriver-web/commit/9a28bbcb0e3f4d0dd7339135cda8c31b29e1aca4))
* **dashboard:** store autonomy MCP sessions in Redis ([78eec79](https://github.com/kazetsukaimiko/freedriver-web/commit/78eec79399531186e9b76c4756bc373d49af05c0)), closes [#419](https://github.com/kazetsukaimiko/freedriver-web/issues/419)
* **dashboard:** store the appliance roster in Mongo ([e77d585](https://github.com/kazetsukaimiko/freedriver-web/commit/e77d5852682a920e0a0269f423c704444f627717))
* **dashboard:** store the appliance roster in Mongo ([542cca5](https://github.com/kazetsukaimiko/freedriver-web/commit/542cca5ba0ed2587cf4bbbd32f59f32e972a6be3))
* **deploy:** add unpublished Redis singleton ([291668f](https://github.com/kazetsukaimiko/freedriver-web/commit/291668f99c3cdacfa694582f56e8a2736fce19d8))
* **deploy:** add unpublished Redis singleton ([541627e](https://github.com/kazetsukaimiko/freedriver-web/commit/541627e0b32ed7bdb9d600d9f633a9d601ddc282)), closes [#444](https://github.com/kazetsukaimiko/freedriver-web/issues/444)
* **dispatcher:** keep dispatch jobs in the dashboard Mongo database ([f535b1d](https://github.com/kazetsukaimiko/freedriver-web/commit/f535b1dd79c38076e7ff47904720acce5494ce61))
* **dispatcher:** keep dispatch jobs in the dashboard Mongo database ([ddde6fc](https://github.com/kazetsukaimiko/freedriver-web/commit/ddde6fcbc3e38a1eaf5cfd33f4c06708e42d9a1f))
* **dispatcher:** return a job id without waiting on OpenBot ([3c0fe8a](https://github.com/kazetsukaimiko/freedriver-web/commit/3c0fe8a542ec1065cf58350153fefd5bab72b030))
* **dispatcher:** return a job id without waiting on OpenBot ([31c5f5f](https://github.com/kazetsukaimiko/freedriver-web/commit/31c5f5fefdd0c46e547662031e0c949f56655810))
* **dispatcher:** return submit_job immediately when the wait is omitted ([1c7f688](https://github.com/kazetsukaimiko/freedriver-web/commit/1c7f688198acf95b14d2c28fb49556fca469e427))
* **dispatcher:** return submit_job immediately when the wait is omitted ([4c22541](https://github.com/kazetsukaimiko/freedriver-web/commit/4c22541998756c648c70133ff157a246594d130b)), closes [#398](https://github.com/kazetsukaimiko/freedriver-web/issues/398)
* **dispatcher:** serve dispatcher MCP with Quarkus MCP server ([92aa2a2](https://github.com/kazetsukaimiko/freedriver-web/commit/92aa2a2f6213154635daa2c969d17befde3d1345))
* **dispatcher:** serve dispatcher MCP with the Quarkus MCP server ([58eaddd](https://github.com/kazetsukaimiko/freedriver-web/commit/58eaddd04b1c812699637491f5974ecd846f9b88))
* **dispatcher:** share job waits across processes ([965f38f](https://github.com/kazetsukaimiko/freedriver-web/commit/965f38f24e1397e668b6a7fc07eb46b341a51bec))
* **dispatcher:** share job waits across processes ([6183f9a](https://github.com/kazetsukaimiko/freedriver-web/commit/6183f9a7ddf34b098a2774bf2332864e8586eaae))
* **dispatcher:** store MCP sessions in Redis ([eda859f](https://github.com/kazetsukaimiko/freedriver-web/commit/eda859ff54bc6951f9f3ead12656213c2af218da))
* **dispatcher:** store on_busy with each sent job ([2529518](https://github.com/kazetsukaimiko/freedriver-web/commit/252951817eb86cdb82a6a177630aa530dba72d16))
* **dispatcher:** wake job waits through Redis ([98d2baf](https://github.com/kazetsukaimiko/freedriver-web/commit/98d2bafee77dcdfca66d71a550304e1ef3061992))
* **sms:** keep short rate-limit windows in Redis ([9f4f43f](https://github.com/kazetsukaimiko/freedriver-web/commit/9f4f43fca504acaa09477efcb4843c857a2c08b1))
* **sms:** keep short rate-limit windows in Redis ([b501d20](https://github.com/kazetsukaimiko/freedriver-web/commit/b501d20145ab9ac91cfb2344e4ba0ce6f3e4815e)), closes [#446](https://github.com/kazetsukaimiko/freedriver-web/issues/446)
* **sms:** keep the daily send cap in Mongo ([517d146](https://github.com/kazetsukaimiko/freedriver-web/commit/517d1466c91e7d313ec299548045285b01111195))
* **sms:** keep the daily send cap in Mongo ([d81feaf](https://github.com/kazetsukaimiko/freedriver-web/commit/d81feaf52fe620f493347b6271657d6fd1cfdcff)), closes [#447](https://github.com/kazetsukaimiko/freedriver-web/issues/447)
* **sms:** store each phone number as its own document ([c7187e1](https://github.com/kazetsukaimiko/freedriver-web/commit/c7187e12fc04136cdd6045a748e55fbc1954f99a))
* **sms:** store each phone number as its own document ([b492205](https://github.com/kazetsukaimiko/freedriver-web/commit/b4922057fc5750adf22e430bafaabb4cb623aff5))
* **sms:** store each sign-in time as its own document ([1d63627](https://github.com/kazetsukaimiko/freedriver-web/commit/1d636274e118b4fc354c7aa79865896bf0209a7d))
* **sms:** store each sign-in time as its own document ([bab027d](https://github.com/kazetsukaimiko/freedriver-web/commit/bab027d128fff846622f570fb0e09c05a9ba63de))
* **sms:** store open verifications in Redis ([d8dfde7](https://github.com/kazetsukaimiko/freedriver-web/commit/d8dfde77ffac49e38a6770e70e80dfe852eb74b6))
* **sms:** store open verifications in Redis ([35d467c](https://github.com/kazetsukaimiko/freedriver-web/commit/35d467c814f8b66dabf9ed4220e6cc49497e35a5))


### Bug Fixes

* **deploy:** copy hit-window into the image builds ([9ad40d9](https://github.com/kazetsukaimiko/freedriver-web/commit/9ad40d96d604e8584202534a6e67bec83228e6f0)), closes [#446](https://github.com/kazetsukaimiko/freedriver-web/issues/446)
* **dispatcher:** make JobStore the Mongo-backed queue ([95821d2](https://github.com/kazetsukaimiko/freedriver-web/commit/95821d28c6c4c686e8c5036d2b0082aaa400786f))
* **dispatcher:** read dispatch jobs from Mongo on each call ([c19ea9a](https://github.com/kazetsukaimiko/freedriver-web/commit/c19ea9ade37c1fd7a4eda723c38c5104cfa70229))


### Reverts

* **dispatcher:** restore the hand-rolled MCP server ([4adb253](https://github.com/kazetsukaimiko/freedriver-web/commit/4adb2531650d6d6c6ea80f8ddb6488dcc1d82b04))

## [1.2.0](https://github.com/kazetsukaimiko/freedriver-web/compare/v1.1.0...v1.2.0) (2026-11-10)


### Features

* also notify OpenBot on CI success ([e75102e](https://github.com/kazetsukaimiko/freedriver-web/commit/e75102e2251934aa4099b99efdd292935dd7b2ab))
* **auth:** accept Keycloak bearer tokens on the MCP path ([529a5f3](https://github.com/kazetsukaimiko/freedriver-web/commit/529a5f3a0cf2dc4b9a73a8405efcc531348701ae))
* **auth:** accept Keycloak bearer tokens on the MCP path ([83c3bac](https://github.com/kazetsukaimiko/freedriver-web/commit/83c3baca40b1ae35bac079bb32ed96c13532570d)), closes [#199](https://github.com/kazetsukaimiko/freedriver-web/issues/199)
* **ci:** mark draft PRs ready when checks pass ([f27c6db](https://github.com/kazetsukaimiko/freedriver-web/commit/f27c6db0a5254ab457bbc6700a5f14b4845c7eca))
* **ci:** mark draft PRs ready when checks pass ([dbc49ad](https://github.com/kazetsukaimiko/freedriver-web/commit/dbc49add73bd2716cfc8bb2deef49e1562215ed3)), closes [#374](https://github.com/kazetsukaimiko/freedriver-web/issues/374)
* **ci:** notify OpenBot on failed CI/CD runs ([9068205](https://github.com/kazetsukaimiko/freedriver-web/commit/90682057ec0970c3a4af6ced13befb7304381bd5))
* **ci:** notify OpenBot on PR review and close ([a86be98](https://github.com/kazetsukaimiko/freedriver-web/commit/a86be9850796792fcbc085727a4996da0d1a9249))
* **dashboard:** add the autonomy MCP server ([2a03679](https://github.com/kazetsukaimiko/freedriver-web/commit/2a036790658414077089c4319aba2ebc2f26013c))
* **dashboard:** set and change password from the signed-in dashboard ([80e886a](https://github.com/kazetsukaimiko/freedriver-web/commit/80e886a0cd3c795bfc46beca332b498a9dd094da))
* **dashboard:** set and change password from the signed-in dashboard ([590921c](https://github.com/kazetsukaimiko/freedriver-web/commit/590921c341769da65ea444e1eba6d16331947c35)), closes [#379](https://github.com/kazetsukaimiko/freedriver-web/issues/379)
* **dashboard:** start Keycloak passkey registration from Account ([a6aafa9](https://github.com/kazetsukaimiko/freedriver-web/commit/a6aafa94b0f7d9eb55a06185783c116212852267))
* **dashboard:** start Keycloak passkey registration from Account ([77ab4cb](https://github.com/kazetsukaimiko/freedriver-web/commit/77ab4cba00a26b04e45144d4390b4783e75b2ffc)), closes [#380](https://github.com/kazetsukaimiko/freedriver-web/issues/380)
* **dispatcher:** claim dispatcher jobs as an OpenBot worker ([e51a58d](https://github.com/kazetsukaimiko/freedriver-web/commit/e51a58df09fa2662ac122b8e91ed4b4221e2ce0a))
* **dispatcher:** claim dispatcher jobs as an OpenBot worker ([6e39680](https://github.com/kazetsukaimiko/freedriver-web/commit/6e396802889d7b6dd4563ef34a6aea8439d7fb4e)), closes [#362](https://github.com/kazetsukaimiko/freedriver-web/issues/362)
* **dispatcher:** enable prod-only OIDC with issuer and azp locks ([3a96036](https://github.com/kazetsukaimiko/freedriver-web/commit/3a960362f01127b1bb45dd328944998fd1272893)), closes [#211](https://github.com/kazetsukaimiko/freedriver-web/issues/211)
* **dispatcher:** let the host poll MCP and drop the device HTTP API ([07723c7](https://github.com/kazetsukaimiko/freedriver-web/commit/07723c788c457c5128bd037dda7dc3c77bbc8bc7))
* **dispatcher:** let the host poll MCP and drop the device HTTP API ([df065ac](https://github.com/kazetsukaimiko/freedriver-web/commit/df065ac76f6f1ad58ace1ecdf32340738f3950eb))
* **dispatcher:** list agents for Grok ([7cb6622](https://github.com/kazetsukaimiko/freedriver-web/commit/7cb6622f712297c182ef181d1a17de3461f546a5))
* **dispatcher:** list agents for Grok ([e8ee8ad](https://github.com/kazetsukaimiko/freedriver-web/commit/e8ee8ad5884e88f9380189902d12f92ecf096e74)), closes [#397](https://github.com/kazetsukaimiko/freedriver-web/issues/397)
* **dispatcher:** list agents for Grok ([#403](https://github.com/kazetsukaimiko/freedriver-web/issues/403)) ([7cb6622](https://github.com/kazetsukaimiko/freedriver-web/commit/7cb6622f712297c182ef181d1a17de3461f546a5))
* **dispatcher:** ping OpenBot when a job is queued ([07fdc34](https://github.com/kazetsukaimiko/freedriver-web/commit/07fdc346d42e37b4dd227cad27ee0f62e19a92eb))
* **dispatcher:** ping OpenBot when a job is queued ([10b1fdf](https://github.com/kazetsukaimiko/freedriver-web/commit/10b1fdf346ccc97f2204ea685eed73311e5e4426)), closes [#398](https://github.com/kazetsukaimiko/freedriver-web/issues/398)
* **keycloak:** add 1-year grok.com client for appliances MCP ([76bee1f](https://github.com/kazetsukaimiko/freedriver-web/commit/76bee1fd35b598a50ccff7204660bd81dff57669))
* **keycloak:** add 1-year grok.com client for appliances MCP ([c242406](https://github.com/kazetsukaimiko/freedriver-web/commit/c24240624d7406fe1b58503fcae0c22dfbe1523f)), closes [#112](https://github.com/kazetsukaimiko/freedriver-web/issues/112)
* **keycloak:** add freedriver-grafana client and roles ([3ad3761](https://github.com/kazetsukaimiko/freedriver-web/commit/3ad3761f2cfca2c83d186ab9f056e9cc8527e50a))
* **keycloak:** add freedriver-grafana client and roles ([a78d52c](https://github.com/kazetsukaimiko/freedriver-web/commit/a78d52cf0cc5d61bf5e13496e93d1bd4838c11b9)), closes [#349](https://github.com/kazetsukaimiko/freedriver-web/issues/349)
* **keycloak:** add WebAuthn passwordless to browser-freedriver ([ef5daa6](https://github.com/kazetsukaimiko/freedriver-web/commit/ef5daa621cb3ab76de49a47d3478480324c48346))
* **keycloak:** add WebAuthn passwordless to browser-freedriver ([1d89840](https://github.com/kazetsukaimiko/freedriver-web/commit/1d898408fda3db1873a3f39d996773f1bddffe2f)), closes [#354](https://github.com/kazetsukaimiko/freedriver-web/issues/354)
* **keycloak:** disable grok-mcp client and 404 /autonomy/mcp ([c707fb1](https://github.com/kazetsukaimiko/freedriver-web/commit/c707fb128bb8f393e9825f4823dd2532c997095a))
* **keycloak:** disable grok-mcp client and 404 /autonomy/mcp ([0649c13](https://github.com/kazetsukaimiko/freedriver-web/commit/0649c13d0292736c681d7f440c10b06c50fe54e3)), closes [#112](https://github.com/kazetsukaimiko/freedriver-web/issues/112)
* **keycloak:** enable freedriver-grok-mcp with grok.com callback ([c2458c6](https://github.com/kazetsukaimiko/freedriver-web/commit/c2458c6eb1a5e9ed951bc8bd4dbc56bdd5629791))
* **keycloak:** enable freedriver-grok-mcp with grok.com callback ([94a7f20](https://github.com/kazetsukaimiko/freedriver-web/commit/94a7f20dbc52e476b41938874aab2ab85a461c21)), closes [#333](https://github.com/kazetsukaimiko/freedriver-web/issues/333)
* **keycloak:** lengthen realm session timeouts ([a03e7be](https://github.com/kazetsukaimiko/freedriver-web/commit/a03e7be7e13d5deb7a9e4da85b49eaca46fcaf9f))
* **keycloak:** lengthen realm session timeouts ([aefa0e2](https://github.com/kazetsukaimiko/freedriver-web/commit/aefa0e2aeb1b3cf3600b80a610b6800fd8d6e6aa)), closes [#353](https://github.com/kazetsukaimiko/freedriver-web/issues/353)
* **keycloak:** offer password only after OTP send fail or timeout ([86acd7c](https://github.com/kazetsukaimiko/freedriver-web/commit/86acd7c24e322b6c31e69ff1d4b1ddf6ec53cbbd))
* **keycloak:** offer password only after OTP send fail or timeout ([fb36867](https://github.com/kazetsukaimiko/freedriver-web/commit/fb36867d9a20ae5905bba43c57dcd15be7415126)), closes [#381](https://github.com/kazetsukaimiko/freedriver-web/issues/381)
* **keycloak:** persist OpenBot MCP client freedriver-openbot ([46ee751](https://github.com/kazetsukaimiko/freedriver-web/commit/46ee751b486a0a6cd6ce2415b36980f8b99bf3e6))
* **keycloak:** persist OpenBot MCP client freedriver-openbot ([2171908](https://github.com/kazetsukaimiko/freedriver-web/commit/2171908b46c97548f4626b1d38656245e73ddac3)), closes [#399](https://github.com/kazetsukaimiko/freedriver-web/issues/399)
* **keycloak:** pin OpenBot MCP Sign-in redirect ([5d9749c](https://github.com/kazetsukaimiko/freedriver-web/commit/5d9749cc080b883a8d95ecc87ae10d9132d7b1a7))
* **keycloak:** pin OpenBot MCP Sign-in redirect ([c75415d](https://github.com/kazetsukaimiko/freedriver-web/commit/c75415d765051227a0635f69ef8b6cf6f4e6bdac)), closes [#398](https://github.com/kazetsukaimiko/freedriver-web/issues/398)
* **keycloak:** provision one house as a Keycloak user ([4b7e57f](https://github.com/kazetsukaimiko/freedriver-web/commit/4b7e57f1fcaacb584cbf57a774417c764199af8f))
* **keycloak:** provision one house as a Keycloak user ([586f6d6](https://github.com/kazetsukaimiko/freedriver-web/commit/586f6d6d891a1c9e55b18e5bb313a9a6841caf69)), closes [#319](https://github.com/kazetsukaimiko/freedriver-web/issues/319)
* **keycloak:** source device client ids from the secrets env file ([231c001](https://github.com/kazetsukaimiko/freedriver-web/commit/231c0019349c9f21792db5365915698695585829))
* **keycloak:** source device client ids from the secrets env file ([f8fbab4](https://github.com/kazetsukaimiko/freedriver-web/commit/f8fbab49de08643ec842b582020ff1a0de503172)), closes [#362](https://github.com/kazetsukaimiko/freedriver-web/issues/362)
* **mcp:** add the autonomy MCP server ([c2283aa](https://github.com/kazetsukaimiko/freedriver-web/commit/c2283aaef74b204ce37822a689d666c1926bd4a4))
* **mosquitto:** grant per-instance MQTT metrics ACL ([76517c8](https://github.com/kazetsukaimiko/freedriver-web/commit/76517c89e677983da083f72da85c72503a103517))
* **mosquitto:** grant per-instance MQTT metrics ACL ([68a385a](https://github.com/kazetsukaimiko/freedriver-web/commit/68a385ac67a44204fcf719f5b7009571b61f1bd1)), closes [#347](https://github.com/kazetsukaimiko/freedriver-web/issues/347)
* **mosquitto:** load OAuth plugin on 2.1.2-alpine ([0a72ae0](https://github.com/kazetsukaimiko/freedriver-web/commit/0a72ae0a67e2c08d3a582168dae1251f4077278a))
* **mosquitto:** load OAuth plugin on 2.1.2-alpine ([b7946d7](https://github.com/kazetsukaimiko/freedriver-web/commit/b7946d7ffbdf931391b530ed33ad5d376799c227)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mqtt:** Grafana MetricsEmitter and MQTT-to-Prometheus forward ([062e7aa](https://github.com/kazetsukaimiko/freedriver-web/commit/062e7aa4e1943bb4f196d811541263dd1cb056e6))
* **mqtt:** Grafana MetricsEmitter and MQTT-to-Prometheus forward ([41ce576](https://github.com/kazetsukaimiko/freedriver-web/commit/41ce57676122a1543eaa555fe06337910191f3c8)), closes [#345](https://github.com/kazetsukaimiko/freedriver-web/issues/345)
* notify OpenBot on failed CI/CD runs ([129c3a3](https://github.com/kazetsukaimiko/freedriver-web/commit/129c3a3ea277f596e04b8529dbca7430492bb17e))
* **observability:** CDI metrics on blocking IO ([c45bea7](https://github.com/kazetsukaimiko/freedriver-web/commit/c45bea7449003bde63304f362627688cc922ef09))
* **observability:** CDI metrics on blocking IO ([482a24d](https://github.com/kazetsukaimiko/freedriver-web/commit/482a24dddf4e7226e85ad02e6175fd128187fcc3)), closes [#346](https://github.com/kazetsukaimiko/freedriver-web/issues/346)
* **observability:** enable Grafana generic OAuth ([faae36c](https://github.com/kazetsukaimiko/freedriver-web/commit/faae36c65193fd461fc239fdc6b0548387702c16))
* **observability:** enable Grafana generic OAuth ([3888d40](https://github.com/kazetsukaimiko/freedriver-web/commit/3888d40a1848ad6acf27d97989d596bb85cbbf5d)), closes [#350](https://github.com/kazetsukaimiko/freedriver-web/issues/350)
* **observability:** provision basic metrics and logs dashboards ([3b5bd01](https://github.com/kazetsukaimiko/freedriver-web/commit/3b5bd0159f1404c70f0017c8694645bcbdb1f386)), closes [#344](https://github.com/kazetsukaimiko/freedriver-web/issues/344)
* **observability:** reverse_proxy grafana.freedriver.io to Grafana ([8144441](https://github.com/kazetsukaimiko/freedriver-web/commit/8144441b8cbbd3941afadac669f11c963b7f4855))
* **observability:** reverse_proxy grafana.freedriver.io to Grafana ([fa48a70](https://github.com/kazetsukaimiko/freedriver-web/commit/fa48a70c351052f5b0564fcef027711f7445bc84)), closes [#351](https://github.com/kazetsukaimiko/freedriver-web/issues/351)
* **sms:** log OTP send outcomes with a correlation id ([471bbe6](https://github.com/kazetsukaimiko/freedriver-web/commit/471bbe690e5912ec83a1d44f114ba411447482c4))
* **sms:** log OTP send outcomes with a correlation id ([cf0bda2](https://github.com/kazetsukaimiko/freedriver-web/commit/cf0bda2cbe65bd078564cacfec10656c156a7041)), closes [#360](https://github.com/kazetsukaimiko/freedriver-web/issues/360)
* **webui:** add the portal-admin Instances section ([788fc74](https://github.com/kazetsukaimiko/freedriver-web/commit/788fc749505c795d103d66a5d5cb83289b120157))
* **webui:** add the portal-admin Instances section ([e88a0fd](https://github.com/kazetsukaimiko/freedriver-web/commit/e88a0fd798e786a26d1a646fa1e215854b1f990d)), closes [#320](https://github.com/kazetsukaimiko/freedriver-web/issues/320)
* **webui:** flatten the left nav and list dispatcher jobs ([6ebcd34](https://github.com/kazetsukaimiko/freedriver-web/commit/6ebcd34374f7ac3c7e45d4c33e7096d4201c10b0))
* **webui:** flatten the left nav and list dispatcher jobs ([5630d7d](https://github.com/kazetsukaimiko/freedriver-web/commit/5630d7d901375c21ad2d28470c40ed268b4f72d1)), closes [#363](https://github.com/kazetsukaimiko/freedriver-web/issues/363)


### Bug Fixes

* **appliances:** ship live-commands on in prod ([0d0f347](https://github.com/kazetsukaimiko/freedriver-web/commit/0d0f34723c152190a194dd01b3c8047d1a9d4269))
* **auth:** keep MCP JAX-RS path on McpApi only ([7d22552](https://github.com/kazetsukaimiko/freedriver-web/commit/7d225522227f9200fb9c25ec7e074f53b3215126))
* **ci:** accept chore(main) Release pull request titles ([abb87db](https://github.com/kazetsukaimiko/freedriver-web/commit/abb87db61c608a4b197c7f2228bfb18705034abb)), closes [#151](https://github.com/kazetsukaimiko/freedriver-web/issues/151)
* **ci:** build dashboard image with --no-cache ([88d39ef](https://github.com/kazetsukaimiko/freedriver-web/commit/88d39efccac6e548a1a978f51126836f1c638a13))
* **ci:** post OpenBot only when the run failed ([d792d03](https://github.com/kazetsukaimiko/freedriver-web/commit/d792d03c5357e69698da13d2efd7bf11bbba257b)), closes [#338](https://github.com/kazetsukaimiko/freedriver-web/issues/338)
* **ci:** rebuild dashboard image after truncated layer cache ([4d980b7](https://github.com/kazetsukaimiko/freedriver-web/commit/4d980b7f1e01517ffa5112a960dc624c610908b4))
* **ci:** title Release pull requests chore(release) ([54dde30](https://github.com/kazetsukaimiko/freedriver-web/commit/54dde309d6b06972ddd4baf52e429921b26715c1))
* **ci:** title Release pull requests chore(release) ([fa89aa3](https://github.com/kazetsukaimiko/freedriver-web/commit/fa89aa3b847388da1543a85c63865c1b9c81a701)), closes [#151](https://github.com/kazetsukaimiko/freedriver-web/issues/151)
* **ci:** use markPullRequestReadyForReview ([131d624](https://github.com/kazetsukaimiko/freedriver-web/commit/131d624a53b038cafc7b697c8612e676c39547de))
* **ci:** use markPullRequestReadyForReview ([961b2b8](https://github.com/kazetsukaimiko/freedriver-web/commit/961b2b89f8254299812c95d1ea564872fb7122e1)), closes [#339](https://github.com/kazetsukaimiko/freedriver-web/issues/339)
* **dashboard:** boot prod when host ACL is absent ([76ce744](https://github.com/kazetsukaimiko/freedriver-web/commit/76ce7441a3ed9fd42f602127d9301108dac293ab)), closes [#291](https://github.com/kazetsukaimiko/freedriver-web/issues/291)
* **dashboard:** return PasswordActionView from the account password API ([78ba0c6](https://github.com/kazetsukaimiko/freedriver-web/commit/78ba0c6328c5dfc874ee3c36e0398f7a7a29632d)), closes [#379](https://github.com/kazetsukaimiko/freedriver-web/issues/379)
* **dashboard:** ship live-commands on in prod ([49ee431](https://github.com/kazetsukaimiko/freedriver-web/commit/49ee431bd86b8a1d9db01d365a67bb0d9aa5bd51))
* **deploy:** persist dashboard live-commands env ([5fb534f](https://github.com/kazetsukaimiko/freedriver-web/commit/5fb534f0c8090aa6dea9846487ca244f7bc7e95f))
* **deploy:** persist dashboard live-commands env ([e749be3](https://github.com/kazetsukaimiko/freedriver-web/commit/e749be3c012f93f80237e67f8b0b5781bcee70f7)), closes [#291](https://github.com/kazetsukaimiko/freedriver-web/issues/291)
* **deploy:** stamp Release PRs as YEAR-MONTH_rN ([68181e3](https://github.com/kazetsukaimiko/freedriver-web/commit/68181e3629206d578ca18f718631a9fde7d9557c))
* **deploy:** stamp Release PRs as YEAR-MONTH_rN ([f1d5338](https://github.com/kazetsukaimiko/freedriver-web/commit/f1d53388bb0f2c019e98ab25827dbe94411f3683)), closes [#312](https://github.com/kazetsukaimiko/freedriver-web/issues/312)
* **deploy:** stamp YEAR-MONTH_rN from git tags ([#377](https://github.com/kazetsukaimiko/freedriver-web/issues/377)) ([5b3ded2](https://github.com/kazetsukaimiko/freedriver-web/commit/5b3ded258dfa163674fe79c2cca4ed73719ecf4e))
* **dispatcher:** give the MCP conflict test its own server ([d462c2e](https://github.com/kazetsukaimiko/freedriver-web/commit/d462c2e72745836095a1e926f301e40633d695b7)), closes [#397](https://github.com/kazetsukaimiko/freedriver-web/issues/397)
* **dispatcher:** list dispatch tools without a session id ([53468de](https://github.com/kazetsukaimiko/freedriver-web/commit/53468defe0020a3bbaa8d6d8f6f1e02fbf169ad3))
* **dispatcher:** list dispatch tools without a session id ([48c67ee](https://github.com/kazetsukaimiko/freedriver-web/commit/48c67ee866b2f69be130b26d40759abc14e288e9))
* **keycloak:** bump Keycloak to 26.7.5 for CVE-2026-18963 ([3b71acb](https://github.com/kazetsukaimiko/freedriver-web/commit/3b71acbd5c5464963dd5588052dfc88badd23e9a))
* **keycloak:** bump Keycloak to 26.7.5 for CVE-2026-18963 ([8abf3f3](https://github.com/kazetsukaimiko/freedriver-web/commit/8abf3f3f2c3b260881bc6a88cc95fc8c47c14e21)), closes [#139](https://github.com/kazetsukaimiko/freedriver-web/issues/139)
* **keycloak:** create mqtt-acl scope from a JSON body ([273bdd8](https://github.com/kazetsukaimiko/freedriver-web/commit/273bdd819b80bf5afb521f6e0dab732e5c39d1b3)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **keycloak:** give the portal MQTT user a realm password ([d4b9cb1](https://github.com/kazetsukaimiko/freedriver-web/commit/d4b9cb115c17e4e143c6ac168362dad68e6e277e)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **keycloak:** keep dispatcher role on grok.com tokens ([90e5db2](https://github.com/kazetsukaimiko/freedriver-web/commit/90e5db2c476b273a1c53c59030e3161ebe3570b1)), closes [#205](https://github.com/kazetsukaimiko/freedriver-web/issues/205)
* **keycloak:** pin dispatcher client session to realm SSO ([1cba956](https://github.com/kazetsukaimiko/freedriver-web/commit/1cba956a2acb97b6cd03498a2aff1e1b71c5fb43)), closes [#384](https://github.com/kazetsukaimiko/freedriver-web/issues/384)
* **keycloak:** pin SPI jackson-annotations via property ([84d77e6](https://github.com/kazetsukaimiko/freedriver-web/commit/84d77e6b640dfc4f59390b09895fa36284a865de)), closes [#384](https://github.com/kazetsukaimiko/freedriver-web/issues/384)
* **keycloak:** pin the freedriver-dispatcher redirect to the grok.com callback ([e4e46b7](https://github.com/kazetsukaimiko/freedriver-web/commit/e4e46b76d3250e47e002b1026fb916423d0d760b))
* **keycloak:** return the created house from the interface ([6572032](https://github.com/kazetsukaimiko/freedriver-web/commit/657203238576811c5e2d1276da143e3b2d1bd8e7)), closes [#319](https://github.com/kazetsukaimiko/freedriver-web/issues/319)
* **keycloak:** state when the password fallback appears ([71dc10c](https://github.com/kazetsukaimiko/freedriver-web/commit/71dc10cdf0187e6aff44dbe4d4c9c18d18113cd2)), closes [#381](https://github.com/kazetsukaimiko/freedriver-web/issues/381)
* **keycloak:** stop passing a bootstrap admin username without a password ([441603a](https://github.com/kazetsukaimiko/freedriver-web/commit/441603a09f74cb368d01d5cde85434643b531332))
* **keycloak:** stop passing a bootstrap admin username without a password ([99f09b0](https://github.com/kazetsukaimiko/freedriver-web/commit/99f09b022c6f4d7900b16f0a9ffdeffe6dd12c61)), closes [#140](https://github.com/kazetsukaimiko/freedriver-web/issues/140)
* **keycloak:** write grafana secret into throwaway invite test ([638576d](https://github.com/kazetsukaimiko/freedriver-web/commit/638576d4a8ff594f91c82791f615c335e5ab6df0)), closes [#349](https://github.com/kazetsukaimiko/freedriver-web/issues/349)
* **keycloak:** write mqtt env into the throwaway secrets dir ([af8f33a](https://github.com/kazetsukaimiko/freedriver-web/commit/af8f33a9c2f83a49a5ddf73c6a2bbb44b3902f3c)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** chmod 600 the runtime conf after plugin options ([d861bcd](https://github.com/kazetsukaimiko/freedriver-web/commit/d861bcdf6e7216542e34dff3c975968aec305800)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** copy OAuth plugin options into the runtime conf ([f89d452](https://github.com/kazetsukaimiko/freedriver-web/commit/f89d452825e40fc5fa4826a1340d6ea10bb68810))
* **mosquitto:** copy OAuth plugin options into the runtime conf ([4a0eb9f](https://github.com/kazetsukaimiko/freedriver-web/commit/4a0eb9f8369cdc6a77f7eb00506c21e78e23f860)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** extract the OAuth plugin tarball ([552a01a](https://github.com/kazetsukaimiko/freedriver-web/commit/552a01a0c2b727940d31c4c57f97e8aea0fd692c)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** include mosquitto.h for mosquitto_malloc ([4e4666f](https://github.com/kazetsukaimiko/freedriver-web/commit/4e4666f122c1d41fb57e48614a37ed4ebd9ca8d0)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** install cjson-dev for Mosquitto 2.1 headers ([09fd8a7](https://github.com/kazetsukaimiko/freedriver-web/commit/09fd8a7be8f74469187ab4e18a13e52e2620c199)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** retry tarball fetches and root-delete handshake workdir ([ca45cad](https://github.com/kazetsukaimiko/freedriver-web/commit/ca45cadcb197cca6918d20fef1bb6633485755c3)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mqtt:** send plugin ROPC as form-encoded client_secret_post ([a48a592](https://github.com/kazetsukaimiko/freedriver-web/commit/a48a592a888372f67b78b249b0c4b3c813f3fe81)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **observability:** keep file-provisioned Grafana dashboards from UI delete ([441d73d](https://github.com/kazetsukaimiko/freedriver-web/commit/441d73d4ffdf9034632022aa56c2c8ec1cb46200)), closes [#344](https://github.com/kazetsukaimiko/freedriver-web/issues/344)
* **observability:** parse JSON logs and drop MongoDB healthcheck noise ([021e25b](https://github.com/kazetsukaimiko/freedriver-web/commit/021e25bd11645a98a5187c252f142c81fd2b1cac)), closes [#344](https://github.com/kazetsukaimiko/freedriver-web/issues/344)
* **webui:** bump vite, vitest, happy-dom, and source-map-js ([7cfc121](https://github.com/kazetsukaimiko/freedriver-web/commit/7cfc121c8156f00b37242ea64ca6ba3ff035910b))
* **webui:** bump vite, vitest, happy-dom, and source-map-js ([523d0db](https://github.com/kazetsukaimiko/freedriver-web/commit/523d0dbe9a6ad36060c7960f3aeaf4ad0abc6577)), closes [#139](https://github.com/kazetsukaimiko/freedriver-web/issues/139)

## 2026-11_r5 (2026-11-10)


### Features

* also notify OpenBot on CI success ([e75102e](https://github.com/kazetsukaimiko/freedriver-web/commit/e75102e2251934aa4099b99efdd292935dd7b2ab))
* **auth:** accept Keycloak bearer tokens on the MCP path ([529a5f3](https://github.com/kazetsukaimiko/freedriver-web/commit/529a5f3a0cf2dc4b9a73a8405efcc531348701ae))
* **auth:** accept Keycloak bearer tokens on the MCP path ([83c3bac](https://github.com/kazetsukaimiko/freedriver-web/commit/83c3baca40b1ae35bac079bb32ed96c13532570d)), closes [#199](https://github.com/kazetsukaimiko/freedriver-web/issues/199)
* **ci:** mark draft PRs ready when checks pass ([f27c6db](https://github.com/kazetsukaimiko/freedriver-web/commit/f27c6db0a5254ab457bbc6700a5f14b4845c7eca))
* **ci:** mark draft PRs ready when checks pass ([dbc49ad](https://github.com/kazetsukaimiko/freedriver-web/commit/dbc49add73bd2716cfc8bb2deef49e1562215ed3)), closes [#374](https://github.com/kazetsukaimiko/freedriver-web/issues/374)
* **ci:** notify OpenBot on failed CI/CD runs ([9068205](https://github.com/kazetsukaimiko/freedriver-web/commit/90682057ec0970c3a4af6ced13befb7304381bd5))
* **ci:** notify OpenBot on PR review and close ([a86be98](https://github.com/kazetsukaimiko/freedriver-web/commit/a86be9850796792fcbc085727a4996da0d1a9249))
* **dashboard:** add the autonomy MCP server ([2a03679](https://github.com/kazetsukaimiko/freedriver-web/commit/2a036790658414077089c4319aba2ebc2f26013c))
* **dashboard:** set and change password from the signed-in dashboard ([80e886a](https://github.com/kazetsukaimiko/freedriver-web/commit/80e886a0cd3c795bfc46beca332b498a9dd094da))
* **dashboard:** set and change password from the signed-in dashboard ([590921c](https://github.com/kazetsukaimiko/freedriver-web/commit/590921c341769da65ea444e1eba6d16331947c35)), closes [#379](https://github.com/kazetsukaimiko/freedriver-web/issues/379)
* **dashboard:** start Keycloak passkey registration from Account ([a6aafa9](https://github.com/kazetsukaimiko/freedriver-web/commit/a6aafa94b0f7d9eb55a06185783c116212852267))
* **dashboard:** start Keycloak passkey registration from Account ([77ab4cb](https://github.com/kazetsukaimiko/freedriver-web/commit/77ab4cba00a26b04e45144d4390b4783e75b2ffc)), closes [#380](https://github.com/kazetsukaimiko/freedriver-web/issues/380)
* **dispatcher:** claim dispatcher jobs as an OpenBot worker ([e51a58d](https://github.com/kazetsukaimiko/freedriver-web/commit/e51a58df09fa2662ac122b8e91ed4b4221e2ce0a))
* **dispatcher:** claim dispatcher jobs as an OpenBot worker ([6e39680](https://github.com/kazetsukaimiko/freedriver-web/commit/6e396802889d7b6dd4563ef34a6aea8439d7fb4e)), closes [#362](https://github.com/kazetsukaimiko/freedriver-web/issues/362)
* **dispatcher:** enable prod-only OIDC with issuer and azp locks ([3a96036](https://github.com/kazetsukaimiko/freedriver-web/commit/3a960362f01127b1bb45dd328944998fd1272893)), closes [#211](https://github.com/kazetsukaimiko/freedriver-web/issues/211)
* **dispatcher:** let the host poll MCP and drop the device HTTP API ([07723c7](https://github.com/kazetsukaimiko/freedriver-web/commit/07723c788c457c5128bd037dda7dc3c77bbc8bc7))
* **dispatcher:** let the host poll MCP and drop the device HTTP API ([df065ac](https://github.com/kazetsukaimiko/freedriver-web/commit/df065ac76f6f1ad58ace1ecdf32340738f3950eb))
* **dispatcher:** list agents for Grok ([7cb6622](https://github.com/kazetsukaimiko/freedriver-web/commit/7cb6622f712297c182ef181d1a17de3461f546a5))
* **dispatcher:** list agents for Grok ([e8ee8ad](https://github.com/kazetsukaimiko/freedriver-web/commit/e8ee8ad5884e88f9380189902d12f92ecf096e74)), closes [#397](https://github.com/kazetsukaimiko/freedriver-web/issues/397)
* **dispatcher:** list agents for Grok ([#403](https://github.com/kazetsukaimiko/freedriver-web/issues/403)) ([7cb6622](https://github.com/kazetsukaimiko/freedriver-web/commit/7cb6622f712297c182ef181d1a17de3461f546a5))
* **keycloak:** add 1-year grok.com client for appliances MCP ([76bee1f](https://github.com/kazetsukaimiko/freedriver-web/commit/76bee1fd35b598a50ccff7204660bd81dff57669))
* **keycloak:** add 1-year grok.com client for appliances MCP ([c242406](https://github.com/kazetsukaimiko/freedriver-web/commit/c24240624d7406fe1b58503fcae0c22dfbe1523f)), closes [#112](https://github.com/kazetsukaimiko/freedriver-web/issues/112)
* **keycloak:** add freedriver-grafana client and roles ([3ad3761](https://github.com/kazetsukaimiko/freedriver-web/commit/3ad3761f2cfca2c83d186ab9f056e9cc8527e50a))
* **keycloak:** add freedriver-grafana client and roles ([a78d52c](https://github.com/kazetsukaimiko/freedriver-web/commit/a78d52cf0cc5d61bf5e13496e93d1bd4838c11b9)), closes [#349](https://github.com/kazetsukaimiko/freedriver-web/issues/349)
* **keycloak:** add WebAuthn passwordless to browser-freedriver ([ef5daa6](https://github.com/kazetsukaimiko/freedriver-web/commit/ef5daa621cb3ab76de49a47d3478480324c48346))
* **keycloak:** add WebAuthn passwordless to browser-freedriver ([1d89840](https://github.com/kazetsukaimiko/freedriver-web/commit/1d898408fda3db1873a3f39d996773f1bddffe2f)), closes [#354](https://github.com/kazetsukaimiko/freedriver-web/issues/354)
* **keycloak:** disable grok-mcp client and 404 /autonomy/mcp ([c707fb1](https://github.com/kazetsukaimiko/freedriver-web/commit/c707fb128bb8f393e9825f4823dd2532c997095a))
* **keycloak:** disable grok-mcp client and 404 /autonomy/mcp ([0649c13](https://github.com/kazetsukaimiko/freedriver-web/commit/0649c13d0292736c681d7f440c10b06c50fe54e3)), closes [#112](https://github.com/kazetsukaimiko/freedriver-web/issues/112)
* **keycloak:** enable freedriver-grok-mcp with grok.com callback ([c2458c6](https://github.com/kazetsukaimiko/freedriver-web/commit/c2458c6eb1a5e9ed951bc8bd4dbc56bdd5629791))
* **keycloak:** enable freedriver-grok-mcp with grok.com callback ([94a7f20](https://github.com/kazetsukaimiko/freedriver-web/commit/94a7f20dbc52e476b41938874aab2ab85a461c21)), closes [#333](https://github.com/kazetsukaimiko/freedriver-web/issues/333)
* **keycloak:** lengthen realm session timeouts ([a03e7be](https://github.com/kazetsukaimiko/freedriver-web/commit/a03e7be7e13d5deb7a9e4da85b49eaca46fcaf9f))
* **keycloak:** lengthen realm session timeouts ([aefa0e2](https://github.com/kazetsukaimiko/freedriver-web/commit/aefa0e2aeb1b3cf3600b80a610b6800fd8d6e6aa)), closes [#353](https://github.com/kazetsukaimiko/freedriver-web/issues/353)
* **keycloak:** offer password only after OTP send fail or timeout ([86acd7c](https://github.com/kazetsukaimiko/freedriver-web/commit/86acd7c24e322b6c31e69ff1d4b1ddf6ec53cbbd))
* **keycloak:** offer password only after OTP send fail or timeout ([fb36867](https://github.com/kazetsukaimiko/freedriver-web/commit/fb36867d9a20ae5905bba43c57dcd15be7415126)), closes [#381](https://github.com/kazetsukaimiko/freedriver-web/issues/381)
* **keycloak:** persist OpenBot MCP client freedriver-openbot ([46ee751](https://github.com/kazetsukaimiko/freedriver-web/commit/46ee751b486a0a6cd6ce2415b36980f8b99bf3e6))
* **keycloak:** persist OpenBot MCP client freedriver-openbot ([2171908](https://github.com/kazetsukaimiko/freedriver-web/commit/2171908b46c97548f4626b1d38656245e73ddac3)), closes [#399](https://github.com/kazetsukaimiko/freedriver-web/issues/399)
* **keycloak:** provision one house as a Keycloak user ([4b7e57f](https://github.com/kazetsukaimiko/freedriver-web/commit/4b7e57f1fcaacb584cbf57a774417c764199af8f))
* **keycloak:** provision one house as a Keycloak user ([586f6d6](https://github.com/kazetsukaimiko/freedriver-web/commit/586f6d6d891a1c9e55b18e5bb313a9a6841caf69)), closes [#319](https://github.com/kazetsukaimiko/freedriver-web/issues/319)
* **keycloak:** source device client ids from the secrets env file ([231c001](https://github.com/kazetsukaimiko/freedriver-web/commit/231c0019349c9f21792db5365915698695585829))
* **keycloak:** source device client ids from the secrets env file ([f8fbab4](https://github.com/kazetsukaimiko/freedriver-web/commit/f8fbab49de08643ec842b582020ff1a0de503172)), closes [#362](https://github.com/kazetsukaimiko/freedriver-web/issues/362)
* **mcp:** add the autonomy MCP server ([c2283aa](https://github.com/kazetsukaimiko/freedriver-web/commit/c2283aaef74b204ce37822a689d666c1926bd4a4))
* **mosquitto:** grant per-instance MQTT metrics ACL ([76517c8](https://github.com/kazetsukaimiko/freedriver-web/commit/76517c89e677983da083f72da85c72503a103517))
* **mosquitto:** grant per-instance MQTT metrics ACL ([68a385a](https://github.com/kazetsukaimiko/freedriver-web/commit/68a385ac67a44204fcf719f5b7009571b61f1bd1)), closes [#347](https://github.com/kazetsukaimiko/freedriver-web/issues/347)
* **mosquitto:** load OAuth plugin on 2.1.2-alpine ([0a72ae0](https://github.com/kazetsukaimiko/freedriver-web/commit/0a72ae0a67e2c08d3a582168dae1251f4077278a))
* **mosquitto:** load OAuth plugin on 2.1.2-alpine ([b7946d7](https://github.com/kazetsukaimiko/freedriver-web/commit/b7946d7ffbdf931391b530ed33ad5d376799c227)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mqtt:** Grafana MetricsEmitter and MQTT-to-Prometheus forward ([062e7aa](https://github.com/kazetsukaimiko/freedriver-web/commit/062e7aa4e1943bb4f196d811541263dd1cb056e6))
* **mqtt:** Grafana MetricsEmitter and MQTT-to-Prometheus forward ([41ce576](https://github.com/kazetsukaimiko/freedriver-web/commit/41ce57676122a1543eaa555fe06337910191f3c8)), closes [#345](https://github.com/kazetsukaimiko/freedriver-web/issues/345)
* notify OpenBot on failed CI/CD runs ([129c3a3](https://github.com/kazetsukaimiko/freedriver-web/commit/129c3a3ea277f596e04b8529dbca7430492bb17e))
* **observability:** CDI metrics on blocking IO ([c45bea7](https://github.com/kazetsukaimiko/freedriver-web/commit/c45bea7449003bde63304f362627688cc922ef09))
* **observability:** CDI metrics on blocking IO ([482a24d](https://github.com/kazetsukaimiko/freedriver-web/commit/482a24dddf4e7226e85ad02e6175fd128187fcc3)), closes [#346](https://github.com/kazetsukaimiko/freedriver-web/issues/346)
* **observability:** enable Grafana generic OAuth ([faae36c](https://github.com/kazetsukaimiko/freedriver-web/commit/faae36c65193fd461fc239fdc6b0548387702c16))
* **observability:** enable Grafana generic OAuth ([3888d40](https://github.com/kazetsukaimiko/freedriver-web/commit/3888d40a1848ad6acf27d97989d596bb85cbbf5d)), closes [#350](https://github.com/kazetsukaimiko/freedriver-web/issues/350)
* **observability:** provision basic metrics and logs dashboards ([3b5bd01](https://github.com/kazetsukaimiko/freedriver-web/commit/3b5bd0159f1404c70f0017c8694645bcbdb1f386)), closes [#344](https://github.com/kazetsukaimiko/freedriver-web/issues/344)
* **observability:** reverse_proxy grafana.freedriver.io to Grafana ([8144441](https://github.com/kazetsukaimiko/freedriver-web/commit/8144441b8cbbd3941afadac669f11c963b7f4855))
* **observability:** reverse_proxy grafana.freedriver.io to Grafana ([fa48a70](https://github.com/kazetsukaimiko/freedriver-web/commit/fa48a70c351052f5b0564fcef027711f7445bc84)), closes [#351](https://github.com/kazetsukaimiko/freedriver-web/issues/351)
* **sms:** log OTP send outcomes with a correlation id ([471bbe6](https://github.com/kazetsukaimiko/freedriver-web/commit/471bbe690e5912ec83a1d44f114ba411447482c4))
* **sms:** log OTP send outcomes with a correlation id ([cf0bda2](https://github.com/kazetsukaimiko/freedriver-web/commit/cf0bda2cbe65bd078564cacfec10656c156a7041)), closes [#360](https://github.com/kazetsukaimiko/freedriver-web/issues/360)
* **webui:** add the portal-admin Instances section ([788fc74](https://github.com/kazetsukaimiko/freedriver-web/commit/788fc749505c795d103d66a5d5cb83289b120157))
* **webui:** add the portal-admin Instances section ([e88a0fd](https://github.com/kazetsukaimiko/freedriver-web/commit/e88a0fd798e786a26d1a646fa1e215854b1f990d)), closes [#320](https://github.com/kazetsukaimiko/freedriver-web/issues/320)
* **webui:** flatten the left nav and list dispatcher jobs ([6ebcd34](https://github.com/kazetsukaimiko/freedriver-web/commit/6ebcd34374f7ac3c7e45d4c33e7096d4201c10b0))
* **webui:** flatten the left nav and list dispatcher jobs ([5630d7d](https://github.com/kazetsukaimiko/freedriver-web/commit/5630d7d901375c21ad2d28470c40ed268b4f72d1)), closes [#363](https://github.com/kazetsukaimiko/freedriver-web/issues/363)


### Bug Fixes

* **appliances:** ship live-commands on in prod ([0d0f347](https://github.com/kazetsukaimiko/freedriver-web/commit/0d0f34723c152190a194dd01b3c8047d1a9d4269))
* **auth:** keep MCP JAX-RS path on McpApi only ([7d22552](https://github.com/kazetsukaimiko/freedriver-web/commit/7d225522227f9200fb9c25ec7e074f53b3215126))
* **ci:** accept chore(main) Release pull request titles ([abb87db](https://github.com/kazetsukaimiko/freedriver-web/commit/abb87db61c608a4b197c7f2228bfb18705034abb)), closes [#151](https://github.com/kazetsukaimiko/freedriver-web/issues/151)
* **ci:** build dashboard image with --no-cache ([88d39ef](https://github.com/kazetsukaimiko/freedriver-web/commit/88d39efccac6e548a1a978f51126836f1c638a13))
* **ci:** post OpenBot only when the run failed ([d792d03](https://github.com/kazetsukaimiko/freedriver-web/commit/d792d03c5357e69698da13d2efd7bf11bbba257b)), closes [#338](https://github.com/kazetsukaimiko/freedriver-web/issues/338)
* **ci:** rebuild dashboard image after truncated layer cache ([4d980b7](https://github.com/kazetsukaimiko/freedriver-web/commit/4d980b7f1e01517ffa5112a960dc624c610908b4))
* **ci:** title Release pull requests chore(release) ([54dde30](https://github.com/kazetsukaimiko/freedriver-web/commit/54dde309d6b06972ddd4baf52e429921b26715c1))
* **ci:** title Release pull requests chore(release) ([fa89aa3](https://github.com/kazetsukaimiko/freedriver-web/commit/fa89aa3b847388da1543a85c63865c1b9c81a701)), closes [#151](https://github.com/kazetsukaimiko/freedriver-web/issues/151)
* **ci:** use markPullRequestReadyForReview ([131d624](https://github.com/kazetsukaimiko/freedriver-web/commit/131d624a53b038cafc7b697c8612e676c39547de))
* **ci:** use markPullRequestReadyForReview ([961b2b8](https://github.com/kazetsukaimiko/freedriver-web/commit/961b2b89f8254299812c95d1ea564872fb7122e1)), closes [#339](https://github.com/kazetsukaimiko/freedriver-web/issues/339)
* **dashboard:** boot prod when host ACL is absent ([76ce744](https://github.com/kazetsukaimiko/freedriver-web/commit/76ce7441a3ed9fd42f602127d9301108dac293ab)), closes [#291](https://github.com/kazetsukaimiko/freedriver-web/issues/291)
* **dashboard:** return PasswordActionView from the account password API ([78ba0c6](https://github.com/kazetsukaimiko/freedriver-web/commit/78ba0c6328c5dfc874ee3c36e0398f7a7a29632d)), closes [#379](https://github.com/kazetsukaimiko/freedriver-web/issues/379)
* **dashboard:** ship live-commands on in prod ([49ee431](https://github.com/kazetsukaimiko/freedriver-web/commit/49ee431bd86b8a1d9db01d365a67bb0d9aa5bd51))
* **deploy:** persist dashboard live-commands env ([5fb534f](https://github.com/kazetsukaimiko/freedriver-web/commit/5fb534f0c8090aa6dea9846487ca244f7bc7e95f))
* **deploy:** persist dashboard live-commands env ([e749be3](https://github.com/kazetsukaimiko/freedriver-web/commit/e749be3c012f93f80237e67f8b0b5781bcee70f7)), closes [#291](https://github.com/kazetsukaimiko/freedriver-web/issues/291)
* **deploy:** stamp Release PRs as YEAR-MONTH_rN ([68181e3](https://github.com/kazetsukaimiko/freedriver-web/commit/68181e3629206d578ca18f718631a9fde7d9557c))
* **deploy:** stamp Release PRs as YEAR-MONTH_rN ([f1d5338](https://github.com/kazetsukaimiko/freedriver-web/commit/f1d53388bb0f2c019e98ab25827dbe94411f3683)), closes [#312](https://github.com/kazetsukaimiko/freedriver-web/issues/312)
* **deploy:** stamp YEAR-MONTH_rN from git tags ([#377](https://github.com/kazetsukaimiko/freedriver-web/issues/377)) ([5b3ded2](https://github.com/kazetsukaimiko/freedriver-web/commit/5b3ded258dfa163674fe79c2cca4ed73719ecf4e))
* **dispatcher:** give the MCP conflict test its own server ([d462c2e](https://github.com/kazetsukaimiko/freedriver-web/commit/d462c2e72745836095a1e926f301e40633d695b7)), closes [#397](https://github.com/kazetsukaimiko/freedriver-web/issues/397)
* **dispatcher:** list dispatch tools without a session id ([53468de](https://github.com/kazetsukaimiko/freedriver-web/commit/53468defe0020a3bbaa8d6d8f6f1e02fbf169ad3))
* **dispatcher:** list dispatch tools without a session id ([48c67ee](https://github.com/kazetsukaimiko/freedriver-web/commit/48c67ee866b2f69be130b26d40759abc14e288e9))
* **keycloak:** bump Keycloak to 26.7.5 for CVE-2026-18963 ([3b71acb](https://github.com/kazetsukaimiko/freedriver-web/commit/3b71acbd5c5464963dd5588052dfc88badd23e9a))
* **keycloak:** bump Keycloak to 26.7.5 for CVE-2026-18963 ([8abf3f3](https://github.com/kazetsukaimiko/freedriver-web/commit/8abf3f3f2c3b260881bc6a88cc95fc8c47c14e21)), closes [#139](https://github.com/kazetsukaimiko/freedriver-web/issues/139)
* **keycloak:** create mqtt-acl scope from a JSON body ([273bdd8](https://github.com/kazetsukaimiko/freedriver-web/commit/273bdd819b80bf5afb521f6e0dab732e5c39d1b3)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **keycloak:** give the portal MQTT user a realm password ([d4b9cb1](https://github.com/kazetsukaimiko/freedriver-web/commit/d4b9cb115c17e4e143c6ac168362dad68e6e277e)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **keycloak:** keep dispatcher role on grok.com tokens ([90e5db2](https://github.com/kazetsukaimiko/freedriver-web/commit/90e5db2c476b273a1c53c59030e3161ebe3570b1)), closes [#205](https://github.com/kazetsukaimiko/freedriver-web/issues/205)
* **keycloak:** pin dispatcher client session to realm SSO ([1cba956](https://github.com/kazetsukaimiko/freedriver-web/commit/1cba956a2acb97b6cd03498a2aff1e1b71c5fb43)), closes [#384](https://github.com/kazetsukaimiko/freedriver-web/issues/384)
* **keycloak:** pin SPI jackson-annotations via property ([84d77e6](https://github.com/kazetsukaimiko/freedriver-web/commit/84d77e6b640dfc4f59390b09895fa36284a865de)), closes [#384](https://github.com/kazetsukaimiko/freedriver-web/issues/384)
* **keycloak:** pin the freedriver-dispatcher redirect to the grok.com callback ([e4e46b7](https://github.com/kazetsukaimiko/freedriver-web/commit/e4e46b76d3250e47e002b1026fb916423d0d760b))
* **keycloak:** return the created house from the interface ([6572032](https://github.com/kazetsukaimiko/freedriver-web/commit/657203238576811c5e2d1276da143e3b2d1bd8e7)), closes [#319](https://github.com/kazetsukaimiko/freedriver-web/issues/319)
* **keycloak:** state when the password fallback appears ([71dc10c](https://github.com/kazetsukaimiko/freedriver-web/commit/71dc10cdf0187e6aff44dbe4d4c9c18d18113cd2)), closes [#381](https://github.com/kazetsukaimiko/freedriver-web/issues/381)
* **keycloak:** stop passing a bootstrap admin username without a password ([441603a](https://github.com/kazetsukaimiko/freedriver-web/commit/441603a09f74cb368d01d5cde85434643b531332))
* **keycloak:** stop passing a bootstrap admin username without a password ([99f09b0](https://github.com/kazetsukaimiko/freedriver-web/commit/99f09b022c6f4d7900b16f0a9ffdeffe6dd12c61)), closes [#140](https://github.com/kazetsukaimiko/freedriver-web/issues/140)
* **keycloak:** write grafana secret into throwaway invite test ([638576d](https://github.com/kazetsukaimiko/freedriver-web/commit/638576d4a8ff594f91c82791f615c335e5ab6df0)), closes [#349](https://github.com/kazetsukaimiko/freedriver-web/issues/349)
* **keycloak:** write mqtt env into the throwaway secrets dir ([af8f33a](https://github.com/kazetsukaimiko/freedriver-web/commit/af8f33a9c2f83a49a5ddf73c6a2bbb44b3902f3c)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** chmod 600 the runtime conf after plugin options ([d861bcd](https://github.com/kazetsukaimiko/freedriver-web/commit/d861bcdf6e7216542e34dff3c975968aec305800)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** copy OAuth plugin options into the runtime conf ([f89d452](https://github.com/kazetsukaimiko/freedriver-web/commit/f89d452825e40fc5fa4826a1340d6ea10bb68810))
* **mosquitto:** copy OAuth plugin options into the runtime conf ([4a0eb9f](https://github.com/kazetsukaimiko/freedriver-web/commit/4a0eb9f8369cdc6a77f7eb00506c21e78e23f860)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** extract the OAuth plugin tarball ([552a01a](https://github.com/kazetsukaimiko/freedriver-web/commit/552a01a0c2b727940d31c4c57f97e8aea0fd692c)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** include mosquitto.h for mosquitto_malloc ([4e4666f](https://github.com/kazetsukaimiko/freedriver-web/commit/4e4666f122c1d41fb57e48614a37ed4ebd9ca8d0)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** install cjson-dev for Mosquitto 2.1 headers ([09fd8a7](https://github.com/kazetsukaimiko/freedriver-web/commit/09fd8a7be8f74469187ab4e18a13e52e2620c199)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mosquitto:** retry tarball fetches and root-delete handshake workdir ([ca45cad](https://github.com/kazetsukaimiko/freedriver-web/commit/ca45cadcb197cca6918d20fef1bb6633485755c3)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **mqtt:** send plugin ROPC as form-encoded client_secret_post ([a48a592](https://github.com/kazetsukaimiko/freedriver-web/commit/a48a592a888372f67b78b249b0c4b3c813f3fe81)), closes [#317](https://github.com/kazetsukaimiko/freedriver-web/issues/317)
* **observability:** keep file-provisioned Grafana dashboards from UI delete ([441d73d](https://github.com/kazetsukaimiko/freedriver-web/commit/441d73d4ffdf9034632022aa56c2c8ec1cb46200)), closes [#344](https://github.com/kazetsukaimiko/freedriver-web/issues/344)
* **observability:** parse JSON logs and drop MongoDB healthcheck noise ([021e25b](https://github.com/kazetsukaimiko/freedriver-web/commit/021e25bd11645a98a5187c252f142c81fd2b1cac)), closes [#344](https://github.com/kazetsukaimiko/freedriver-web/issues/344)
* **webui:** bump vite, vitest, happy-dom, and source-map-js ([7cfc121](https://github.com/kazetsukaimiko/freedriver-web/commit/7cfc121c8156f00b37242ea64ca6ba3ff035910b))
* **webui:** bump vite, vitest, happy-dom, and source-map-js ([523d0db](https://github.com/kazetsukaimiko/freedriver-web/commit/523d0dbe9a6ad36060c7960f3aeaf4ad0abc6577)), closes [#139](https://github.com/kazetsukaimiko/freedriver-web/issues/139)

## 2026-10_r141 (2026-10-29)


### Features

* also notify OpenBot on CI success ([e75102e](https://github.com/kazetsukaimiko/freedriver-web/commit/e75102e2251934aa4099b99efdd292935dd7b2ab))
* **ci:** notify OpenBot on failed CI/CD runs ([9068205](https://github.com/kazetsukaimiko/freedriver-web/commit/90682057ec0970c3a4af6ced13befb7304381bd5))
* **ci:** notify OpenBot on PR review and close ([a86be98](https://github.com/kazetsukaimiko/freedriver-web/commit/a86be9850796792fcbc085727a4996da0d1a9249))
* **dispatcher:** enable prod-only OIDC with issuer and azp locks ([3a96036](https://github.com/kazetsukaimiko/freedriver-web/commit/3a960362f01127b1bb45dd328944998fd1272893)), closes [#211](https://github.com/kazetsukaimiko/freedriver-web/issues/211)
* **keycloak:** provision one house as a Keycloak user ([4b7e57f](https://github.com/kazetsukaimiko/freedriver-web/commit/4b7e57f1fcaacb584cbf57a774417c764199af8f))
* **keycloak:** provision one house as a Keycloak user ([586f6d6](https://github.com/kazetsukaimiko/freedriver-web/commit/586f6d6d891a1c9e55b18e5bb313a9a6841caf69)), closes [#319](https://github.com/kazetsukaimiko/freedriver-web/issues/319)
* notify OpenBot on failed CI/CD runs ([129c3a3](https://github.com/kazetsukaimiko/freedriver-web/commit/129c3a3ea277f596e04b8529dbca7430492bb17e))


### Bug Fixes

* **ci:** post OpenBot only when the run failed ([d792d03](https://github.com/kazetsukaimiko/freedriver-web/commit/d792d03c5357e69698da13d2efd7bf11bbba257b)), closes [#338](https://github.com/kazetsukaimiko/freedriver-web/issues/338)
* **deploy:** persist dashboard live-commands env ([5fb534f](https://github.com/kazetsukaimiko/freedriver-web/commit/5fb534f0c8090aa6dea9846487ca244f7bc7e95f))
* **deploy:** persist dashboard live-commands env ([e749be3](https://github.com/kazetsukaimiko/freedriver-web/commit/e749be3c012f93f80237e67f8b0b5781bcee70f7)), closes [#291](https://github.com/kazetsukaimiko/freedriver-web/issues/291)
* **deploy:** stamp Release PRs as YEAR-MONTH_rN ([68181e3](https://github.com/kazetsukaimiko/freedriver-web/commit/68181e3629206d578ca18f718631a9fde7d9557c))
* **deploy:** stamp Release PRs as YEAR-MONTH_rN ([f1d5338](https://github.com/kazetsukaimiko/freedriver-web/commit/f1d53388bb0f2c019e98ab25827dbe94411f3683)), closes [#312](https://github.com/kazetsukaimiko/freedriver-web/issues/312)
* **keycloak:** pin the freedriver-dispatcher redirect to the grok.com callback ([e4e46b7](https://github.com/kazetsukaimiko/freedriver-web/commit/e4e46b76d3250e47e002b1026fb916423d0d760b))
* **keycloak:** return the created house from the interface ([6572032](https://github.com/kazetsukaimiko/freedriver-web/commit/657203238576811c5e2d1276da143e3b2d1bd8e7)), closes [#319](https://github.com/kazetsukaimiko/freedriver-web/issues/319)
* **keycloak:** stop passing a bootstrap admin username without a password ([441603a](https://github.com/kazetsukaimiko/freedriver-web/commit/441603a09f74cb368d01d5cde85434643b531332))
* **keycloak:** stop passing a bootstrap admin username without a password ([99f09b0](https://github.com/kazetsukaimiko/freedriver-web/commit/99f09b022c6f4d7900b16f0a9ffdeffe6dd12c61)), closes [#140](https://github.com/kazetsukaimiko/freedriver-web/issues/140)
