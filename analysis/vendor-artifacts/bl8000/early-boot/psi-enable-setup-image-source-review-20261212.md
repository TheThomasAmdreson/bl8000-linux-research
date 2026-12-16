# Factory PSI boot-parameter parser (`setup_psi`) review

## Artifact identity and saved evidence

- Authority: factory Image SHA-256
  `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory KALLSYMS: `setup_psi$5f3b665b42b6b1c9ff56950e58dcdcd8` at
  `0xffffff8009c36600`; body `0xffffff8009c36600..0xffffff8009c36623`.
- Ghidra export `psi-enable-setup-stock-export-20261212.txt` SHA-256
  `9d5eaa2b7e4ebcba419eb70c87d46c6ac6109de6e6725e655e7a05bd1cd8c5a2`.
- Incoming refs `psi-enable-setup-stock-xrefs-20261212.tsv` SHA-256
  `a69a1838eefff67f92a4be02a4415c08d11b3a0f4b89e7cca0f6431fe92ca61e`:
  one direct reference from the CFI entry
  `setup_psi$...cfi_jt` at `0xffffff80092649cc`, plus a data reference at
  `0xffffff8009380330`.
- Factory KALLSYMS lookup `psi-enable-setup-call-targets-20261212.txt`
  resolves the call at `0xffffff8009c36610` to `kstrtobool` at
  `0xffffff800865f768`; it also resolves the CFI entry to the setup handler.
- Factory `psi_enable` data symbol: `0xffffff8009dc18f8`, Image offset
  `0x01d418f8`. The extracted initial bytes are retained in
  `psi-enable-initial-value-stock-20261212.hex`; the first byte is `0x01`.
- The exact factory autoconf header SHA-256 is
  `905b7089cece4bfc477032f9b4a6ad2a1b7413304ba64a8e89027d5ef417d2cb`; it
  defines `CONFIG_PSI` but not `CONFIG_PSI_DEFAULT_DISABLED`.

## Recovered function and branch semantics

Factory pseudocode for `setup_psi` is equivalent to:

```c
bool setup_psi(char *arg)
{
        return kstrtobool(arg, &psi_enable) == 0;
}
```

The raw listing passes incoming `x0` as the string argument and the exact
factory `psi_enable` address in `x1` to `kstrtobool`. It returns true exactly
when that helper returns zero. The active generic `lib/kstrtox.c` API has the
same success convention and stores the parsed boolean on valid input; its
recognized values are documented in the code and corroborated by the earlier
bounded factory/source review of the same helper path in
`usb-role-switch-core-source-closure-20261204.md`.

The factory data byte initializes `psi_enable` to true. Together with the
factory `psi_init()` branch, this means PSI is enabled by default for the
captured config; a valid `psi=` argument can overwrite that boolean, while an
invalid value makes the setup handler return false. This establishes parser
and initial-data behavior, not the boot command line actually supplied by LK.

Available BL8000 4.19 reference source places the equivalent handler at
`kernel/sched/psi.c:150–158`. It has the same `kstrtobool(str, &psi_enable)`
and `return status == 0` logic. Its conditional false default under
`CONFIG_PSI_DEFAULT_DISABLED` is not selected by the factory config. This
reference is corroboration only; the Image, KALLSYMS and exact config above
are the evidence for BL8000 behavior.

## Active-tree disposition and limits

The active reconstruction still has no `kernel/sched/psi.c`, so there is no
active handler body to compare or patch. The missing `PSI` and
`PSI_DEFAULT_DISABLED` Kconfig declarations have now been restored in
`init/Kconfig`, and `CONFIG_PSI=y` has been added to the BL8000 initramfs
defconfig. The factory config header enables PSI, and its absence of
`CONFIG_PSI_DEFAULT_DISABLED` agrees with the observed true initial value.
The available 4.19 reference supplies only the generic Kconfig prompt/help
text; it is not evidence for BL8000 runtime behavior. The `psi.o` Kbuild entry
and actual PSI source remain deferred until the Image-led implementation is
present, so this config edit does not make the active tree build-complete.
The setup table's data reference is retained, but its exact section record was
not decoded in this pass. The LK bootarg value is not established here.

No build, test, config generation, device access, boot or flash was performed.
