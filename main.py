"""Exact 0/1 knapsack solver, built for speed.

Reads the single batch file in /input and writes one optimal value per
case to the matching file in /output.  Per case it picks the cheapest
exact method for that case's shape:

- every usable item fits        -> sum of values
- few distinct values, small
  total value                    -> grouped DP over values (convex
                                    prefix costs, divide-and-conquer
                                    monotone optimisation)
- at most 30 items, huge
  capacity and values            -> meet in the middle: Pareto-pruned
                                    subset frontiers of each half,
                                    combined by binary search (with a
                                    plain subset enumeration fallback
                                    if a half frontier grows too big)
- otherwise                      -> Pareto frontier of nondominated
                                    (weight, value) states, aborting to
                                    a capacity/value DP if the frontier
                                    grows past the point where the DP
                                    would have been cheaper

Deterministic, standard library only.
"""

from bisect import bisect_right
from os import listdir


def frontier_states(W, items, limit):
    """Nondominated (weights, values) lists, both ascending.

    Returns None if the frontier exceeds `limit` states.
    """
    ws = [0]
    vs = [0]
    for w, v in items:
        sws = []
        svs = []
        for a, b in zip(ws, vs):
            na = a + w
            if na <= W:
                sws.append(na)
                svs.append(b + v)
        nws = []
        nvs = []
        best = -1
        i = j = 0
        n1 = len(ws)
        n2 = len(sws)
        while i < n1 or j < n2:
            if j >= n2 or (i < n1 and ws[i] < sws[j]):
                a, b = ws[i], vs[i]
                i += 1
            elif i >= n1 or sws[j] < ws[i]:
                a, b = sws[j], svs[j]
                j += 1
            else:
                if vs[i] >= svs[j]:
                    a, b = ws[i], vs[i]
                else:
                    a, b = sws[j], svs[j]
                i += 1
                j += 1
            if b > best:
                nws.append(a)
                nvs.append(b)
                best = b
        if len(nws) > limit:
            return None
        ws, vs = nws, nvs
    return ws, vs


def capacity_dp(W, items):
    dp = [0] * (W + 1)
    for w, v in items:
        dp[w:] = [a if a >= b + v else b + v
                  for a, b in zip(dp[w:], dp[:W + 1 - w])]
    return dp[W]


