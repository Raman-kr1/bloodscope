# Findings

Tested with Blood 0.0.23 on macOS arm64 unless noted. Last updated 2026-12-27.

## Reported

| Issue | Bug | Status |
|---|---|---|
| [#7845](https://github.com/anomalyco/blood/issues/7845) | A generic call returning `Vec<u8>` is refused where `[u8]` is expected | Open |
| [#7931](https://github.com/anomalyco/blood/issues/7931) | `lint --fix` removes `.clone()` from a `mut` argument and changes the result | Open |
| [#7981](https://github.com/anomalyco/blood/issues/7981) | `lint --fix` unwraps `provide { std.mem.Arena } { x }` in a call argument and changes the result | Open |
| [#8005](https://github.com/anomalyco/blood/issues/8005) | A `match` on an owned tuple or struct is refused or accepted depending on the order of two arms that can't overlap. Possibly related to #1428 | Open |

## Real, but already reported by others

| What I hit | Issue |
|---|---|
| Nested `match` refused with `live_view` | #1112 |
| Or-pattern with literals: "unsupported ownership" | #1428 |
| Regex: multiline `^` after the final newline | #2204 |
| Markdown: list item starting with a link definition | #2260 |
| Two workspaces sharing one `--db` | #1222 |
| `bjq` has no `@urid` | #427 |
| `f(v, g(mut v))`: `f` sees the changed `v` | #917 |
| A constant that breaks a type's `where` rule passes `blood check`, then stops at run time | #2647 |
| `saturating_sub` is missing on `u8`, `u16`, `i8`, `i16` | #7790 |
| One rewrite that doesn't compile makes `lint --fix` write nothing at all | #6727 (another rule) |

## Looked like bugs, but aren't

- SQL `UNION ALL` with mixed column types: SQLite leaves the result undefined.
- URLs with `xn--` names: Blood's difference from Node is documented.
- Most `bgrep` differences are ripgrep oddities (`-g '#x'` is a comment there). Not followed up: `-g 'a '` and `--passthru -m 1`.
- Regex: captures in repeated groups, and empty repeats.
- `Decimal.sum` can differ from adding one by one in the last digit: when all numbers have the same scale it adds exactly and rounds once.
- YAML `emit` writes an empty value as `null` or the reverse. They are the same value.

- A constant can hit limits a running program doesn't have (64 MiB, no fibers, no CPU feature checks). That is by design.
- A constant works as a `match` pattern only when it is one plain literal. That is documented by the error message.

## Areas with no new bug so far

| Area | How much |
|---|---|
| Standard library vs Python | 1.6 million comparisons |
| Compiler, integer programs on three engines | 1,189 programs |
| Memory safety | 36 hand-written attempts |
| Refinement types | 146 invalid functions, all refused |
| `lint --fix`, random programs | 15 programs, 843 tests, 583 rewrite sites (`lintfuzz`) |
| `lint --fix`, original modified in the same expression | 3,000 programs with `.clone()`, `get_cloned` or a clone inside an arena block (`lintmut-*`) |
| Cached vs clean builds, random edits | about 700 edits, 1,200 comparisons (`incremental`) |
| Cached vs clean builds, after killed and overlapping commands | 91 killed, 42 overlapping, 148 comparisons (`incremental-rough`) |
| Cached vs clean builds, C files, headers, libraries, dependencies, `caps`, data files | 28 scenarios, about 300 comparisons (`external`) |
| Constant vs run time: random arithmetic, casts and float math, to the bit | about 11,000 expressions (`const-math`) |
| Constant vs run time: calls into the standard library | 3,869 calls (`const-std`) |
| Constant vs run time vs Python: lists, structs, enums, maps, changing a copy of a constant, large tables, constants from another package | about 1,200 constants (`const-data`) |
| A calculation that stops with an error as a constant stops with the same error at run time | about 600 calculations, on three engines (part of `const-*`) |
| Values accepted for `type R = u8 where ..` without a run-time check, array indexes, `match` without `_` | 6,316 accepted functions; Python worked out 15.3 million inputs, a few per function also ran on three engines (`prove`) |
| Time zones | 241,794 comparisons |
| Decimal | 480,000 cases |
| Lua | about 12,000 programs |
| SQLite writes | about 3,000 scripts |
| Rational, bitmap, streaming gzip | 40,000, 5,000 and 1,400 cases |

## Not tested yet

- Cached builds of larger programs, and the `blood daemon`
- `where` rules on signed and float types
- Getting around `needs` / `provide` / `caps`
- WebAssembly vs native (needs `wasm-ld` and `wasmtime`)
- `bwc`, `bhash`, `bcsv`, `blood-sd`, `bfd`

## Earlier stale-build bugs in Blood, all fixed

#2519 (two calls trade places), #1263 (static library edited), #3220 (`.incbin` file edited). #6004 is open, for NixOS.
