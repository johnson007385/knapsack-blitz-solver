# Knapsack Blitz Solver

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/johnson007385/knapsack-blitz-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/johnson007385/knapsack-blitz-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in Python 3.13 (standard library only),
entered in make.fun's "0/1 Knapsack Blitz: Fastest Solver Wins" bounty
($2 in USDC, escrowed, no entry fee). It reads the batch of cases from
the single file in `/input` and writes one optimal value per case to
the matching file in `/output`.

## Run it

```sh
python3 main.py
```

## How it works

Every case meets one of four bounds (small capacity product, small
value product, at most 30 usable items, or everything fits), so the
solver picks the cheapest exact method per case:

- everything fits: sum the values;
- few distinct values with a small total value: a grouped DP over
  values — taking k items of one value costs the k smallest weights of
  that group, those prefix sums are convex, so each group's min-plus
  convolution has a monotone argmin and divide-and-conquer optimisation
  applies (about 10x faster than the plain value DP on 500 items with
  values 1-4 in local trials);
- at most 30 items with huge capacity and values: meet in the middle
  over Pareto-pruned subset frontiers of each half, combined by binary
  search, with a plain subset-enumeration fallback if a half frontier
  grows too big (the correlated value ~ weight/1000 shape);
- otherwise: a Pareto frontier of nondominated (weight, value) states,
  most valuable items first, aborting to a capacity or value DP if the
  frontier grows past the point where the DP would have been cheaper.
  Many items sharing a small capacity are first compressed per weight
  to the copies that can ever be taken.

Validated locally against brute force on 600 random small cases of all
four shapes, against a plain DP on the grouped and compression paths,
on all four public examples, and on a simulated hidden suite matching
the published test shapes (about 0.78 s total including ten Python
startups on this machine, every test far inside its time cap).
Deterministic: no randomness, no wall-clock dependence, no network.

---

<sub>Entered on [make.fun](https://make.fun/?ref=1852pb1q&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
