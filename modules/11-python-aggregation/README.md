# Module 11: Concurrent Python aggregation: races, locks, join timeouts, identity, dedupe, determinism

```mermaid
flowchart LR
  w1[lab-00]:::a & w2[lab-01]:::a & w3[lab-02 stuck]:::d & w4[lab-03 bad json]:::d -->|JSON| col[Collector + one Lock]:::b
  col -->|deadline join| ok[reports]:::c
  col -->|timed out / bad| err[errors by worker]:::a
  ok --> dd[dedupe: suite,name,device, latest attempt]:::b --> srt[sorted, stable output]:::c --> out[report.json]:::b
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
Lab machines report test results as JSON at different speeds, and one may hang. The collector runs them all at once, waits to one shared deadline, records who timed out, keeps one bad report from losing the rest, and produces the same output whichever worker finished first. The six exercises are six classic ways to get that wrong.

**Memory aid:** **LOCK-JOIN-KEY-SORT**: one **LOCK** made once, **JOIN** with a deadline and check is_alive, a real **KEY** for dedupe, **SORT** before you output.

## Run it
`cd aggregator && python3 -m aggregator --workers 6 --hang 2 --timeout 1` and `python3 -m pytest -q aggregator/tests`

Expected output:

```
workers ok: 5, failed: 1, results: 65, {'fail': 1, 'pass': 64}
  lab-02: timed out after 1.0s
```

## Your turn (deliberately broken)
Six files in `aggregator/exercises/`, each with one bug (race, lock made per call, join result ignored, identity vs equality, wrong dedupe key, completion-order output). Fix one, run `python3 aggregator/check_exercises.py`, repeat.

```
modules/check.sh 11             # grades your fix
modules/check.sh 11 solution    # the reference, try not to peek
```

## Interview questions
**Q: Why did `with threading.Lock():` per call not protect anything?**
Each call locks a different lock. Mutual exclusion needs every thread to share one lock object.

**Q: What does `thread.join(timeout)` return?**
Always None. The thread may still be running. Check `is_alive()` afterwards.

**Q: `is` vs `==`?**
`is` compares identity, `==` compares value. Strings built at run time are equal but not identical. Use == for values and give data classes real equality.

**Q: How do you make threaded output deterministic?**
Never let completion order leak: collect by key, sort, break ties on a stable field.

## Why this matters in firmware CI/CD
The same shape runs a hardware lab: dozens of boards report in, some hang, retries produce duplicates, and the dashboard must show one stable answer.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
