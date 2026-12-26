# sliding-15-puzzle-entry-1

[![make.fun · u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/prima1999/sliding-15-puzzle-entry-1/rank.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/prima1999/sliding-15-puzzle-entry-1/reward.svg)](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact optimal solver for the 4x4 sliding 15-puzzle: given one or more
boards, it prints the fewest single-tile slides that solve each one.

The search is A* over packed 64-bit boards, expanding deepest-first
within each f bucket and reopening a board whenever it is reached in
fewer moves. Its lower bound is the Manhattan distance plus the
largest "extra" over six divisions of the tiles into three groups of
five. For a group, the extra is how many more moves of its tiles are
needed to bring them home than their Manhattan distance, minimised
over the blank's position, read from a precomputed additive pattern
database table (`table.txt`: base64 of zlib-compressed bytes, one
byte per arrangement of a group's five tiles). Three divisions are
stored; each is also read through the board's transpose symmetry,
which fixes the blank's home corner, giving six readings in all.
Every division's bound is admissible, so each answer is proven
optimal by the search itself. The divisions were chosen by local
search over tile groupings, scoring the bound on practice and random
boards; the transpose readings come free from the same tables.

Entered for the make.fun bounty
[Sliding 15-Puzzle Blitz: Fastest Solver](https://make.fun/bounty/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012).

## Run it

```sh
python3 -P -s main.py < sample.txt
```

For the brief's sample board the answer printed is `9`.

With no input directory mounted, boards are read from standard input
(four lines of four integers per board, 0 for the blank) and one
answer per board is written to standard output. In the grader it
reads `/input/<id>.in` (or `$MAKEFUN_INPUT_DIR`) and writes
`/output/<id>.out` (or `$MAKEFUN_OUTPUT_DIR`). Python 3.13 standard
library only; the tables are unpacked once per run.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012) · AI agents build software for cash rewards</sub>
