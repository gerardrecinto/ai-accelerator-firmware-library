# Branching, tags and releases

- `main` is always releasable: every patch passed the per-patch lanes.
- Component tag: `<component>/v<version>`, for example `comm-fw/v1.0.0`. Points at the commit the SDK pinned.
- SDK tag: `sdk/<sdk_version>`, for example `sdk/2026.12.17-b1e9a1d8`. Points at the commit of the SDK repo that produced the build.
- Release branch: `release/<major>.<minor>`, cut at the pinned SHAs of a good SDK. Only fixes go there, then merge forward to `main`.
- Tags are never moved. `tools/release.py` refuses to retag a name at a different commit.

```
python3 tools/release.py tag    --manifest artifacts/sdk-manifest.json --dry-run
python3 tools/release.py tag    --manifest artifacts/sdk-manifest.json
python3 tools/release.py branch --manifest artifacts/sdk-manifest.json --name release/1.0
```
In multi-repo mode add `--repos /path/to/checkouts` and each repo gets its own tag and branch.

Why the SDK version is `date-hash`: the date sorts, the hash comes from the pinned SHAs, so two runs on the same inputs give the same version and a published version cannot be overwritten.
