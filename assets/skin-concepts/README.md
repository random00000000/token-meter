# Token Meter skin concepts

These three `1536 × 1024` PNGs are visual-direction references, not finished
application chrome. They deliberately contain no provider names, values, reset
times, or product branding; the app should render all live information as native
UI above the artwork.

## Concepts

- `rugged-industrial-fuel-console-v1.png` — tactile powder-coated console,
  warm amber gauge markings, deep recessed meter bays. Best for the most
  physical, automotive look.
- `clean-aerospace-cluster-v1.png` — precise navy avionics panel with cyan
  illumination and the largest calm overlay fields. Best accessibility baseline.
- `compact-retro-terminal-v1.png` — phosphor-green CRT/terminal treatment with
  pixel rails and compact hardware controls. Best for a dense but restrained
  enthusiast theme.

## Integration guidance

- Treat each PNG as a theme reference or decorative background layer; recreate
  structural panels, borders, meter fills, buttons, and focus states with native
  UI primitives so scaling and accessibility remain reliable.
- Use the central dark field in each of the three rows for provider name,
  connection/freshness status, provider-reported meters, values, and reset time.
  Keep text and fills inside a roughly 8% inset from the field edge.
- Preserve source semantics: do not bake values into the skin, and do not force
  providers into a shared synthetic scale.
- Add a translucent dark scrim behind live text if contrast falls below WCAG AA.
  Never rely on amber, cyan, or green alone; pair threshold color with text and
  an icon/state label.
- At compact popover sizes, crop or use the artwork as a nine-slice frame rather
  than shrinking its fine marks. Support reduced motion by keeping illumination
  static.
- Store the selected look as a stable theme id such as `industrial`,
  `aerospace`, or `terminal`; the same normalized provider rows should render
  through every theme.

## Generation

Generated with the built-in ImageGen tool in `ui-mockup` mode. Shared constraints
across all prompts: straight-on landscape panel; three stacked provider rows;
large empty live-data zones; no words, numbers, logos, trademarks, fake values,
watermarks, perspective distortion, or dense pseudo-text.

Concept-specific prompt direction:

- Industrial: rugged automotive/heavy-equipment fuel console; graphite
  powder-coated steel, screws, rubber gaskets, analog arc ticks, warm amber and
  minimal warning red; two blank action plates.
- Aerospace: clean modern civilian instrument cluster; midnight anodized
  aluminum, anti-glare glass, cyan/ice-white marks, restrained amber caution;
  three deep-blue empty fields and a narrow blank command rail.
- Terminal: compact late-1970s/early-1980s monochrome terminal meter; molded ABS,
  smoked glass, subtle scanlines, phosphor green and tiny amber accents; three
  sparse CRT fields and two blank keycaps.
