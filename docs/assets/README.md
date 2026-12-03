# LUMIXED diagrams

These figures come from the supplied project draw.io document. The original
[lumixed-v1-diagrams.drawio](lumixed-v1-diagrams.drawio) is preserved byte for byte,
including its single page, `01 System Architecture`. Its five separate figure
regions are exported individually so readers can see them at a useful size.

## Ownership and license

The LUMIXED author, IoannouKon, created the editable draw.io document and
confirmed that the diagrams contain no externally sourced graphics requiring
additional attribution. Copyright (c) 2026 IoannouKon. The editable source and
its five PNG and five SVG exports are available under the
[Apache License 2.0](../../LICENSE), including the identical files in
`v1.0.0`. See [licensing and attribution](../licensing.md) for the scope of the
grant. The existing source and exports are preserved byte for byte.

## Figure inventory

| Figure | Exports | Used in |
|---|---|---|
| Rocket/RoCC/TileLink integration | [PNG](lumixed-system.png) · [SVG](lumixed-system.svg) | Main README |
| Banked accelerator and output path | [PNG](lumixed-banked-architecture.png) · [SVG](lumixed-banked-architecture.svg) | Main README |
| Activation-window and weight-buffer reuse | [PNG](lumixed-window-reuse.png) · [SVG](lumixed-window-reuse.svg) | Main README |
| Scheduling and finite-FP product reconstruction | [PNG](lumixed-product-reconstruction.png) · [SVG](lumixed-product-reconstruction.svg) | Architecture guide |
| Dense unscaled datapath | [PNG](lumixed-unscaled-datapath.png) · [SVG](lumixed-unscaled-datapath.svg) | Architecture guide |

PNG is embedded in Markdown to preserve native draw.io HTML/math rendering
across viewers. SVG is supplied for zooming and reuse; its HTML labels require
a compatible viewer. Read the captions in the [main README](../../README.md)
and [architecture guide](../architecture.md) alongside the figures.

## Regenerate the exports

Use Python 3 and the official [draw.io desktop](https://github.com/jgraph/drawio-desktop/releases/tag/v32.8.0)
application. The committed exports use **draw.io 32.8.0**, light theme, a 16-pixel
border, and PNG scale 2. Run from the repository root:

```bash
python3 docs/assets/export_diagrams.py --drawio /path/to/drawio
```

Replace the executable path with the installed application. On a headless Linux
host, the same native renderer can be invoked with:

```bash
python3 docs/assets/export_diagrams.py --drawio /path/to/drawio \
  --extra-arg=--ozone-platform=headless --extra-arg=--disable-gpu
```

The [export script](export_diagrams.py) selects the original cells into temporary
documents without moving their geometry. It checks that all **1,491 figure
cells** are covered exactly once and that parent/edge references remain inside
their panels. It then writes the five PNG/SVG pairs and a new
[diagrams-manifest.json](diagrams-manifest.json) with source/export SHA-256 hashes,
cell selections, renderer version, and presentation adjustments.

The export copies reduce the font size of crowded matrix labels in the
reconstruction figure and clarify “No products yet” as “No partial sums yet”
in the window example. These adjustments are explicit in the script and manifest;
the editable original remains unchanged. To change the drawings themselves,
edit the `.drawio` source and review the panel selections before exporting again.

The export host used Liberation Sans/Serif as metric-compatible fallbacks for
Arial/Times New Roman. Fonts and renderer/platform versions can change rendering
or output hashes. The manifest identifies the committed files; it does not
promise byte-identical output on every host.

## Reading the notation

- Diagram `G` denotes **resident activation positions per bank** (`L` in the
  architecture text). It is distinct from the software's quantization group
  size, which is 32, 64, or 128.
- Product-table `LUT` is SRAM storage, distinct from an FPGA logic-LUT count.
- `B × YS` denotes physical product lanes, not measured sustained throughput.
- The unscaled reduction figure assumes fixed grouping and full-row utilization.
- The finite-FP reconstruction figure omits the separate NaN/Inf flags. Its
  exponent-related shift is decoded, not an unbiased IEEE exponent.
- B3/YS2 in the window example is an explanatory geometry. “Final output” means
  a completed internal sum; DMA writeback waits for the full column sweep.

These are architectural illustrations, not experimental plots or evidence of
timing, power, or resource utilization. Future research plots should identify
their source commit, measurement definition, configuration, and units.
