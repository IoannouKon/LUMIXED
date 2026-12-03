# LUMIXED V1 licensing and attribution

Copyright (c) 2026 IoannouKon. The owner licenses the original LUMIXED works
listed below under [Apache License 2.0](../LICENSE), including their
byte-identical copies at the frozen `v1.0.0` tag
(`7b4c868c6567bc67ab4b83c76dde5b180e172bfb`). That tag predates this
license and the restored third-party notices.

| Material | Provenance and disposition |
|---|---|
| `src/main/scala/` | The 13 original Chisel files are covered by the grant above. The review found no vendored copies of the imported libraries in this subtree. |
| Chisel, Rocket Chip, Diplomacy, CDE, and Berkeley HardFloat | Build dependencies supplied by Chipyard and its pinned sources. Retain the dependency licenses, including the Rocket Chip Berkeley and SiFive notices and the Berkeley HardFloat license. See [Chipyard 1.15.0's pins](https://github.com/ucb-bar/chipyard/tree/157dd69e49b9866be2bf8db390ee78bc38cd4438/generators). |
| `software/tests/src/rocc.h` | Matches [Chipyard 1.15.0's test header](https://github.com/ucb-bar/chipyard/blob/157dd69e49b9866be2bf8db390ee78bc38cd4438/tests/rocc.h) apart from the omitted attribution and added assembly memory clobbers. Chipyard credits Schuyler Eldridge and Boston University. The attribution is restored beside the code on this branch. See the [Boston University terms](../LICENSES/rocket-rocc-examples-Boston-University.txt) and [Regents terms](../LICENSES/chipyard-Regents.txt), copied from [rocket-rocc-examples](https://github.com/seldridge/rocket-rocc-examples/blob/e5074735817984b73a01f4f27ac2acb6cb88146a/LICENSE) and [Chipyard](https://github.com/ucb-bar/chipyard/blob/157dd69e49b9866be2bf8db390ee78bc38cd4438/LICENSE). |
| Original test software | The owner-confirmed API headers, test harness, vector generator, and build and run scripts in [`software/tests/src/`](../software/tests/src/) are covered. The separate `rocc.h` terms above still apply. |
| Original Qwen tools | The owner-confirmed historical scripts and C harness are covered. The [Qwen evidence directory](../software/QWEN_VERIFY/) documents which tools ship in this patch. |
| Original model and release validation | [`Performance_Model/Model.py`](../Performance_Model/Model.py) and the owner-confirmed scripts and source files in [`verification/V1_RELEASE_VALIDATION/`](../verification/V1_RELEASE_VALIDATION/) are covered. This grant applies to the source files, including AI-assisted contributions confirmed by the owner. |
| Documentation and figures | The owner-created diagrams listed above are covered. The [asset inventory and export manifest](assets/README.md) identify the source and renderer. The linked [NTUA thesis](https://dspace.lib.ntua.gr/xmlui/handle/123456789/63885) and other documentation are outside this grant. |
| Datasets and verification records | The model's two retained calibration CSVs have [source and hash provenance](../Performance_Model/data/provenance.json). The V1 evidence archive contains synthetic operands, outputs, retirement records, and logs. Historical Qwen capture inputs are external to the tag. Generated evidence and calibration inputs are identified by their provenance. The source grant does not assert ownership of third-party tools, data, or model material. Raw AMD/Xilinx timing reports remain in the historical archive. The patch carries their recorded metrics and hashes. |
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
vectors specify alignment directly. This release omits the unused include
and file. The obsolete Qwen runner and its dependent entry points also
stay out of the release because they require the old C adapter and source
layout. Saved summaries and the independent summarizer remain available.

## Distribution

Carry the root Apache license and the applicable BSD texts and attribution
when distributing covered files or binaries. The patch includes those
notices alongside the source. Recipients of the frozen `v1.0.0` source need
the applicable terms from the separate licensing record.
