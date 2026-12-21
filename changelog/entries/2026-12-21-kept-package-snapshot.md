### Keep a decoded map under the digest of its own bytes

[The decoder](../../tools/upk/decomp.py) reads once when keeping a package for another Build.
It can check the expected input before decoding or using a cache. A versioned key retires older
disk hints, and interrupted publication cleans up its temporary file. This fixes
[F-1032](../../research/findings-register.md#toolchain) and removes KB-222 from the
[known bugs](../../KNOWN-BUGS.md).

The [new tests](../../tools/upk/tests/test_kept_package.py) swap two equal-length files during
decoding and cover raw packages, old hints, failed writes and retries. The selected package
writer and bake cache checks passed, as did the repository suite. The writer's independent
verification stays in place. Agents use the same Build cache through the existing commands.
No interface or discovery changes. No game run.
