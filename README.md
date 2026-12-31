# bloodscope

Finds bugs in the [Blood](https://github.com/anomalyco/blood) compiler, standard library and tools by checking results against something trusted.

**Unofficial:** this is a personal project, not made or endorsed by the Blood team.

**Results so far (29 December 2026):** 8 bugs reported to Blood, 3 of them already fixed. See [FINDINGS.md](FINDINGS.md).

[Issues here](https://github.com/Raman-kr1/bloodscope/issues) are opened automatically when a test sees a difference. Many turn out not to be bugs, so each one is checked before anything is reported to Blood.

```sh
./run.py                    # list every test
./run.py cases              # are the reported bugs still there?
./run.py incremental        # run one test (or several names, or `all`)
./run.py engines -s 7       # same seed = same test again
./run.py setup              # rebuild the programs the tests need, about 4 minutes (after a Blood update)
BLOODBIN=/path/to/blood ./run.py engines    # test another compiler
```

| Path | What it holds |
|---|---|
| `FINDINGS.md` | Bugs reported, bugs others had already reported, dead ends |
| `cases/` | One small program per reported bug, with a `CASE` file saying how to run it |
| `fuzzers/` | The tests. `run.py` knows their arguments |
| `harness/` | Small Blood programs that expose packages to the tests |
| `refs/` | Reference programs in JavaScript, Go, Perl and Ruby |
| `out/` | Logs, plus a folder for each difference found by `incremental`. `results.tsv` has one line per test |
| `.github/workflows/hunt.yml` | Runs everything on GitHub's computers. `.github/issues.py` then lists what it found as issues |

- This folder is its own git repository. The Blood checkout around it ignores it through `.git/info/exclude`. Save changes with `git add . && git commit -m "update" && git push`.
- `out/` (logs) isn't uploaded.
- Large files (built programs, caches) are in `~/.cache/bloodscope`. Deleting that is safe; then run `./run.py setup`.
- `wc`, `sd`, `fd` and `hash` need Docker: `docker build -t bloodscope-ref refs/docker`.
- `sed` and `sort` only mean something on Linux, because Blood's versions follow the GNU ones.
- A difference isn't always a bug. Check the docs and search the issues before reporting.

## Automatic runs

GitHub builds the newest Blood compiler and runs every test every 6 hours, unless that commit was already tested. A push that changes a test also starts a run.

- **Results:** `history.tsv` on the [`results`](../../tree/results) branch has one line per test and run: commit, seed and number of differences. `broken` means the test itself didn't finish, and makes the run red.
- **Logs:** on the run's page under Artifacts, for 90 days.
- **Issues:** a test with new differences gets an issue here, labelled `candidate`: nobody has checked it yet, and most turn out not to be Blood bugs. While it is open, later finds of that test become comments. After checking, the label becomes `reported` (it is now an issue in Blood's repository) or `not-a-bug`.
- **Noisy tests:** `KNOWN` in `run.py` says how many explained differences to expect from a test. Only more than that opens an issue.
- **Repeat a run:** `gh workflow run hunt.yml -f ref=<Blood commit> -f seed=<seed>`, or `./run.py NAME -s <seed>` on your own computer.
- **No restarts:** a run takes well under an hour, far below GitHub's 6 hour limit, and the next one uses a new seed. If one test group stops, the others still save their logs.
- **After a crash, or when a package gets past its permissions,** the logs of that group are held back and only the seed is shown, because both are reported privately first.

## Reporting

1. Make the example as small as possible, and run it on the newest `dev` too.
2. Search open and closed issues for it.
3. Memory corruption, a crash in safe code or a way around `caps` goes to a private security advisory, never a public issue.
4. Describe the symptom, not a fix. Add the program to `cases/`.
