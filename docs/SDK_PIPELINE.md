# Known-good SDK pipeline

A **known-good SDK** is the last package that passed every check. A new commit replaces it only if the commit passes the same checks. Otherwise the old one stays.

## Run it

Needs Docker and `make`. Run from a normal clone (not a `git worktree`).

```
make integrate         # validate HEAD, publish it or reject it
make integrate-demo    # good change, bad change, located, reverted
make integrate-repro   # build HEAD twice, compare checksums
```

Only committed changes are tested. The first run has nothing to compare with, so it publishes HEAD if everything passes.

## Flow

```mermaid
flowchart TD
  c[candidate commit] --> m[manifest: SHAs, versions, deps, checksums]
  m --> g{compatible with known-good?}
  g -- no --> r[reject, known-good unchanged]
  g -- yes --> d[build and test as a DAG]
  d -- a job fails --> b[binary search for the first bad commit] --> r
  d -- all pass --> p[package + SBOM] --> l{lock: known-good still the same?}
  l -- no --> r
  l -- yes --> s[publish, move last-known-good]
```

## The job graph

```mermaid
flowchart LR
  api --> g1[gcc: comm-fw] --> g2[control-fw] --> g3[driver-if] --> g4[host-os-layer]
  api --> c1[clang: comm-fw] --> c2[control-fw] --> c3[driver-if] --> c4[host-os-layer]
  g4 --> unit & asan & tsan
  g3 --> qemu
  c4 --> unitc[unit, clang]
```

The four components depend on each other in a line, so the parallel work comes from the two compilers and the test lanes. The scheduler reads `requires` in each `component.json`, so a component with no dependency on the others would run beside them. A failed job skips only what depends on it.

`unit` includes the cross-component integration tests. `qemu` boots the firmware on a simulated Cortex-M3. The published firmware is built with GCC. The RISC-V and Clang firmware builds are in `tools/lanes.sh matrix`, which CI runs and this pipeline does not.

## What gets a candidate rejected

| check | example |
|---|---|
| component version goes down | `1.1.0` after `1.2.0` |
| public header or ABI changes without the right version bump | new argument, same `VERSION` |
| candidate does not contain the known-good commit | stale branch |
| any job fails | build error, test, sanitizer, QEMU |
| known-good moved while this job ran | another job published first |

Changed sources with an unchanged `VERSION` only warn.

## What gets published

`artifacts/repo/sdk/<version>/`, read-only:

| file | content |
|---|---|
| `accel-sdk-<version>.tar.gz` | headers, static libraries, firmware, manifest, SBOM |
| `sdk-manifest.json` | per component: commit SHA, version, ABI, dependencies, source checksum |
| `release-manifest.json` | the above plus artifact checksums and the baseline it replaced |
| `sbom.cdx.json` | CycloneDX 1.5 |
| `results.json` | status and seconds per job |
| `SHA256SUMS` | check with `sha256sum -c SHA256SUMS` |

The version is the commit date plus a digest of the manifest, so the same commit gets the same version and the same package bytes in the same container image.

## Regression recovery

From `make integrate-demo`: three commits land on top of the known-good, the middle one has a buffer overflow.

```
REJECTED 2026.12.21-44e13bfe
  - unit failed
  - unit:clang failed
  - asan failed
  - tsan failed
  - qemu failed
  - first bad commit 0821e8b5 comm-fw: tune ring wrap (git revert 0821e8b50decfa04d397cc4834701f2e31ef23bd)
last known-good stays: 2026.12.21-3adb7804
```

After the revert it publishes again. Your SHAs and versions will differ. Logs and `regression.json` are in `artifacts/integration/<version>/`.

The search assumes a failure stays once introduced. A flaky test can blame the wrong commit, so read the log before reverting.

## In CI

[`sdk-integration`](../.github/workflows/integration.yml) publishes the merge base as the baseline inside the job, then validates the change against it. Runners are thrown away, so the store is only kept as a workflow artifact. [`Jenkinsfile.integration`](../Jenkinsfile.integration) keeps the store between builds; it has not been run on a live Jenkins.

## If it fails

| message | do this |
|---|---|
| `missing tools: ...` | use `make integrate`, not `python3` on your machine |
| `candidate does not contain the known-good commit` | rebase on the branch that published it |
| `baseline manifest ... does not match its checksum` | someone edited the store; restore it |
| `another job holds the lock` | wait for the other run |
| start over | `chmod -R u+w artifacts && rm -rf artifacts` |

## Limits

- The lock is a local file lock. A shared network store needs a lock the storage itself enforces.
- Checksums detect corruption and accidents. The packages are not signed.
- The pipeline code comes from your checkout, the build scripts from the candidate. Do not run it on code you do not trust.
