# Steam through RomM

Steam is a separate LinuxServer Steam/Selkies container. The basic entry is
**Steam Session**: select Steam in its RomM Play menu, interact with the ordinary
Steam UI, then use RomM's exit control. A new session starts the client again.
A fresh profile shows Steam's own login UI; credentials are entered there.
No game launch or Steam login is required to claim this session.

## Lifecycle and ownership

Before a future deployment, add the entry to the existing descriptor catalogue:

```sh
python3 scripts/steam-library.py session --destination /path/to/catalogue/Steam
```

Use the catalogue path mounted read-only into both RomM and Steam. This command
needs no host Steam library, refuses to overwrite a different existing file,
and touches no Steam profile. A later `catalog --prune` retains this entry.
Scan the Steam platform after deployment to index it. Its descriptor type is
`romm-steam-client`; it deliberately has no AppID or storefront metadata tag.

The private broker at `steam:8000` authenticates requests using
`X-Broker-Secret`. Selkies supplies video, audio, and input. The broker uses the
upstream `/usr/bin/wrapped-steam` launcher without Big Picture arguments and
tracks the client until exit. Startup uses the image's ordinary desktop defaults.
`RESTART_APP=false` prevents the image watchdog from undoing a session stop.
The container remains healthy while Steam is closed, so RomM can start it again.

Whole-client sessions require `STEAM_DEDICATED_CLIENT=true` in a dedicated
Docker container with its own PID namespace and Steam home. This declares that
the service owns this client, including the client the upstream desktop starts
at container boot. Never combine it with host PID mode or a shared Steam home.
Stop sends `steam -shutdown` and waits for the client to disappear. A failed
shutdown retains the claim and reports an error for retry; it does not kill
other processes. Persisted claims are tied to the container PID namespace.

Existing `romm-steam-app` descriptors still use the generic AppID path. Those
sessions require a signed-in client and stop only the selected game's processes;
they **never shut down the shared Steam client**. No launcher-specific window,
focus, Steam Input, or launch-option changes remain. Individual games, launchers,
and controllers are outside this cleanup's acceptance criteria.

## Stream URL

Selkies now serves its stock HTML at `/`, using `SUBFOLDER=/`. The container
still publishes only `127.0.0.1:3020`. Its broker has no host port.
`config/config.yml` points RomM at `https://box.tail71340c.ts.net:8443`, a separate
root origin intended for a future tailnet-only HTTPS listener. That listener
must be configured before deployment. **This cleanup does not create it or
change live routing.** The existing live `/steam` route is incompatible with the
new root layout and is not an acceptance-test target for this branch.

For isolated testing, use a separate loopback port and set the test RomM stream
host to that origin, for example `http://127.0.0.1:23020`. Localhost is a browser
secure context; a remote browser needs an appropriate secure origin or SSH
forwarding. Do not expose the unauthenticated Selkies desktop to the LAN/public
internet. The intended remote access boundary remains authenticated Tailscale.

There is no HTML `<base>` injection, query-string slash trick, or replacement
vendor patch. Sudo, command execution, file transfer, printing, webcam, and
browser application/file sidebars retain their existing restrictions. The
upstream desktop menu is restored, including its normal launchers.

## Persistent data and existing profiles

The existing `/srv/emulator/steam` profile and writable host `steamapps` library
mounts are unchanged. Keep host Steam closed whenever that shared library is in
use by the container. The library staging behavior is unchanged. Steam preferences,
controller profiles, launch options, logins, prefixes, library, and saves are
not reset or migrated by this change. Previously written Black Flag preferences
remain whatever the user last chose; startup no longer forces them.

Removing an init script does not undo files it previously wrote. Before a future
live adoption, stop the dedicated Steam container and back up its profile. In a
**copy** first, inspect `.config/labwc/autostart` and `menu.xml` against the files
removed in this branch. Only when they exactly match those generated files,
restore the corresponding `/defaults/autostart_wayland` and
`/defaults/menu_wayland.xml` from the pinned image. Remove only the
`romm-ubisoft-connect-redraw` rule from `rc.xml` if still present. Preserve other
user edits. Do not delete the Labwc directory, Steam userdata, or preferences.
The upstream image regenerates its compositor rules during initialization;
there is no new migration hook running on every startup.

Back up `/srv/emulator/steam` while quiescent. RomM emulator-save backups remain
separate. Steam Cloud does not replace local backups.

## Validation and rollback

See [cleanup validation](steam-cleanup-validation.md) for the exact checkout,
images, tests, limitations, and Skate 3 result. An HTTP 200 alone is not evidence
of a working stream or input.

Fast repository checks:

```sh
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/test-infinity-blade-launcher.py
sh tests/test-dolphin-mii-wrapper.sh
docker compose --env-file /path/to/deployment.env --profile steam config --quiet
```

Do not run an isolated Compose project by merely changing its project name:
this deployment has fixed host paths and ports. Replace every writable data
mount with a disposable directory, replace all published ports, use fresh
credentials, and keep the test network separate. Do not mount the live Steam
library writable, live emulator profiles, or the canonical Wii Mii database.

Nothing was merged, pushed, or deployed by this cleanup. The original checkout
and running stack remain the rollback baseline. Before any later deployment,
retain the old image, config, profile backup, and routing configuration. To roll
back code, return to `41a41d1` in a separate checkout; restore only the explicitly
changed configuration and UI files from that backup. Do not restore over newer
saves or erase any persistent directories.

## Upstream references

- [LinuxServer Steam](https://docs.linuxserver.io/images/docker-steam/)
- [LinuxServer Steam source](https://github.com/linuxserver/docker-steam)
- [Selkies configuration](https://docs.linuxserver.io/selkies/user-guide/configuration/)

The pinned Steam image remains
`sha256:f3d8f5e8c80c5ce809c839ada788fd69132b2314fcad2e7804ca725671aa5c65`.
The existing GPU, input-device, and 32-bit driver settings remain unchanged.
