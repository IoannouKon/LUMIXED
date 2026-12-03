# LUMIXED V1 licensing and attribution

Copyright (c) 2026 IoannouKon for the original LUMIXED accelerator RTL in
`src/main/scala/`, the original editable
[draw.io document](assets/lumixed-v1-diagrams.drawio), and the five SVG and
five PNG exports identified in the [diagram inventory](assets/README.md).
The project owner grants the terms of [Apache License 2.0](../LICENSE) for
these works, including the byte-identical copies in `v1.0.0` at
`7b4c868c6567bc67ab4b83c76dde5b180e172bfb`. The tag's tree predates the
grant and omits the later license and restored software notices.

The owner confirmed that the 13 RTL files and all supplied diagrams are
original work and that the diagrams contain no external graphics requiring
attribution. The copyright notice uses the owner's project identity
`IoannouKon` and the 2026 year of the recorded work.

| Material | Provenance and disposition |
|---|---|
| `src/main/scala/` | The 13 original Chisel files are covered by the grant above. The review found no vendored copies of the imported libraries in this subtree. |
| Chisel, Rocket Chip, Diplomacy, CDE, and Berkeley HardFloat | Build dependencies supplied by Chipyard and its pinned sources. Retain the dependency licenses, including the Rocket Chip Berkeley and SiFive notices and the Berkeley HardFloat license. See [Chipyard 1.15.0's pins](https://github.com/ucb-bar/chipyard/tree/157dd69e49b9866be2bf8db390ee78bc38cd4438/generators). |
| `software/tests/src/rocc.h` | Matches [Chipyard 1.15.0's test header](https://github.com/ucb-bar/chipyard/blob/157dd69e49b9866be2bf8db390ee78bc38cd4438/tests/rocc.h) apart from the omitted attribution and added assembly memory clobbers. Chipyard credits Schuyler Eldridge and Boston University. The attribution is restored beside the code on this branch. See the [Boston University terms](../LICENSES/rocket-rocc-examples-Boston-University.txt) and [Regents terms](../LICENSES/chipyard-Regents.txt), copied from [rocket-rocc-examples](https://github.com/seldridge/rocket-rocc-examples/blob/e5074735817984b73a01f4f27ac2acb6cb88146a/LICENSE) and [Chipyard](https://github.com/ucb-bar/chipyard/blob/157dd69e49b9866be2bf8db390ee78bc38cd4438/LICENSE). |
| Other software, scripts, and model | The test API, harness, vectors, historical Qwen tools, verification scripts, and cycle model are outside this grant. See the compiler header findings below. |
| Documentation and figures | The owner-created diagrams listed above are covered. The [asset inventory and export manifest](assets/README.md) identify the source and renderer. The linked [NTUA thesis](https://dspace.lib.ntua.gr/xmlui/handle/123456789/63885) and other documentation are outside this grant. |
| Datasets and verification records | The model's two retained calibration CSVs have [source and hash provenance](../Performance_Model/data/provenance.json). The V1 evidence archive contains synthetic operands, outputs, retirement records, and logs. Historical Qwen capture inputs are external to the tag. Publication does not apply the RTL license to data, reports, or third-party model material. |
| Historical branches and archives | The standalone `main` and research history contain separately maintained material, including Gemmini comparison code with the Regents license and archived IBM `xcustom.h` copies with Apache-2.0 notices. Those files are outside the frozen V1 tree and retain their existing terms. |

## Compiler header

In the local LUMAX history, the notice-free `compiler.h` first appears in
commit `97b142ad6197301e98257962e9c25ff2dcf11309`, under
`Mat_Mul_Reuse_Data/software/tests/src/`. The identical blob entered LUMIXED
in [the initial import](https://github.com/IoannouKon/LUMIXED/blob/5371f5b0ba1c20435fdfa7d0a881e3153f503889/software/tests/src/compiler.h).
The copies in the relevant tracked source trees and LUMAX snapshots examined
share the same blob. The Chipyard libgloss header with the same filename has
different contents. Identifier and source searches did not establish the
bundled file's earlier origin or redistribution terms.

The active bare-metal test used none of the header's macros. Its generated
vectors specify alignment directly. This branch removes the unused include
and file, so an equivalent header is unnecessary. The archived Qwen runner
expects the matching historical source layout, including the header. The
Chipyard integration still selects the frozen tag, which contains that file.

## Redistribution of the frozen pin

Carry the applicable Apache and BSD texts and attribution with a distribution
that includes covered RTL, figures, or the RoCC test header. A download of
the frozen tag alone omits these later notices. The Chipyard integration
provides accompanying copies for the frozen pin. Maintainers should confirm
that their intended source and binary packaging carries the notices and
covers the separately granted works. The provenance or redistribution
permission for `compiler.h` and any other in-scope, uncleared non-RTL files
in the frozen tree still requires review.