def value_dp(W, items, total_v):
    inf = W + 1
    dp = [0] + [inf] * total_v
    for w, v in items:
        dp[v:] = [a if a <= b + w else b + w
                  for a, b in zip(dp[v:], dp[:total_v + 1 - v])]
    for v in range(total_v, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def grouped_value_dp(W, items, total_v):
    """DP over values grouping equal values.

    Taking k items of one value costs the sum of the k smallest weights
    of that group; those prefix sums are convex (increments sorted), so
    each group's min-plus convolution has a monotone argmin and the
    divide-and-conquer optimisation applies.
    """
    groups = {}
    for w, v in items:
        groups.setdefault(v, []).append(w)
    inf = W + 1
    dp = [0] + [inf] * total_v
    cur_max = 0
    for v, weights in groups.items():
        weights.sort()
        prefix = [0]
        for w in weights:
            prefix.append(prefix[-1] + w)
        m = len(weights)
        limit = min(total_v, cur_max + v * m)
        new = [inf] * (total_v + 1)
        for r in range(v):
            jmax = (limit - r) // v
            if jmax < 0:
                continue
            a = [dp[r + j * v] if r + j * v <= cur_max else inf
                 for j in range(jmax + 1)]
            b = [inf] * (jmax + 1)
            stack = [(0, jmax, 0, jmax)]
            while stack:
                lo, hi, ilo, ihi = stack.pop()
                if lo > hi:
                    continue
                mid = (lo + hi) // 2
                best = None
                besti = ilo
                start = ilo if ilo > mid - m else mid - m
                end = ihi if ihi < mid else mid
                for i in range(start, end + 1):
                    cand = a[i] + prefix[mid - i]
                    if best is None or cand < best:
                        best = cand
                        besti = i
                b[mid] = best if best < inf else inf
                stack.append((lo, mid - 1, ilo, besti))
                stack.append((mid + 1, hi, besti, ihi))
            for j in range(jmax + 1):
                t = r + j * v
                if b[j] < new[t]:
                    new[t] = b[j]
        dp = new
        cur_max = limit
    for v in range(total_v, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def meet_in_middle(W, items):
    half = len(items) // 2
    left = frontier_states(W, items[:half], 12000)
    right = frontier_states(W, items[half:], 12000)
    if left is not None and right is not None:
        lws, lvs = left
        rws, rvs = right
        return max(v + rvs[bisect_right(rws, W - w) - 1]
                   for w, v in zip(lws, lvs))
    # A half frontier grew too big: plain subset enumeration, encoding
    # each subset as one integer w * BIG + v (BIG above any total value).
    big = 1 << 45
    def subsets(part):
        subs = [0]
        for w, v in part:
            delta = w * big + v
            lim = (W - w + 1) * big
            subs += [s + delta for s in subs if s < lim]
        return subs
    left_subs = subsets(items[:half])
    right_subs = subsets(items[half:])
    right_subs.sort()
    rws = []
    rvs = []
    best = -1
    for s in right_subs:
        v = s % big
        if v > best:
            rws.append(s // big)
            rvs.append(v)
            best = v
    return max((s % big) + rvs[bisect_right(rws, W - s // big) - 1]
               for s in left_subs)


def solve_case(W, weights, values):
    if weights and max(weights) <= W and sum(weights) <= W:
        return sum(values)
    items = [(w, v) for w, v in zip(weights, values) if w <= W and v]
    if not items:
        return 0
    sum_w = 0
    sum_v = 0
    for w, v in items:
        sum_w += w
        sum_v += v
    if sum_w <= W:
        return sum_v
    n = len(items)
    # Many items sharing a small capacity: per weight only the
    # floor(W / w) most valuable copies can ever be taken.
    if W <= 5000 and n > 4 * W and n > 400:
        groups = {}
        for w, v in items:
            groups.setdefault(w, []).append(v)
        items = []
        for w, vs in groups.items():
            k = W // w
            if len(vs) > k:
                vs.sort(reverse=True)
                vs = vs[:k]
            items.extend((w, v) for v in vs)
        n = len(items)
        sum_w = sum(w for w, v in items)
        sum_v = sum(v for w, v in items)
        if sum_w <= W:
            return sum_v
    # Few distinct values and a small total value: grouped value DP.
    if n >= 40 and sum_v <= 4000:
        distinct = len({v for w, v in items})
        if distinct <= 16:
            return grouped_value_dp(W, items, sum_v)
    cap_cells = n * (W if W < sum_w else sum_w)
    val_cells = n * sum_v
    if n <= 30:
        if cap_cells <= 30000 and cap_cells <= val_cells:
            return capacity_dp(W if W < sum_w else sum_w, items)
        if val_cells <= 30000:
            return value_dp(W, items, sum_v)
        return meet_in_middle(W, items)
    # General case: Pareto frontier, most valuable items first (keeps
    # the frontier small), with an abort to a DP if it grows too big.
    items.sort(key=lambda item: -item[1])
    limit = 1 << 30
    if cap_cells <= 3000000:
        limit = max(400, W // 3)
    if val_cells <= 3000000:
        limit = min(limit, max(400, sum_v // 3))
    states = frontier_states(W, items, limit)
    if states is not None:
        return states[1][-1]
    if cap_cells <= val_cells:
        return capacity_dp(W if W < sum_w else sum_w, items)
    return value_dp(W, items, sum_v)


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    ints = list(map(int, data.split()))
    answers = []
    pos = 1
    for _ in range(ints[0]):
        n, W = ints[pos], ints[pos + 1]
        pos += 2
        weights = ints[pos:pos + 2 * n:2]
        values = ints[pos + 1:pos + 2 * n:2]
        pos += 2 * n
        answers.append(str(solve_case(W, weights, values)))
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open("/output/" + out_name, "w") as f:
        f.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
