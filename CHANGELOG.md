# Changelog

## Unreleased — diagrams and README guides

- Use the supplied draw.io diagrams in the main README and a new architecture
  walkthrough; preserve the original editable source and provide PNG/SVG exports.
- Record figure selections, export settings, presentation adjustments, and hashes
  so the documentation figures can be regenerated with the official draw.io CLI.
- Explain product reuse, precision-dependent residency, accumulation contracts,
  scaling, and the distinction between physical lanes and measured throughput.
- Improve software and performance-model READMEs with current commands, buffer
  layouts, counter definitions, calibration scope, and pinned evidence links.
- Leave RTL, software behavior, model coefficients, and experimental evidence
  unchanged. No new Verilator or Vivado runs are part of this documentation step.

## Unreleased — V1 repository organization

- Organize `v1-process` from validated release candidate
  [`a25e23bb76bc3401ea988ce49b943d720829cb90`](https://github.com/IoannouKon/LUMIXED/commit/a25e23bb76bc3401ea988ce49b943d720829cb90).
- Keep production Scala sources, the software API, and release measurements
  unchanged. Add concise documentation and a commit-pinned research index.
- Remove the older Gemmini comparison port and large historical campaign folders
  from this working tree; retain them in Git history and on the research branches.
- Retain byte-identical compact CSV inputs beside the performance model and
  release PPA audit, and update their lookup paths.
- Label the old captured-Qwen runner as historical. Keep the current performance
  model; promotion of the later research estimator remains a separate change.
- Add ignore rules for local generated files. No new Verilator or Vivado runs,
  research merge, or V1 tag are part of this organization step.

## Validated release candidate

- [`61679f0`](https://github.com/IoannouKon/LUMIXED/commit/61679f0e236259ff03b89e2d348c2ef3b83329bd):
  reject an unsupported activation configuration explicitly; retain signed W2
  weights. Record twelve passing GEMMs and supported-RTL equivalence.
- [`a25e23b`](https://github.com/IoannouKon/LUMIXED/commit/a25e23bb76bc3401ea988ce49b943d720829cb90):
  finalize evidence from clean committed checkouts and document prepared-host
  dependencies, without new simulations or implementations.
