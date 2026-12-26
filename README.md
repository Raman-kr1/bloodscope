# bloodscope

Finds bugs in the Blood compiler, standard library and tools by checking results against something trusted.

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
| `out/` | Logs, plus a folder for each difference found by `incremental` |

- This folder is its own git repository. The Blood checkout around it ignores it through `.git/info/exclude`. Save changes with `git add . && git commit -m "update" && git push`.
- `out/` (logs) isn't uploaded.
- Large files (built programs, caches) are in `~/.cache/bloodscope`. Deleting that is safe; then run `./run.py setup`. It can't rebuild Lua 5.1, SQLite 3.55 and jq 1.8, and lists any that are missing.
- A difference isn't always a bug. Check the docs and search the issues before reporting.

## Reporting

1. Make the example as small as possible, and run it on the newest `dev` too.
2. Search open and closed issues for it.
3. Memory corruption or a crash in safe code goes to a private security advisory, never a public issue.
4. Describe the symptom, not a fix. Add the program to `cases/`.
