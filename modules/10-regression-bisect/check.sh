#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
#   modules/check.sh 10              reads your answer from /tmp/bisect-ex/answer.txt
#   modules/check.sh 10 solution     runs git bisect for you and shows it
cd "$(dirname "$0")"
D=/tmp/bisect-ex
[ -d "$D/.git" ] || ./setup.sh "$D" >/dev/null
cd "$D"
want="cleanup: tighten ring index mask"
if [ "${1:-exercise}" = solution ]; then
  git bisect reset -q 2>/dev/null
  git bisect start HEAD "$(git rev-list --max-parents=0 HEAD)" >/dev/null
  sha=$(git bisect run ./test.sh 2>&1 | awk '/^commit [0-9a-f]{40}/{print $2; exit} /is the first bad commit/{print $1; exit}')
  echo "git bisect run found $sha"
  ans=$(git log -1 --format=%s "$sha")
  git bisect reset -q 2>/dev/null
else
  [ -f answer.txt ] || { echo "write the subject line of the bad commit into $D/answer.txt"; echo "MODULE 10 (exercise): FAIL"; exit 1; }
  ans=$(cat answer.txt)
fi
[ "$ans" = "$want" ] && { echo "MODULE 10 (${1:-exercise}): PASS (culprit: $ans)"; exit 0; }
echo "MODULE 10 (${1:-exercise}): FAIL (you said: $ans)"; exit 1
