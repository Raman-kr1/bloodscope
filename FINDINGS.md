# Findings

Tested with Blood 0.0.23 on macOS arm64 unless noted. Last updated 2026-12-31. On 2026-12-28 every test was also run on `dev` at `d5b4ebb6b` (0.0.26, built with `--dev`).

## Reported

| Issue | Bug | Status |
|---|---|---|
| [#7845](https://github.com/anomalyco/blood/issues/7845) | A generic call returning `Vec<u8>` is refused where `[u8]` is expected | Open |
| [#7931](https://github.com/anomalyco/blood/issues/7931) | `lint --fix` removes `.clone()` from a `mut` argument and changes the result | Closed, checked on `d5b4ebb6b`: fixed |
| [#7981](https://github.com/anomalyco/blood/issues/7981) | `lint --fix` unwraps `provide { std.mem.Arena } { x }` in a call argument and changes the result | Open |
| [#8005](https://github.com/anomalyco/blood/issues/8005) | A `match` on an owned tuple or struct is refused or accepted depending on the order of two arms that can't overlap. Possibly related to #1428 | Open |
| [#10877](https://github.com/anomalyco/blood/issues/10877) | `bfd` lists entries inside a top folder named like `-rf` without `./` (`-rf/a`; fd 10.5.2 prints `./-rf/a`). Found by `fuzzers/tools.py` | Closed, checked on `1422483c9`: fixed |
| [#10936](https://github.com/anomalyco/blood/issues/10936) | `bjq`: `paths(f)` doesn't run `f` on the whole document, so `["aB"]` with `paths(test("a"))` prints `[0]` where jq 1.8.2 stops with an error. First bug found by CI ([bloodscope #4](https://github.com/Raman-kr1/bloodscope/issues/4)) | Closed, checked on `1422483c9`: fixed |
| [#10995](https://github.com/anomalyco/blood/issues/10995) | `bsqlite`: double-quoted text in a generated column or partial index makes the whole database unreadable (`not found`). Found by reading real databases, checked on `3af1cf1f1` | Open |
| [#10996](https://github.com/anomalyco/blood/issues/10996) | `bsqlite`: `PRAGMA integrity_check` reports "wrong # of entries in index" on healthy databases in the older schema formats when an index entry holds 0 or 1. Found by reading real databases, checked on `3af1cf1f1` | Open |
| [#11377](https://github.com/anomalyco/blood/issues/11377) | `image.decode` refuses healthy PNG files over 32 MB as `Malformed` when their data is in 8 KB parts (the libpng default), because it accepts at most 4,096 parts. `image.gif_next` stops after 2,046 pictures for the same reason. Found while building [stillopens](https://github.com/Raman-kr1/stillopens), checked on `1422483c9` | Open |

## Real, but already reported by others

| What I hit | Issue |
|---|---|
| `let table = tables[i]` copies the whole struct when it holds only plain data (8 KB: over 100 times slower). Same cause as the loop in #4513, so added there as a [comment](https://github.com/anomalyco/blood/issues/4513#issuecomment-8175262937) | #4513, #649 |
| Nested `match` refused with `live_view` | #1112 |
| Or-pattern with literals: "unsupported ownership" | #1428 |
| Regex: multiline `^` after the final newline | #2204 |
| Markdown: list item starting with a link definition | #2260 |
| Two workspaces sharing one `--db` | #1222 |
| `bjq`: `strftime` and `mktime` refuse date arrays with fewer than 8 values | #2538 |
| `bjq` has no `@urid` | #427 |
| `f(v, g(mut v))`: `f` sees the changed `v` | #917 |
| A constant that breaks a type's `where` rule passes `blood check`, then stops at run time | #2647 |
| `-3i64.abs()` is 3 but `-x.abs()` is -3 (`const-math` writes brackets, so it no longer reports this) | #1740 |
| A layer's `let` step refuses `k + 1` or a direct service call, and the message points at an error that isn't shown | #8309, #9067, #3171 |
| `saturating_sub` is missing on `u8`, `u16`, `i8`, `i16` | #7790 |
| One rewrite that doesn't compile makes `lint --fix` write nothing at all | #6727 (another rule) |

## Looked like bugs, but aren't

- SQL `UNION ALL` with mixed column types: SQLite leaves the result undefined.
- URLs with `xn--` names: Blood's difference from Node is documented.
- `x % 0` with a written zero is refused even in a part that never runs. That is on purpose, and the message says so.
- `UPDATE OR IGNORE` where two rows want the same unique value: the row visited first keeps it, and SQL leaves the order open. `sql-write` now skips what SQLite itself answers differently with `PRAGMA reverse_unordered_selects`.
- SQL triggers that fill each other's tables can make thousands of rows. `bsqlite` gets the same result as SQLite and is about 5 times slower (15 instead of 3 seconds). `sql-write` now calls it a hang only when SQLite itself is quick.
- With a syntax error in one file, a warm cache says "(downstream binding skipped)" and a clean one "(11 unbound_name references hidden; may be downstream)". The error, its place and the exit code are the same. Real, but only this hint differs, so it is not reported and `incremental` ignores it.
- After a dependency is removed from `package.blood`, `blood run` says `undeclared_dep` with a warm cache and `unbound_name` with a clean one. The exit code and the place are the same, and both messages say what to add. Real, since `run` loads only the packages it needs, but only the wording differs, so it is not reported and `external` ignores it ([#16](https://github.com/Raman-kr1/bloodscope/issues/16)).
- `match` on a refined type without all values looked accepted ([#17](https://github.com/Raman-kr1/bloodscope/issues/17)). It never was: the test wrote a rule Blood refuses (`self < 256` on a `u8`), gave up after 9 rounds and took the rest for accepted. It now says so instead.
- `(..).copysign(x.sqrt())` with a negative `x`: "not a number" has a minus on x86 and none on ARM, and a constant follows ARM. IEEE 754 leaves that sign open. `const-math` now copies the sign of written values only.
- YAML: npm's `yaml` makes an empty document out of a lone `...`, and drops the last lines of a block text when they hold only spaces. Blood follows the YAML standard in both.
- TOML: `[[a.b]]`, then `[a]`, then `b.c = 1` is refused. Python's `tomli` accepts it, but the official tests list it as invalid (`extend-defined-aot.toml`).
- Most `bgrep` differences are ripgrep oddities (`-g '#x'` is a comment there). Not followed up: `-g 'a '` and `--passthru -m 1`.
- Regex: captures in repeated groups, and empty repeats.
- `Decimal.sum` can differ from adding one by one in the last digit: when all numbers have the same scale it adds exactly and rounds once.
- YAML `emit` writes an empty value as `null` or the reverse. They are the same value.

- `blood-sd` differs from `sd` when an empty match falls inside a character (`sd` splits it, and with `-n` that uses up a replacement: [#18](https://github.com/Raman-kr1/bloodscope/issues/18)), and with `-f s` or `-f w`, where `sd` turns multi-line off.
- Lua, "not a number" as text: Linux's C library writes `-nan`, macOS and Blood write `nan`.
- A cron line for a date that never comes, like 30 February, is refused. npm's cron-parser accepts it and finds no time.
- SQL: `1 IN (1, 2, 3, abs(-9223372036854775808))` is an overflow error in SQLite and 1 in `bsqlite`, which stops at the match. With only two values in the list, SQLite stops at the match too.
- SQL: rows that sort as equal (1 and 1.0) can come out in another order.
- SQL: `INSERT OR IGNORE .. SELECT` without `ORDER BY` can keep another row. SQLite reads the index first, `bsqlite` the table.
- SQL: comparing a column of a `UNION ALL` view that mixes TEXT and INTEGER. SQLite's manual says which affinity applies is "indeterminate". The same goes for REAL and NUMERIC: with `+a IN (SELECT ..)` SQLite itself gives another answer when it works out the view first (`MATERIALIZED`). `sql-write` now skips what SQLite answers in two ways ([#15](https://github.com/Raman-kr1/bloodscope/issues/15)).
- semver: npm treats 99999999999999999999999 and 99999999999999999999998 as equal. Blood tells them apart, which is right.
- semver: `<=0, >=0.0.0-a` doesn't match `0.0.0-b`. That is Cargo's rule, which `pkg/semver` follows; npm says it matches.
- `std.mem.trim_heap()` asks the operating system to free memory, so a const and a run-time call can differ.
- jq: `.[1:] //= 1` on a text is always an error in jq. After a pipe, as in `fromstream(tostream) | (.[1:] //= 1)`, `bjq` leaves the text as it is. Real, but too odd to report.
- jq: `path(abs)` and `path(ltrimstr("x"))` work in jq when the value stays the same. `bjq` refuses them. Real, but too odd to report.
- `std.bytes.Bytes.cap` can be 56 for a constant and 64 at run time, with the same contents. The docs only promise at least the length. `const-std` now skips capacities ([#19](https://github.com/Raman-kr1/bloodscope/issues/19)).
- `file:` URLs with `..`: Node keeps a path segment it should drop.
- `bcsv stats --jobs N`: the last digits of the mean and deviation can change with N. The docs don't promise otherwise.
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

| `bwc`, `bhash`, `blood-sd`, `bfd` vs GNU wc, sha256sum and b3sum, sd 1.0.0, fd 10.5.2 (`fuzzers/tools.py`, references in Docker) | 1,500, 600, 4,000 and 18,000 comparisons |
| `bcsv` vs Python, and with and without an index or `--jobs` (`fuzzers/csvtool.py`) | 320 files |
| WebAssembly (WASI) vs the same references: std, decimal, bitmap, rational, gzip, Lua | about 1.2 million comparisons |
| Reaching a host service from `caps: [.Stdio]` | 7 hand-written attempts, all refused |
| What a downloaded package may reach: `caps`, `Dep` and `Grant` for a package and the package behind it, vs a Python model of the documented rules (`fuzzers/caps.py`) | 18 random projects on `dev` at `1383dc323`: 1,810 functions refused and 504 accepted, all as documented |
| `provide` order, wrappers, nesting and cleanup vs a Python model (`fuzzers/provide.py`) | 92 programs, 89 match. The 3 others are not settled: the one looked at differs only in the setup order of unrelated layers |
| Linux x86-64, on GitHub: every test, on `dev` at `209e13409` | 1 run, seed 1, no new bug. `sed`, `sort` and `diff` have 0 differences from the GNU tools |

## Not tested yet

- Cached builds of larger programs
- `where` rules on signed and float types
- Permissions of code that a package's own `@derive` writes into the project, and of `ffi`
- WebAssembly for the packages in `pkgdiff` (it uses files, so it doesn't link for WASI)

## Earlier stale-build bugs in Blood, all fixed

#2519 (two calls trade places), #1263 (static library edited), #3220 (`.incbin` file edited). #6004 is open, for NixOS.
