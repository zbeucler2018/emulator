# Steam cleanup validation — Box, 2026-12-16

## Checkout and live wiring

Work is on `codex/steam-basics` in
`/home/service/Documents/ChatGPT/Emulation/steam-basics`, based on local
`41a41d1`. Docker Compose labels and bind mounts identify
`/home/service/repos/emulator` as the live checkout. Its `main` branch was clean.
The starting workspace's `retro-rewind` worktree was at `b12e2f7`; it was not
used as the deployment baseline or edited. The parent workspace's existing
untracked files were left alone.

Before testing, live RomM, MariaDB, WebStation, and metrics were running;
`emulator-steam-1` was already stopped with exit code 127. It was not started.
Live ports were 8080, 3010, 3011, and the existing Tailscale-bound UDP 59000.
The current Serve routes `/`, `/steam`, `/streaming`, and `/metrics` were read
and left unchanged. No merge, push, deployment, host package installation, or
RPCS3 upgrade was performed.

The actual running WebStation image ID was
`sha256:62af2272e2a4549920159450847705f456ddee5ef360738c57cb8e7805c3d104`,
with upstream WebStation v0.15.3-ls42 and webstation-broker 0.15.3. This differs
from older documentation and was verified from the container, not inferred
from a tag or GitHub main.

This branch updates the WebStation base to the RomM tag `v0.18.0-ls58`, pinned
at `sha256:b2294665c44188c4e65d84a6033b5ba6adfa092dea565a0df7d391549d48e62d`.
The updated derivative image built successfully, including its 20 upstream
frontend tests and the existing controller-slot customization. The full
interactive runtime validation below predates this image update and used the
then-running 0.15.3 image; no live service was restarted for this branch.

## Isolated setup

Compose project: `steam-basics-test`. All writable bind mounts were checked to
be under `/tmp/emulator-steam-basics-20261216`. New database, Redis, RomM assets,
Steam profile, and emulator profile were used. Fresh credentials were used
for this disposable stack; live account credentials were not reused.

Loopback-only test ports:

| Service | Port |
| --- | --- |
| RomM | 23080 |
| Steam/Selkies | 23020 |
| WebStation/Selkies | 23010 |
| Metrics | 23011 |

The test used the locally installed pinned RomM 5.4.1 and Steam image, plus the
actual live WebStation image ID above. Steam bootstrapped its client into the
fresh test profile only. Its host library mount pointed at an empty disposable
`steamapps` directory. The game source was read-only. RPCS3 firmware, selected
Skate 3 settings/install files, and cache were copied without hard links into
the test profile. No live Wii NAND or shared Mii database was mounted into the
test profile. GPU access was shared; no host driver settings were changed.

The first attempt needed empty nested mountpoint directories in the test
library. The final Steam catalogue uses the `steam-library.py session` command,
with no nested descriptor bind mount or dependency on installed games.

## Results

- **Repository checks:** 52 Python tests passed via
  `python3 -m unittest discover -s tests -p 'test_*.py' -q`; all 5 Infinity Blade
  launcher tests passed; `sh tests/test-dolphin-mii-wrapper.sh` passed.
  Compose configuration validation and `git diff --check` passed.
- **Steam API lifecycle:** real isolated RomM scan indexed Steam Session as
  Linux; `POST /api/streaming/sessions` returned 202 and the stream origin.
  Two consecutive start → `save-and-exit` → restart cycles passed. Both exits
  returned `released:true`, the broker returned idle, and no Steam process
  remained. `saved:false` is intentional: Steam persists its own data, not a
  RomM save archive. The container remained healthy while idle.
- **Unrelated-process safety:** a separate `sleep` process in the disposable
  Steam container survived both session stops. Existing AppID unit tests still
  verify that the shared Steam client is excluded from game stop targets.
- **Steam browser stream:** RomM's embedded stream displayed the ordinary Steam
  login UI. A direct tab on the same Selkies stream accepted mouse clicks and
  typed `isolated-input-check` into the account-name field, without submitting
  a login. After restart the login UI rendered again. Browser automation could
  not target the nested canvas reliably, so direct-stream input was checked
  separately from the RomM embedded-frame rendering and lifecycle.
- **Vendor files:** the initialized Selkies `web/index.html` SHA-256 was
  `e7dd92396be152e6bcc301cfab5aa6c352b147ba81927df2fb107379ffa434c4`, exactly
  matching the pinned image's stock `selkies-dashboard/index.html`. The fresh
  Labwc autostart was `/usr/bin/wrapped-steam`; no Ubisoft rule was present.
- **Non-Steam stream:** RomM launched Skate 3 through the independent WebStation
  broker and issued its authenticated stream URL. The browser displayed shader
  compilation, the title screen, and animated game video. RPCS3 keyboard input
  was observed. Only the disposable controller profile was set to Keyboard.
- **Metrics:** both isolated `/metrics` and the existing live loopback metrics
  endpoint returned HTTP 200 with Prometheus text. The real existing
  `https://box.tail71340c.ts.net/metrics` path also returned HTTP 200.

