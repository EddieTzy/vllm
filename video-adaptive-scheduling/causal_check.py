"""Integer inversion check for the proposed full-causal prefill budget."""

from math import isqrt
from random import Random

r = Random(6248)
for _ in range(100000):
    p = r.randint(0, 262144)
    b = r.randint(1, 32768)
    remain = r.randint(0, b * (b + 1))
    w = 2 * p + 1
    n = (isqrt(w * w + 4 * remain) - w) // 2
    assert n * (w + n) <= remain < (n + 1) * (w + n + 1)
print("100000 integer causal-cap checks passed")
