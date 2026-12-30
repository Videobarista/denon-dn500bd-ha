# Denon DN-500BD MKII for Home Assistant

⭐ **Using or liking this integration? Give it a star on [GitHub](https://github.com/Videobarista/denon-dn500bd-ha)**, it helps others find it.

[![Release](https://img.shields.io/github/v/release/Videobarista/denon-dn500bd-ha)](https://github.com/Videobarista/denon-dn500bd-ha/releases)
[![Ruff](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/ruff.yml/badge.svg?branch=main)](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/ruff.yml)
[![Hassfest](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/hassfest.yml/badge.svg?branch=main)](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/hassfest.yml)
[![HACS](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/hacs.yml/badge.svg?branch=main)](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/hacs.yml)
[![Tests](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/tests.yml)
[![CodeQL](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/codeql.yml)
[![Local only](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/local-only.yml/badge.svg?branch=main)](https://github.com/Videobarista/denon-dn500bd-ha/actions/workflows/local-only.yml)
[![IoT class](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FVideobarista%2Fdenon-dn500bd-ha%2Fmain%2Fcustom_components%2Fdenon_dn500bd%2Fmanifest.json&query=%24.iot_class&label=IoT%20class&color=41BDF5)](#local-only)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Quality scale: Gold (aligned)](https://img.shields.io/badge/quality%20scale-Gold%20(aligned)-ffd700.svg)](#quality-scale)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/Videobarista/denon-dn500bd-ha/badge)](https://scorecard.dev/viewer/?uri=github.com/Videobarista/denon-dn500bd-ha)

<!-- ha-marketplace:exclude-start -->

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Videobarista&repository=denon-dn500bd-ha&category=integration)

<!-- ha-marketplace:exclude-end -->

Control and monitor a **Denon Professional DN-500BD MKII** Blu-ray / DVD / CD /
media player from Home Assistant over Ethernet (TCP port 9030).

> **Disclaimer:** this is an independent community project. It is **not
> affiliated with, endorsed by or connected to Denon, Denon Professional,
> inMusic Brands or D&M Holdings**. Product names are used for identification
> only. The logo in this repository is a generic drawing, not a Denon logo.

## Supported devices

| Device | Status |
| --- | --- |
| Denon Professional **DN-500BD MKII** | Supported and tested (firmware 00004072, model `DN-500BDUS`), over its LAN port (TCP 9030). |
| Other Denon or Denon Professional players | Not supported: they use other control protocols. |

The player must be connected with its LAN port; the RS-232 port is not used.

## Supported functions

- **Media player** with play, pause, stop, next/previous chapter, power off,
  power on through an entity of your choice (see [Power on](#power-on)),
  mute, title/artist/album (CD text and file tags) and the position and
  length of the current title.
- **Push updates**: the player reports status changes itself; see
  [How data is updated](#how-data-is-updated).
- **Sensors**: connection (with the reason when offline), disc status, disc
  type, playback status, chapter / title numbers, audio format, channels,
  sample rate, audio and subtitle language, elapsed/remaining time, last seen.
- **Device page**: the player's **MAC address** in the device info and its
  **IP address** as a diagnostic sensor, also while the player is off. The
  protocol cannot report the MAC address, so it is read from the ARP cache of
  the Home Assistant host once the player has answered. That only works when
  the player is in the same network segment (not behind a router or in
  another VLAN); otherwise the device page simply shows no MAC address.
- **Settings** (configuration entities): output level, maximum volume,
  picture adjustments, video resolution, aspect ratio, TV system, HDMI colour
  space and deep colour, HDMI and coaxial audio format, dynamic range,
  speaker configuration, time display, remote-control code, auto play, auto
  resume, on-screen display, IR sensor, HDMI CEC, program mode, 1080p24
  conversion, 3D output, PIP and secondary-audio marks.
- **Buttons** for the remote-control functions: tray, home, disc top/pop-up
  menu, options, setup, return, cursor keys, enter, audio track, subtitle,
  angle, colour keys, title skip and front-panel lock.
- **Only what your player supports**: during setup the integration asks the
  player once which settings it can report and caches the answer, so Home
  Assistant starts normally while the player is switched off.
- Entities are named in groups (Audio, Disc, Menu, Navigation, Playback,
  System, Video) so they sort logically. Less common ones are disabled by
  default; enable them in the entity settings.

- **Repairs**: when the power-on entity you chose no longer exists, a repair
  issue explains how to pick another one.
- **Clear errors**: a command that fails while the player is on shows an
  error in Home Assistant (and stops an automation), in your language.

There is no camera/snapshot entity: the player has no way to send a picture.

## How data is updated

- **Push**: the player reports status changes by itself (play, pause, stop,
  chapter, tray, disc). Home Assistant shows them within a fraction of a
  second, without waiting for a poll.
- **Light poll**: every 10 s (configurable, 5-60 s) the status, disc and
  time code are read, so the position stays in step. The media position is
  extrapolated by Home Assistant in between, so a playing disc does not write
  a new state every few seconds.
- **Settings**: re-read every 5 minutes, and right after you change one (the
  player's answer is what Home Assistant shows).
- **Media details** (audio format, languages, chapter counts): read when a
  disc starts or the chapter or title changes.
- **While off**: one small request every 10-30 s until the player answers;
  see [Behaviour when the player is off](#behaviour-when-the-player-is-off-or-unreachable).

Everything goes over one TCP connection to the player, the only one it
accepts.

## Use cases

- **Cinema at home**: dim the lights when a film starts, bring them up on
  pause or at the end.
- **Projection booth or meeting room**: start a disc from a dashboard or a
  button panel, check from a distance what is playing and how long it runs.
- **Power control**: switch the player on through an IR blaster or RS-232
  gateway together with the projector and amplifier, and off again at night.
- **Status overview**: see on a dashboard whether the player is on, which
  disc is in and which audio format it plays.

## Examples

Dim the lights when playback starts and bring them up on pause:

```yaml
automation:
  - alias: "Blu-ray: lights for playback"
    triggers:
      - trigger: state
        entity_id: media_player.denon_dn_500bd_mkii
        to: playing
        id: playing
      - trigger: state
        entity_id: media_player.denon_dn_500bd_mkii
        from: playing
        to: paused
        id: paused
    actions:
      - choose:
          - conditions:
              - condition: trigger
                id: playing
            sequence:
              - action: light.turn_on
                target:
                  entity_id: light.living_room
                data:
                  brightness_pct: 5
          - conditions:
              - condition: trigger
                id: paused
            sequence:
              - action: light.turn_on
                target:
                  entity_id: light.living_room
                data:
                  brightness_pct: 60
```

Switch the player to standby at night when nothing is playing:

```yaml
automation:
  - alias: "Blu-ray: standby at night"
    triggers:
      - trigger: time
        at: "01:00:00"
    conditions:
      - condition: not
        conditions:
          - condition: state
            entity_id: media_player.denon_dn_500bd_mkii
            state: playing
    actions:
      - action: media_player.turn_off
        target:
          entity_id: media_player.denon_dn_500bd_mkii
```

A power-on script for an IR blaster (choose it as the **power-on entity**):

```yaml
script:
  denon_bluray_on:
    alias: "Denon Blu-ray on"
    sequence:
      - action: remote.send_command
        target:
          entity_id: remote.ir_blaster
        data:
          device: denon_dn500bd
          command: power_on
```

## Known limitations

- **No power on over the network**: in standby the player switches its LAN
  port off, so power on needs a power-on entity (IR, RS-232, smart plug).
- **One controller at a time**: the player accepts a single connection on
  port 9030; other control software has to be closed.
- **No discovery**: the player does not announce itself on the network, so it
  is added by its address.
- **Titles only for CD text and files**: Blu-ray and DVD discs do not report
  a title.
- **No fast forward or rewind** from Home Assistant: the protocol guide lists
  conflicting codes.
- **Refused commands**: during unskippable disc content and in some menus
  the player refuses play, pause or skip; that is not shown as an error.
- **MAC address** only when the player is in the same network segment as Home
  Assistant.
- **No picture**: the player cannot send a snapshot.
- Some settings that the guide lists as write-only can be read back, but not
  all of them; settings the player does not report get no entity.

## Requirements

- Home Assistant 2025.3 or newer.
- The player connected to the network with its LAN port. Check the IP address
  on the player under **Setup > Network > Information**; a DHCP reservation
  or a fixed address is recommended.
- **Only one controller at a time.** The player accepts a single connection on
  port 9030. Close other control software (Extron, Crestron, Companion, test
  scripts) while Home Assistant is connected.

<!-- ha-marketplace:exclude-start -->

## Installation

### Marketplace (Home Assistant 2026.11 or newer)

1. Go to **Settings > Marketplace** and look for **Denon DN-500BD MKII**.
2. If it is not listed, select **Add from link** (upper-right corner), enter
   `https://github.com/Videobarista/denon-dn500bd-ha` and select **Add**
   (choose **Integration** if the Marketplace asks for the type). The
   Marketplace asks you to connect GitHub first if you have not done so yet.
3. Install it and restart Home Assistant.

The **Open in HACS** badge above opens the repository in the Marketplace too.

### HACS (Home Assistant before 2026.11)

1. In HACS, open the menu (three dots) and choose **Custom repositories**.
2. Add `https://github.com/Videobarista/denon-dn500bd-ha` with category
   **Integration**.
3. Install **Denon DN-500BD MKII** and restart Home Assistant.

### Manual

Copy `custom_components/denon_dn500bd` into the `custom_components` folder of
your Home Assistant configuration and restart Home Assistant.

<!-- ha-marketplace:exclude-end -->

## Configuration

**Settings > Devices & services > Add integration > Denon DN-500BD MKII**

| Field | Description |
| --- | --- |
| Host | IP address or hostname of the player. |
| Port | `9030` (the player's control port). |
| Add even if the player is switched off now | Creates the entry without testing the connection. The supported settings are detected the first time the player answers; the setting entities then appear by themselves. |

Options (**Configure** on the integration):

| Option | Description |
| --- | --- |
| Status poll interval | Seconds between light status polls (5-60, default 10). |
| Power-on entity | Script, switch, input boolean, button or input button that switches the player on (see [Power on](#power-on)). Leave empty to hide the power-on button. |
| Detect supported features again | Clears the cached capabilities, for example after a firmware update. |

The address can be changed later with **Reconfigure**.

The player is added by its address: it does not announce itself on the
network, so Home Assistant cannot discover it.

Up and running? [Give the project a ⭐](#like-this-integration) so I know
it's in use.

## Behaviour when the player is off or unreachable

A switched off player is a normal state, not an error:

- Setup never fails because of it, and nothing is logged above INFO.
- The **Connection** sensor stays available and shows `offline` with the
  reason in its `reason` attribute. The media player shows **off**; the other
  entities are unavailable.
- An unreachable player is noticed within about 20 seconds (5 s timeouts; a
  poll stops at the first request that gets no answer).
- While offline, one small request is tried every 10 s for the first two
  minutes, then every 20 s, and after five minutes every 30 s. After a power
  on through the power-on entity it tries every 5 s for three minutes. As soon
  as the player answers, everything is refreshed and push updates resume. The
  integration never gives up.
- A dropped connection first gets one quick reconnect attempt, so a short
  network hiccup does not make the player flip to offline.
- Commands sent while the player is off are skipped and only logged at
  debug level. A command that fails while the player is on (no answer, or a
  setting it does not accept) shows an error; a refused remote-control key
  (menus, unskippable content) does not.

### Power on

Power off works over the network, power on does not: in standby the player
switches its network port off completely (it does not even answer on the
network any more), so nothing can reach it over Ethernet.

To switch it on from Home Assistant, pick a **power-on entity** in the
options: a script, switch, input boolean, button or input button that powers
the player on, for example through an IR blaster, an RS-232 gateway or the
remote-control input. The media player then gets a power-on button that runs
this entity and looks for the player every 5 s while it boots. Without a
power-on entity the power-on button is hidden.

## Troubleshooting

| Connection reason | Meaning | What to do |
| --- | --- | --- |
| `connect_timeout` | Nothing answers at this address: the player is in standby (its network port is off) or switched off at the mains, the cable is unplugged or the IP address is wrong. | Switch the player on. Otherwise check power and cable, give the player a DHCP reservation and update the address with **Reconfigure**. |
| `host_unreachable` | The address does not answer on the network at all: usually the player in standby, otherwise no route to its network. | Switch the player on. If it is on, check VLANs, routing and firewall rules. |
| `connection_refused` | The player is on but refuses the connection: another controller holds the single connection on port 9030. | Close other control software. |
| `no_response` | The connection opens but the player does not answer within 5 s: standby, or its network interface is stuck. | Wake the player. If it keeps happening while the player is on, power-cycle it (a known issue of this player's LAN port). |
| `connection_lost` | The player closed the connection (switched off, rebooted, or another controller took over). | Usually recovers by itself within 10-30 s. |
| `network_error` | Any other network error. | Enable debug logging (below) and check the log. |
| `starting` | Home Assistant is still starting the integration. | Wait a few seconds. |

Other questions:

| Symptom | Explanation |
| --- | --- |
| Play, pause or next does nothing | The player refuses commands during unskippable disc content (warnings, trailers) and in some disc menus. This is expected and only logged at debug level. |
| No title for Blu-ray or DVD | Discs do not report a title; only CD text and file tags (USB/SD) do. |
| Position and length look odd | They are those of the current title, as reported by the player: in a disc menu or between titles they start again. |
| A setting entity is missing | It is disabled by default (enable it), or your player did not report it during the probe: use **Detect supported features again** with the player switched on. |
| A select shows `unknown` | The player reports a value that is not in the documented list. |
| "did not accept the new setting" | The player refused the setting change. Try again with playback stopped. |
| "stopped answering while the command was sent" | The connection dropped during the command; the player is checked again right away. See the connection reason above. |
| Repair: "Power-on entity not found" | The script or switch you chose for power on was deleted or renamed. Choose another one under **Configure**; the repair disappears by itself. |

Debug logging:

```yaml
logger:
  logs:
    custom_components.denon_dn500bd: debug
```

The diagnostics download (device page > **Download diagnostics**) contains the
raw status values and never the IP or MAC address.

## Protocol notes

Built from the DN-500BD MKII *Serial Command Protocol Guide* (v1.1) and
measured on a real player (firmware 00004072). On the LAN port the player
differs from the RS-232 description:

- Replies are plain text without a terminator: `ack`, `nack`, or `ack+`
  followed by the answer (`@0STPL`, `0000113`, `error`, `unknow`).
- Status changes are pushed by the player (each one twice) and can arrive
  before or after the reply to a request.
- `?ET` / `?RM` answer `hhhmmss` without the `@0ET` prefix and give the
  elapsed / remaining time of the current title; the integration converts
  them to seconds for Home Assistant.
- Several settings that the guide lists as write-only can also be read back
  (mute, output level, picture, audio and video settings); those are what the
  capability probe looks for.
- The video resolution is reported one higher than the documented set codes
  (1080p is reported as `7`). The integration maps the reported values and,
  on the first change, checks whether the set codes are shifted as well and
  corrects itself if needed.
- Fast forward / rewind are not offered: the guide lists conflicting codes.

## Security

The player's control protocol has **no login and no encryption**: anything
on the same network can control it, read its status or pretend to be it.
The integration adds its own safety layer, but only the network can close
that gap.

What the integration does:

- **Only fixed commands reach the player.** Commands come from built-in
  tables; numbers are rounded and clamped, choices come from a fixed list.
  A final guard refuses anything that is not plain printable ASCII, contains
  the start (`@`) or end (Enter) character, or exceeds the protocol's 600
  bytes. No free text from Home Assistant is ever sent.
- **Validated input.** The host must be an IP address or host name (no
  scheme, port or path); the port is 1-65535; the poll interval 5-60 s; the
  power-on entity is limited to scripts, switches and buttons.
- **The player's answers are not trusted blindly.** A burst larger than
  2 KB is discarded, values are capped at 64 characters, control characters
  are removed from titles, numbers are parsed defensively, and an error while
  handling a message never stops the connection. The parser is fuzzed with
  [Atheris](https://github.com/google/atheris) in CI.
- **No flooding.** One connection, at least 40 ms between commands (the
  protocol asks for 30 ms), at most 10 control commands waiting (more are
  refused with an error, for example from an automation in a loop), and
  reconnects every 5-30 s with one small request.
- **Nothing to leak.** No passwords or tokens exist; log messages name the
  player instead of showing its IP address, raw debug lines are shortened,
  and diagnostics redact the address.
- **No open ports.** The integration only makes an outgoing TCP connection
  to the player; it does not listen on any port or use webhooks.
- **Risky settings are not exposed**: network settings, firmware update,
  factory reset and the parental-control password are left out on purpose.
- **No third-party Python packages**; CI actions are pinned to commit SHAs
  and run with minimal permissions; Ruff's security rules (Bandit) and
  CodeQL run on every change.

### Local only

The integration only talks to your player, never to the internet or any
other service. Two automated checks back the **Local only** badge:

- `scripts/check_local_only.py` (the badge's workflow) reads the manifest and
  the code: local IoT class, local network connectivity only, no dependencies
  or extra Python packages, only allowed imports, no listeners, HTTP, UDP or
  raw sockets, one TCP connection from `api.py` to the configured host and
  port, and no hard-coded addresses. Every address comes from your
  configuration.
- The tests run the real client against a fake player and record every
  connection during the config flow, setup, polling, a reconnect and
  commands; all of them must go to the configured address and port.

Three things are allowed on purpose, and explained in the checker:

- `api.py` uses the `socket` module only to switch off Nagle's algorithm
  (`TCP_NODELAY`) on the player's own connection.
- If you set a **power-on entity**, turning the player on calls that
  entity's service (script, switch, button). What that entity does, for
  example a cloud-controlled smart plug, is up to its own integration.
- `mac_address.py` reads the ARP cache of the Home Assistant host
  (`/proc/net/arp`) to find the player's MAC address. It is a local file;
  nothing is sent for it.

Network discovery (Zeroconf, SSDP, DHCP) would be local too, but the player
announces nothing, so the integration has none.

A host name you enter is looked up through your own DNS. The **IoT class**
badge shows the class declared in the manifest (`local_push`: the player
pushes changes over the local network). What Home Assistant itself does (for
example its optional analytics) is up to your Home Assistant settings.

### Network advice

Recommended network setup:

1. Put the player in an AV/IoT VLAN with a DHCP reservation.
2. Allow only Home Assistant to reach the player on **TCP 9030**; block all
   other incoming traffic to the player.
3. Block the player's own internet access (set BD-Live network access to
   *Prohibited*); open it only temporarily for a firmware update.
4. Block the player from reaching Home Assistant and the rest of your LAN;
   it never needs to start a connection itself.
5. Keep an IR or RS-232 gateway used for power-on in the same VLAN, with the
   same rules.

See [SECURITY.md](SECURITY.md) to report a vulnerability.

## Quality scale

This custom integration is **aligned with the Gold tier** (and so Bronze and
Silver) of the
[Home Assistant integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/).
Home Assistant only grades core integrations, so this is a self-assessment,
not an official tier: every rule is marked done or exempt, with the reason, in
[`quality_scale.yaml`](custom_components/denon_dn500bd/quality_scale.yaml).

The tests run the real protocol client against a fake player and cover the
config, options and reconfigure flows, the offline behaviour and reconnection,
every entity platform, the action errors and the repair issue. The Tests
workflow fails when coverage of the integration drops below 95 %.

## Removal

1. **Settings > Devices & services > Denon DN-500BD MKII > ⋮ > Delete**.
2. Remove it in the Marketplace (or in HACS before Home Assistant 2026.11,
   or delete `custom_components/denon_dn500bd`) and restart Home Assistant.

## Like this integration?

Everything runs locally and the integration never reports anything back, so
I have no idea how many people use it. If it's useful to you, a ⭐ on
[GitHub](https://github.com/Videobarista/denon-dn500bd-ha) is the simplest
way to let me know. It costs you one click and also helps other DN-500BD MKII
owners find the integration.

Running it with another firmware version? Let me know in an
[issue](https://github.com/Videobarista/denon-dn500bd-ha/issues), so it can be
added to [Supported devices](#supported-devices).

## License

[MIT](LICENSE). Not affiliated with Denon; see the disclaimer at the top.
