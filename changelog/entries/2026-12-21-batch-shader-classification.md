### Compare shader output channels in batches

[The shader reader](../../tools/viewer/shader_slice.py) compares up to 32 channels against
the candidate values and their negatives together. The first matching candidate still wins.
The comparison keeps the same sample tolerance and excludes unknown outputs and negative zero.

[Shader checks](../../tools/viewer/tests/test_shader_slice.py) covered ties, signs, partial writes,
gaps, unknown instructions, NaNs and tolerance boundaries. Sixteen offline tests passed.
Ten require an installed shader cache. In a synthetic comparison of 100 sets of 24 channels
against 21 candidates with six samples each, every answer matched. The comparison alone took
18 ms instead of 2.18 s (median of three runs). Whole exports include other work.

Agents still use `mapmaker prepare <map>`. The scene format, cache keys, command and
installed instructions are unchanged.
