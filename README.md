# Token Meter — local token usage meter for Codex, Claude Code, and AI coding agents

![Token Meter running as a small Codex usage watermark in the lower-right corner of a real Windows desktop, with personal desktop icons and taskbar blurred](docs/assets/marketing/token-meter-real-desktop-blurred-v2.png)

**Monitor the usage your AI coding agents report—without opening another
dashboard.**

Token Meter is an open-source, local token usage meter and desktop widget for
Codex, Claude Code, and future AI coding-agent adapters. Its compact automotive
fuel-gauge interface keeps provider status, reported usage, known limits, reset
times, and data freshness within reach from the Windows system tray, macOS menu
bar, or Linux desktop.

Token Meter does not turn unrelated provider limits into a made-up balance. When
a trustworthy quota is unavailable, it says so.

> Token Meter is an early-stage open-source project. The screenshot above shows
> the real Windows desktop widget reading a local Codex usage event; desktop
> shortcuts and the taskbar are blurred for privacy. Reported values vary by
> provider, account, local data availability, and collection time.

## Contents

- [AI coding-agent usage at a glance](#ai-coding-agent-usage-at-a-glance)
- [Who Token Meter is for](#who-token-meter-is-for)
- [Codex and Claude Code support](#codex-and-claude-code-support)
- [Install Token Meter from source](#install-token-meter-from-source)
- [Enterprise token visibility demonstrator](#enterprise-token-visibility-demonstrator)
- [Desktop widget behavior](#desktop-widget-behavior)
- [Privacy and trust](#privacy-and-trust)
- [FAQ](#frequently-asked-questions)
- [Build and contribute](#build-a-desktop-package)

## AI coding-agent usage at a glance

- **One glance, provider by provider.** See connections, reported meters, reset
  times, and freshness without implying that different quotas are equivalent.
- **Honest unknowns.** Unsupported limits remain unavailable instead of becoming
  fabricated percentages or token estimates.
- **Local-first by default.** Supported usage data is read from legitimate local
  CLI files; prompts, completions, source code, shell history, tokens, and
  cookies are out of scope.
- **Useful when disconnected.** The last successful snapshot remains available
  offline and is clearly marked `CACHED` and stale.
- **Quiet desktop behavior.** Use the compact window, optional tray/menu-bar
  access, conservative refresh intervals, and opt-in deduplicated low-capacity
  notifications.
- **Designed for extension.** Provider adapters feed a normalized domain model,
  keeping collection separate from the desktop shell and UI.

## Who Token Meter is for

- Developers who switch between Codex, Claude Code, and other AI coding agents.
- Privacy-conscious users who prefer local status over cloud dashboards.
- Anyone who wants a small desktop token-usage widget instead of another open
  browser dashboard.
- Teams evaluating honest, provider-specific token visibility without combining
  unlike quotas into one score.
- Contributors building trustworthy, provider-specific usage adapters.

## Codex and Claude Code support

### Codex

Token Meter reads the newest supported `token_count` event in the local Codex
session directory. Depending on what the installed Codex build reports, the app
may show a provider limit percentage and reset time, plan label, current local
session token activity, and latest-turn context-window usage.

These values are displayed according to their source semantics. Token activity
and context-window usage are not presented as subscription quota.

### Claude Code

When `~/.claude/stats-cache.json` exists, Token Meter reads supported aggregate
token counters from it. That local cache does not provide a trustworthy
subscription quota, so the app labels quota as unavailable. Unknown cache
schemas are ignored safely.

A provider failure does not prevent other provider meters from rendering.

Gemini CLI, Cursor, GitHub Copilot CLI, OpenCode, Ollama, and Grok are tracked as
feature-flagged adapter placeholders. They do not expose meters until a trustworthy
documented source exists. See the
[`provider adapter roadmap`](docs/provider-adapter-roadmap.md) for the local-detection
and explicit-integration boundaries.

## Install Token Meter from source

Token Meter currently requires Python 3.10 or later with Tk.

```bash
git clone https://github.com/random00000000/token-meter.git
cd token-meter
python -m pip install -e ".[tray]"
python -m token_meter
```

The app also works as a normal compact window without optional tray
dependencies. The `tray` extra installs Pillow and pystray for system-tray or
menu-bar behavior where the platform supports it.

## Enterprise token visibility demonstrator

The first Enterprise MVP is a separate, synthetic-only local web dashboard. It
does not import from the personal meter, inspect its cache or provider files,
connect to provider APIs, or send telemetry. The personal Token Meter remains a
standalone, no-account application and works independently.

Run the demonstrator:

```bash
token-meter-enterprise
```

Or from the source tree:

```bash
python -m token_meter_enterprise
```

It binds to `127.0.0.1:8765` by default and shows aggregate executive/team
planning views, simulated tenant roles, budget alerts, synthetic cost/ROI
signals, privacy-first onboarding, an admin audit view, inactive provider
connection placeholders, and an executive CSV report.

All displayed organization data is deterministic and synthetic. There are no
external services, live provider integrations, organization enrollment, or
personal-meter contribution endpoints in this MVP. The architecture and future
integration requirements are documented in
[`docs/enterprise-expansion-proposal.md`](docs/enterprise-expansion-proposal.md).
Prototype behavior and production gaps are listed separately in
[`docs/enterprise-pilot-prototype.md`](docs/enterprise-pilot-prototype.md).

## Desktop widget behavior

- The persistent idle widget is a borderless 210×72 live watermark without a title
  bar, resize affordance, taskbar entry, close control, or in-widget settings.
- Click the gauge to expand a compact 360×520 provider detail panel; click again
  or press **Esc** to collapse it.
- Drag the bottom status strip to reposition the widget.
- The tray/menu bar is the control center for Show, Refresh, Settings, and Quit.
- The idle widget sits 16 px from the right and 48 px above the bottom at 70%
  opacity. On Windows it samples that desktop area before appearing and chooses
  a restrained light- or dark-wallpaper palette for legibility without adding a
  panel, window shadow, or backdrop. It is click-through by default, so desktop
  and application input goes to whatever is beneath it.
- Its approximately half-size footprint retains only provider/limit, remaining
  percentage, a two-pixel capacity bar, compact reset/source text, and a tiny
  live/freshness indicator.
- After two comparable quota samples at least five minutes apart, the status
  line shows the observed percentage of that provider-reported limit used per
  hour (for example, `2.3% USED/H`). It displays `RATE LEARNING` before enough
  data exists and clears the rate when the quota resets or samples cannot be
  compared safely.
- The default theme uses a crisp native small-UI sans: Segoe UI on Windows,
  SF Pro Text on macOS, or DejaVu Sans on Linux, with robust platform fallbacks.
  Text is consistently soft white with a minimal one-pixel contrast shadow for
  bright wallpaper readability; it does not add a panel. Metadata stays normal
  weight, with restrained emphasis only on the remaining percentage. No font
  file is downloaded or bundled. OpenLab Console keeps its intentionally
  monospaced console typography.
- On Windows, the idle watermark is a transparent tool window kept immediately
  above Explorer's desktop layer and below normal application windows. It
  remains visibly rendered without requiring a desktop click, while Codex,
  Chrome, and other apps naturally cover it. The position is recalculated from
  Explorer's client area with extra taskbar clearance, and the Z-order is
  repaired as windows change or Explorer restarts. If Explorer discovery is
  unavailable, the foreground visibility gate remains a conservative
  no-overlay fallback. Explicit tray interaction temporarily raises it into a
  movable window.
- Its default renderer follows a modern automotive desktop watermark:
  transparent background, fixed-width provider/reset labels, remaining
  percentage, and one thin horizontal capacity bar. It has no arc, panel, frame,
  decorative lamp, gradient, or surrounding application chrome.
- Settings also offers an **openlab-console** visual mode: an original desktop
  adaptation of the user's OpenLab usage console with an amber frame,
  monospaced operational labels, large remaining value, and horizontal capacity
  bar. It reuses no OpenLab runtime code, Three.js objects, or 3D assets.
- Choose **Interact / Move (30 sec)** in the tray to temporarily restore full
  opacity, pointer input, dragging, and one compact selected-provider detail
  readout. It never opens a provider-card list. Choose Automatic, Codex, or
  Claude Code under **Active provider** in Settings. Automatic prefers a
  connected provider with trustworthy quota data. It automatically returns to
  passive watermark mode; **Return to Watermark** does so immediately.
- macOS and Linux retain the borderless/always-on-top widget and tray fallback;
  click-through and desktop-window detection are disabled where Tk cannot
  guarantee them across window managers. The widget is not topmost, so ordinary
  applications naturally cover it. Wayland compositors may impose additional
  positioning or tray limits.
- Refresh runs manually and on a conservative configurable interval.
- Settings include launch at login, always on top, low-capacity notifications,
  click-through where supported, and refresh interval.
- Launch at login uses the current-user Windows Run key, a macOS LaunchAgent, or
  a Linux XDG autostart entry.
- The packaged Windows app enables launch at login on first run and repairs its
  current-user startup entry on later launches. Users can opt out by clearing
  **Launch at login** in Settings.
- Cached snapshots are written atomically and visibly marked stale until
  refreshed.

## Privacy and trust

All current collection is local. Token Meter inspects only supported aggregate
usage fields. It does not collect prompt text, completions, source files, shell
history, authentication tokens, cookies, or full account identifiers. Telemetry
is off.

Provider output and local files are treated as untrusted input. Adapters validate
supported fields, fail independently, and preserve the collection source and
timestamp. Signed-out, unsupported, stale, rate-limited, offline, and unavailable
states are intended to remain explicit.

## Verify the project

```bash
python -m pip install -e ".[dev]"
ruff check .
mypy
pytest
```

CI runs these checks on Windows, macOS, and Linux with Python 3.10 and 3.12.

## Build a desktop package

Windows PowerShell:

```powershell
./scripts/build.ps1
```

macOS or Linux:

```bash
./scripts/build.sh
```

The scripts build a standalone application with PyInstaller. Production
releases should be code-signed or notarized and tested on each target OS.

## Frequently asked questions

### Is Token Meter a Codex usage tracker?

Token Meter can display supported usage fields found in local Codex session
events, including a provider-reported limit percentage and reset time when those
fields exist. Session token activity and context-window usage are labeled
separately and are not presented as subscription quota.

### Does Token Meter show Claude Code subscription limits?

Not from the currently supported local cache. Token Meter can read supported
aggregate activity counters from Claude Code's local statistics, but it labels
subscription quota as unavailable rather than estimating it.

### Is Token Meter a local desktop widget?

Yes. The personal app runs locally as a compact Windows, macOS, or Linux desktop
widget with tray or menu-bar controls where supported. Platform-specific
window-manager limitations remain documented above.

### Does Token Meter provide enterprise token visibility?

The repository includes a separate enterprise demonstrator for evaluating
aggregate planning views and consent boundaries. Its organization data is
deterministic and synthetic; it is not a live team billing dashboard and does
not collect data from personal Token Meter installations.

### Does Token Meter upload prompts, source code, or credentials?

No. Current collection is local and limited to supported aggregate usage fields.
Token Meter does not collect prompt text, completions, source files, shell
history, authentication tokens, or cookies, and telemetry is off.

## Help build a trustworthy usage meter

Try Token Meter from source, report provider-version gaps, or contribute a
fixture-driven adapter. If a provider cannot expose a reliable usage figure, the
right contribution is an explicit unavailable state—not invented precision.

**[Open an issue](https://github.com/random00000000/token-meter/issues)** to share
feedback or propose provider support.
