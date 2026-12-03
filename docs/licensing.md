# LUMIXED V1 licensing and attribution

Copyright (c) 2026 IoannouKon for the original LUMIXED accelerator RTL in
`src/main/scala/`. The project owner grants the terms of
[Apache License 2.0](../LICENSE) for these files, including their byte-identical
copies in `v1.0.0` at `7b4c868c6567bc67ab4b83c76dde5b180e172bfb`. The Scala
subtree has Git object ID `924717eb0a5c1231b4c659c873bdc5b3b45f5e8d` in both
the tag and this licensing branch. The tag's own tree predates the grant
and does not include the license or restored software notices.

The owner confirmed the originality of the accelerator RTL. The copyright
notice uses the owner's project identity `IoannouKon`, as recorded in the
repository, and the 2026 year of the recorded RTL work. This grant is scoped
to the identified RTL. Each external dependency retains its own terms.

| Material | Provenance and disposition |
|---|---|
| `src/main/scala/` | The 13 original Chisel files are covered by the grant above. The review found no vendored copies of the imported libraries in this subtree. |
| Chisel, Rocket Chip, Diplomacy, CDE, and Berkeley HardFloat | Build dependencies supplied by Chipyard and its pinned sources. Retain the dependency licenses, including the Rocket Chip Berkeley and SiFive notices and the Berkeley HardFloat license. See [Chipyard 1.15.0's pins](https://github.com/ucb-bar/chipyard/tree/157dd69e49b9866be2bf8db390ee78bc38cd4438/generators). |
| `software/tests/src/rocc.h` | Matches [Chipyard 1.15.0's test header](https://github.com/ucb-bar/chipyard/blob/157dd69e49b9866be2bf8db390ee78bc38cd4438/tests/rocc.h) apart from the omitted attribution and added assembly memory clobbers. Chipyard credits Schuyler Eldridge and Boston University. The attribution is restored beside the code on this branch. See the [Boston University terms](../LICENSES/rocket-rocc-examples-Boston-University.txt) and [Regents terms](../LICENSES/chipyard-Regents.txt), copied from [rocket-rocc-examples](https://github.com/seldridge/rocket-rocc-examples/blob/e5074735817984b73a01f4f27ac2acb6cb88146a/LICENSE) and [Chipyard](https://github.com/ucb-bar/chipyard/blob/157dd69e49b9866be2bf8db390ee78bc38cd4438/LICENSE). |
| Other software, scripts, and model | The test API, harness, vectors, historical Qwen tools, verification scripts, and cycle model are outside the RTL grant. The small test's `compiler.h` is present in the [earliest LUMAX source import](https://github.com/IoannouKon/LUMAX/blob/97b142ad6197301e98257962e9c25ff2dcf11309/Mat_Mul_Reuse_Data/software/tests/src/compiler.h) with no notice. Earlier origin or permission to redistribute that header remains unverified. |
| Documentation and figures | The five diagram pairs derive from a supplied draw.io project. The [asset inventory and export manifest](assets/README.md) identify that source and the renderer. The owner confirmation covers RTL, so separate authorship and reuse permission for these assets and other non-RTL content remain outside this grant. The linked [NTUA thesis](https://dspace.lib.ntua.gr/xmlui/handle/123456789/63885) has its own repository terms. |
| Datasets and verification records | The model's two retained calibration CSVs have [source and hash provenance](../Performance_Model/data/provenance.json). The V1 evidence archive contains synthetic operands, outputs, retirement records, and logs. Historical Qwen capture inputs are external to the tag. Publication does not apply the RTL license to data, reports, or third-party model material. |
| Historical branches and archives | The standalone `main` and research history contain separately maintained material, including Gemmini comparison code with the Regents license and archived IBM `xcustom.h` copies with Apache-2.0 notices. Those files are outside the frozen V1 tree and retain their existing terms. |

Before submitting the exact frozen pin upstream, confirm the provenance or
redistribution permission for `compiler.h` and other in-scope non-RTL material,
including the supplied figures. Also confirm with Chipyard maintainers how they
want to receive the applicable notices for the immutable gitlink. The later
license and attribution commit supplies the identified terms at a separate
revision. It leaves the original tag and its contents intact.
