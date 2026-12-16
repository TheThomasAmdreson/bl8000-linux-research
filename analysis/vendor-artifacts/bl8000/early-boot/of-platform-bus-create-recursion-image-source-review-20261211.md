# Factory OF platform bus recursion: active-source correction

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
`of_platform_bus_create` entry: VA `0xffffff8008e72dcc`, Image offset
`0x00df2dcc`.  
Raw bounded listing:
`of-platform-bus-create-stock-disassembly-20261211.s`, SHA-256
`078f9265bd838ba032a1656144a7d03e9d685de48390b44638b63019c8426108`.  
Active source after the related bus-probe/populate corrections:
`drivers/of/platform.c`, SHA-256
`0f4db87ab09daa894b00cddb4e873f3ab747e64071a5c2a2cab41346f6e8eeb6`.

## Recursive-child result handling

The factory body calls itself for a child at VA `0xffffff8008e73130` (Image
offset `0x00df3130`). Immediately afterward it sets up and calls
`of_get_next_child` at `0xffffff8008e73134..0x...e7313c`, saves that next-child
pointer, and branches on the pointer to continue the loop. There is no test of
the recursive call's return value and no early child-reference release/break
for a recursive error at this edge.

The active reconstruction previously assigned the recursive result to `rc`,
put the current child, and broke the loop on nonzero. That meant one failed
nested child prevented later siblings from being populated, unlike the
factory traversal. The active loop now ignores the recursive result and
continues iteration, matching the observed branch flow. The `int` helper
signature remains; its return value is unused by the exact `of_platform_probe`
and `of_platform_populate` wrappers, which also ignore helper results after
the companion corrections documented in
`of-platform-bus-probe-review-20261202.md` and
`of-platform-populate-active-source-image-review-20261211.md`.

## Scope

This closes the recursive-child error-propagation edge only. The raw body also
contains inlined device allocation, auxdata, compatible matching, supplier
link and resource logic; those are not declared closed by this report. Exact
#103 final-FDT contents and runtime child-probe success remain unknown. No
build, test, config generation, phone operation, boot, or flash was performed.
