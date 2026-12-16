# Blackview BL8000 Linux port — session contexts and research

Project session summaries, dated analysis, technical diagnostic notes and reconstruction scripts. `SESSION_CONTEXT.md` is the accumulated project context from prior sessions; it contains historical decisions and corrections, not a claim that every earlier conclusion remains current.

Related repositories (under the same GitHub account):
- [bl8000-linux-kernel](https://github.com/TheThomasAmdreson/bl8000-linux-kernel) — reconstructed Linux 4.19.191 source and Git history.
- [bl8000-stock-kernel](https://github.com/TheThomasAmdreson/bl8000-stock-kernel) — factory Image, extracted artifacts, disassembly, pseudocode and saved Ghidra project archive.

Original paths under `analysis/` and `diagnostics/` are retained. Binary artifacts and generated disassembly referenced by these notes live at the same relative paths in `bl8000-stock-kernel`. Markdown reports from `analysis/vendor-artifacts/` live here. `PROJECT_README.md` preserves the previous project overview. `MANIFEST.json` records copied-file hashes and origins.

Reconstruction is incomplete. Static evidence, comparator source and deliberate safety adaptations are distinguished in the individual reports. Kernel build and device validation were intentionally paused by the project owner. No bootability or full binary equivalence claim is made.

Excluded from this public research snapshot: Android system partition images, raw phone storage dumps, screenshots, unrestricted runtime logs, caches, tool credentials and unrelated account session logs. Original local files are preserved.

Rights: this is an archive of project research and third-party technical evidence. Existing source notices remain applicable; no blanket license or ownership claim is made over factory/vendor material.