Real testing found and fixed the generic broker restart display environment:
applications need Labwc's `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, and
`XDG_RUNTIME_DIR=/config/.XDG`, rather than the outer capture display inherited
by s6. Tests also cover zombie exclusion, container lifetime reconciliation,
failed shutdown retaining its claim, concurrent launch rejection, authentication,
invalid descriptors, and safe session catalogue creation/pruning.

## Skate 3: upstream fix enabled

The old workaround was in `config/webstation/sitecustomize.py`, enabled by
`ROMM_RPC3_SKATE3_SAVE_FILTER` in Compose. It removed `BLUS30464_INSTALL` from
an old broker helper's export set. It was a **WebStation save-export workaround**,
not an RPCS3 patch fixing the game's save-writing implementation. It is removed
in this update.

Exact upstream fix:

- [PR #155](https://github.com/romm-streaming/romm-broker/pull/155), merged as
  [9586139](https://github.com/romm-streaming/romm-broker/commit/9586139aaa17356574d6e20ddb4ff31c21b49dea).
- Implementation [8efb6db](https://github.com/romm-streaming/romm-broker/commit/8efb6dbf2bafbc5b5445a914a9fe19cfdb854728), plus older-archive restore handling
  [072a196](https://github.com/romm-streaming/romm-broker/commit/072a1969f131554d1622ceceada7dad2465a8215).
- First released in [webstation-broker 0.15.2, October 25, 2026](https://github.com/romm-streaming/romm-broker/blob/v0.15.2/CHANGELOG.md).

The new pinned `lscr.io/linuxserver/webstation:romm` image is
`v0.18.0-ls58`, with webstation-broker 0.18.0. Its save subtrees remain
`home/00000001/savedata` and `savestates`; the installed-game `game/` tree is
not exported as a save. The deployment-local filter and its Compose flag are
therefore no longer present.

The test used the installed
**RPCS3 0.0.43-20410-c365ea76**, firmware 4.92, and Skate 3 BLUS30464. No binary
was upgraded. A fresh profile reached the title/intro stream. For the native
save check, a copy of the October 23 RomM save archive was uploaded into the
isolated RomM instance and restored by its normal session API. RPCS3 logged
`cellSaveDataAutoLoad2` for `BLUS30464-ALIAS_SKATER`.

At approximately 1:27 into that run, RPCS3's RSX thread failed with:

> Dead FIFO commands queue state has been detected!

The frame remained black. This prevented an in-game save and subsequent
restart/reload verification. No native-save success is claimed from that run
because the renderer failure occurred first. The upstream WebStation save fix
is now relied upon, and no new game-specific configuration workaround was
added. The copied original archive remained unchanged; live
profiles, save archives, and the RPCS3 executable were untouched.

## Limits and deliberate regressions

Steam authentication, authenticated Store/Library navigation, games, third-party
launchers, physical controllers, mobile Safari, and audible output were not
validated. The fresh profile was deliberately left signed out; neither login
state nor account preferences were copied from the live profile. Browser
video/input and the owned process lifecycle were exercised.

The old `/steam` URL is no longer the branch's stream URL. The separate root
HTTPS origin in `config/config.yml` is not yet provisioned. Tests used a
localhost origin; remote HTTPS access requires a separately authorized routing
change before deployment. Existing live routing was not changed.

Ubisoft window resize/remap/focus corrections, Black Flag preference edits,
forced Big Picture startup, and the custom Steam-only desktop menu are removed.
Existing per-game preferences are preserved, so previously written settings do
not automatically revert. Existing 32-bit NVIDIA bind paths remain unchanged;
on Box the old `580.178.04` sources are pre-existing directories dated December
13, while RPCS3 reports driver `580.196.7`. Their repair and game compatibility
are outside this cleanup; the 64-bit Steam UI test passed.

The canonical Wii Mii file remained at
`/srv/emulator/webstation/.romm-shared/dolphin-wii/RFL_DB.dat`, SHA-256
`0551b99ee67361474083f0139567b8f83f6bbddfe45a0cf624e476e0747cb2f1`.
Dolphin, Retro Rewind, their wrappers/configuration, metrics configuration,
Caddy, storage, projector, Yosemite Arcade, and live Tailscale routes were not
edited.

## Cleanup and rollback

The disposable Compose project is stopped and removed after validation; the
original live containers remain in their original running/stopped state.
Test scripts, sanitized Compose configuration, logs, copied profiles, and
lifecycle transcript remain under `/tmp/emulator-steam-basics-20261216` for
inspection. They are disposable and are not deployed or committed.

No live rollback is needed. Keep using `/home/service/repos/emulator` at
`41a41d1`; this worktree is independent. To abandon the change, remove only this
worktree/branch after retaining any desired diff. Do not reset the original
checkout or delete persistent game data. Future adoption and rollback of the
few previously generated Labwc files are described in
[Steam integration](steam-integration.md#persistent-data-and-existing-profiles).
