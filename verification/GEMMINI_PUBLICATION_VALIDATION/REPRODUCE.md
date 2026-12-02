# Reproduce or audit the publication run

This evidence belongs to `IoannouKon/LUMIXED`, branch
`research/gemmini-publication-validation`. Frozen production source is
`13c701bce0dc2e45fd0dba9877b65ab35b2beae8`. Research evidence commits may advance
the branch; preparation checks that production `src/` and `Gemmini_Edited/`
remain unchanged from that revision. No production source change is needed.

## Existing isolated Cheetara workspace

```bash
cd /var/tmp/lumixed-jsa-finalization-20261201/lumixed/verification/GEMMINI_PUBLICATION_VALIDATION
bash run_all.sh status
bash run_all.sh resume
# Audit/package only; runs no simulator:
bash run_all.sh finalize
```

`resume` keeps validated successful cases. It does not silently rerun a completed
matrix. If source/model/input keys change, the runner preserves old attempts and
executes affected cases. A genuinely fresh experiment must use a separate run
root and must not overwrite this evidence. The archived completed results are
not a request to start another experiment.

The primary matrix is four configurations × five R=4 shapes, W8 only. Independent
smoke gates precede it. `run_sweep.py` builds sequentially with two make workers,
then runs at most two single-threaded simulators on the recorded two-core mask.
Each case has persistent logs, commands, firmware/input/output hashes, reference
payloads and a successful/failed completion record. There is no Vivado command.

## Inputs and software runtime

The standalone archive omits the firmware ELFs. The completed run restored them
from the original Chipyard evidence, verified their hashes against the standalone
archive, and checked their embedded `inputs`/`weights` ELF symbols. Full firmware
and the self-contained HTIF soft-float runtime are preserved in the separate raw
archive. No relinking, different random seed, ABI conversion or CPU GEMM emulation
was introduced. Both DMA-ID settings of an array use identical firmware bytes.

`operand_manifest.json` proves identity with the pinned ID8/ID16 rounded LUMIXED
W8 datasets; only the weight-memory transpose differs. All primary simulations
are fresh. Historical cycle values were not used as new measurements.

## Dependencies and rebuilding elsewhere

The private Chipyard clone is based on `c1d7d78e43f8d46fd08f0ad29afcbe26eb1ca2f9`.
Gemmini is upstream `8c3f9923a44a2fe2c7930587be297d6d4f8c09ca` with the 16 archived
Scala modifications from frozen `Gemmini_Edited/`. `PublicationGemminiConfigs.scala`
contains the four evaluated selectors. The dependency manifest and build command
records under `manifests/` identify every compiled source and consumed JAR.

The scripts default to Cheetara paths and the existing read-only tool environment
`/home/kioannou/chipyard_1.13.0/.conda-env`. Another host must restore the recorded
tools, initialized Chipyard submodules, exact cached JARs and checksummed firmware,
and adapt the path constants in `prepare.py` before a new experiment. Use the
`ROOT`, `CY`, `L`, `E`, `RAW` and `CACHE` layout specified there. Do not copy this
server's original dirty worktree or apply the Gemmini patch to it again.

The base JAR SHA is `03bb18256b54623db41fb1636de6d4ab73c5337bb4ccbd019ea5bbfc133cdb4a`,
verified against archived ID8 PPA provenance. It differs from the publication
LUMIXED dependency JAR SHA. All relevant Gemmini/frozen LUMIXED classes were
recompiled. The host GCC is 13.2 rather than the publication manifest's 15.3.
These are disclosed qualifications, not an assertion of identical binary
dependencies. Do not replace an unavailable artifact silently.

## Raw evidence and checksums

`raw_archive.json` identifies the locally retained tarball, its size and SHA256.
`raw_evidence_sha256.json` lists individual files. It contains original simulator
logs, ELFs, operand/output payloads, verification records and local RTL exports.
Compiled simulators/JARs are kept in the separate local cache and excluded from
Git. The compact publication commit contains scripts, numerical/cycle tables,
plots, configuration/dependency manifests, structural PPA comparisons and review.

`review_publication.py` recomputes all numerical references from operands, checks
raw counter sums and source/model hashes, and validates the ID8 reachable RTL
closures including SRAM definitions. It is a software audit; it launches no
simulation, synthesis, placement or routing. PPA compatibility is structural,
not a claim of formal equivalence, timing closure or matching power boundaries.
