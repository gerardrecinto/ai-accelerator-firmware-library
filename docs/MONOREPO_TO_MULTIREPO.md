# From monorepo to four repos

The library starts as one repo with hard boundaries: `components/<name>` has its own `VERSION`, `component.json`, `CMakeLists.txt` and tests, and may only include headers from components it declares. When release cadence or ownership diverges, split.

```
git clone https://github.com/gerardrecinto/ai-accelerator-firmware-library && cd ai-accelerator-firmware-library
docker build -t aiafl:dev .
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/work aiafl:dev bash -c '
  tools/split_repos.sh /tmp/split &&
  python3 tools/sdk.py manifest --repos /tmp/split --out /tmp/split-manifest.json &&
  python3 tools/sdk.py verify /tmp/split-manifest.json &&
  ci/build_split.sh /tmp/split /tmp/split-manifest.json /tmp/ws'
```

What that does:

1. `git subtree split` turns each `components/<name>` into its own repository with its history. A fifth repo, `sdk`, holds everything else: the tests, tools, CMake, QEMU platform, Jenkinsfiles and the manifest.
2. `sdk.py manifest --repos` pins the head SHA of each component repo and records version, ABI and API hash.
3. `sdk.py verify` checks the set is compatible.
4. `ci/build_split.sh` rebuilds the monorepo shape from the pins (`sdk` repo plus each component checked out at its SHA under `components/`), builds and tests each component alone with its dependencies beside it, then the integrated SDK.

Output of the last run is in the CI log. In a component repo, the template `ci/Jenkinsfile.component` becomes its `Jenkinsfile`; `tools/fetch_deps.py` checks out its dependencies at the manifest's SHAs.

## Rules that keep the split cheap
- No component includes a header from a component it does not list in `requires`.
- Public headers live in `include/`. Changing one means re-recording the API hash (`tools/sdk.py api-record <name>`) in the same patch, so the change is visible in review.
- A breaking change bumps `abi`, and every dependent bumps its `requires` in the same manifest update.
