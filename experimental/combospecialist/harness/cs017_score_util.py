"""Mean and date-clustered t of a list of (date, value)."""
import collections, math
def ct(v):
    n = len(v)
    if n < 3: return 0, 0, n
    m = sum(x for _, x in v) / n; g = collections.defaultdict(float)
    for d, x in v: g[d] += x - m
    G = len(g); se = math.sqrt(sum(x * x for x in g.values()) * G / (G - 1)) / n
    return m, m / se if se else 0, n
