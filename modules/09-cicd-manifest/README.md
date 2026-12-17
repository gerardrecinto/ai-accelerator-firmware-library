# Module 09: Multi-repo CI/CD: manifest, compatibility gate, promotion, last known-good

```mermaid
flowchart LR
  subgraph REPOS[4 repos, versioned alone]
   c1[comm-fw]:::a --> c2[control-fw]:::b --> c3[driver-if]:::c --> c4[host-os-layer]:::d
  end
  REPOS -->|pin heads| man[sdk-manifest.json]:::a
  man --> gate{compat + api hash}:::d
  gate -->|ok| build[build + test + hw lane]:::b
  gate -->|incompatible| rej[rejected report]:::a
  build -->|all green| pub[(immutable artifact repo)]:::c
  build -->|any red| keep[last-known-good unchanged]:::a
  pub --> lkg[last-known-good.json]:::b
  classDef a fill:#ffd6e0,stroke:#c2185b,color:#000
  classDef b fill:#d6f5e3,stroke:#1b8a4b,color:#000
  classDef c fill:#d6e6ff,stroke:#1a56c4,color:#000
  classDef d fill:#fff1c2,stroke:#b58105,color:#000
```

## The idea
Each component has its own version and its own repo. A daily job takes the head of each, writes their SHAs into a manifest, and refuses to continue if the set is not compatible: a dependency with the wrong ABI, a version outside the required range, or public headers that changed without being re-recorded. If tests pass the SDK is published to a folder that cannot be overwritten and `last-known-good.json` moves forward. If anything fails, nothing moves. See `tools/sdk.py`, `tools/promote.py`, `Jenkinsfile`, `Jenkinsfile.daily`.

**Memory aid:** **PIN-GATE-KEEP**: **PIN** the SHAs, **GATE** on compatibility and tests, **KEEP** the last good SDK.

## Run it
`python3 tools/sdk.py manifest --out /tmp/m.json && python3 tools/sdk.py verify /tmp/m.json`, then the split demo in docs/MONOREPO_TO_MULTIREPO.md

Expected output:

```
all checks passed
MODULE 09 (solution): PASS
```

## Your turn (deliberately broken)
Write `check_compat`: missing dependencies, ABI mismatch, version range (max exclusive), dependency cycles. It must report all problems, not stop at the first.

```
modules/check.sh 09             # grades your fix
modules/check.sh 09 solution    # the reference, try not to peek
```

## Interview questions
**Q: Why pin SHAs instead of building each repo's main?**
Reproducibility. "The SDK from Tuesday" must mean the same bytes tomorrow, and a bisect needs fixed inputs.

**Q: Why a compatibility gate before the build?**
It is cheap and fails fast with a clear reason, instead of a link error 20 minutes in.

**Q: What does immutable publishing buy you?**
A version number always means the same artifact. A rerun never silently replaces a file someone already tested against.

**Q: How do you resolve cross-repo dependencies?**
Declare ranges and ABI per component, resolve to exact SHAs in the manifest, and let the gate reject sets that do not satisfy them.

## Why this matters in firmware CI/CD
This is the platform side of the job: the repos, branches, tags and gates that let several teams ship one SDK without blocking each other.

Back to the [roadmap](../../docs/ROADMAP_7_DAY.md)
