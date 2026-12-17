# Module 10: Regression isolation: last known-good, bisect, parallel validation, interactions

```mermaid
flowchart TD
  base[last known-good SDK]:::b --> p1[validate patch 1]:::c
  base --> p2[validate patch 2]:::c
  base --> p3[validate patch 3]:::c
  base --> p4[validate patch 4]:::c
  p1 & p2 & p3 & p4 --> mat[all 11 combinations: interactions?]:::d
  mat --> hist[mixed history]:::a
  hist --> bis{git bisect run}:::d
  bis --> cul[culprit commit]:::a
  cul -->|reverse apply, repeat| bis
  bis --> rep[report.md + reproduce command]:::b
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
Start from a baseline that is known to pass, so every failure is caused by the change. Test each patch alone, in parallel, in clean clones. Test the combinations to see if two patches only fail together. Then put the patches in a realistic history with unrelated commits and use `git bisect run` with the lane runner as the test. With several bad commits, bisect finds the first one; reverse-apply it, bisect again, repeat. The report gives each failing lane, the most specific message, and a one-line reproduce command. See `regress/isolate.py` and the real run in `regress/report.md`.

**Memory aid:** **KGB**: **K**nown-good baseline, **G**it bisect, **B**reak it down per patch.

## Run it
`python3 regress/isolate.py --baseline HEAD` (about two minutes in Docker) or `regress/repro.sh 03-board-post-unlocked tsan`

Expected output:

```
git bisect run found 2e4fff6b0e7db01545e875cc99e3ea66326cac0b
MODULE 10 (solution): PASS (culprit: cleanup: tighten ring index mask)
```

## Your turn (deliberately broken)
`modules/10-regression-bisect/setup.sh /tmp/bisect-ex` makes a 13 commit repo with one bad commit. Find it with `git bisect run ./test.sh`, write the commit subject in `/tmp/bisect-ex/answer.txt`.

```
modules/check.sh 10             # grades your fix
modules/check.sh 10 solution    # the reference, try not to peek
```

## Interview questions
**Q: Why start from a known-good baseline?**
Otherwise you cannot tell a new regression from an old one, and bisect needs a good end.

**Q: What does git bisect cost?**
log2(n) test runs. 1000 commits is about 10 builds.

**Q: A flaky test and bisect?**
A flaky result sends bisect the wrong way. Make the test deterministic (patch 03 only fails reliably under TSan, the plain unit lane fails some runs and passes others) or run it several times per step.

**Q: Two bad commits in the range?**
Bisect finds one. Exclude it (reverse apply) and run again until the range is clean. The tool in regress/ does exactly this.

## Why this matters in firmware CI/CD
Regression triage is most of the daily work of a CI engineer. The goal is to hand a developer a commit, a failing lane and a command that reproduces it, not a red dashboard.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
