# OpenLab usage-console theme provenance

The optional `openlab-console` visual mode was informed by the user's local
OpenLab project at `C:\Users\javie\OneDrive\Documents\OpenLab`.

## Relevant OpenLab sources

- `src/render/LabRenderer.ts`, `makeScreen()` around lines 759–809: paints the
  Three.js `CanvasTexture` usage layout. It uses a dark navy screen, amber border
  and text, a large remaining value, a horizontal capacity bar, operational
  lines, and an optional 14-day sparkline.
- `src/render/LabRenderer.ts`, `accountUsageLines()` around lines 1066–1099:
  formats plan, freshness, remaining/used percentage, window/reset, rate, daily,
  lifetime, and account-scope text.
- `src/ui/Hud.ts`, `monitorInspector()` around lines 639–654: provides the
  separate accessible DOM inspector for the in-world monitor.
- `assets/scifi_task_monitor/`: contains a generic 3D monitor shell and preview.
  It is not required by the usage display and was not copied.

## Reuse decision

OpenLab is a private npm package and, at inspection time, its repository had no
commits and no `LICENSE`, `COPYING`, or `NOTICE` file. Even though both local
projects are controlled by the same user, copying source or assets into Token
Meter's MIT repository would leave redistribution provenance ambiguous.

Token Meter therefore does not copy OpenLab TypeScript, CSS, textures, models,
fonts, screenshots, or application logic. The `openlab-console` mode is an
original Tk canvas renderer that implements the requested visual vocabulary
against Token Meter's existing normalized `UsageMeter` data. Provider
collection, quota honesty, click-through behavior, tray control, and the
personal watermark theme remain unchanged.

OpenLab loads Manrope 500/650/750 and DM Mono 400/500 from Google Fonts at
runtime; it bundles no font files. Manrope is licensed under SIL Open Font
License 1.1. Token Meter's default theme prefers a system-installed Manrope but
does not download or redistribute the font. It falls back to Segoe UI, SF Pro
Text, DejaVu Sans, and other native sans faces. The optional console retains a
local monospace fallback rather than copying DM Mono.

If OpenLab later receives an explicit compatible license, shared visual tokens
could be extracted into a small documented palette package. The Three.js screen
renderer itself should still remain separate because it depends on WebGL canvas
textures, live OpenLab domain state, and a 3D scene lifecycle that do not belong
in this desktop utility.
