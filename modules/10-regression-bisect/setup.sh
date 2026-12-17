#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Build a throwaway repo with 12 commits. One of them breaks the build. Find it with git bisect.
#   modules/10-regression-bisect/setup.sh /tmp/bisect-ex
set -euo pipefail
D=${1:-/tmp/bisect-ex}
rm -rf "$D"; mkdir -p "$D"; cd "$D"
git init -q -b main
git config user.name ex; git config user.email ex@example.com
cat > ring.c <<'C'
#include <stdio.h>
#include <string.h>
int main(void)
{
    char in[7] = "abcdefg", ring[16] = {0}, out[8] = {0};
    int head = 12;                                /* write 7 bytes, wrapping past the end of 16 */
    for (int i = 0; i < 7; i++)
        ring[(head + i) & 15] = in[i];
    for (int i = 0; i < 7; i++)
        out[i] = ring[(head + i) & 15];
    puts(out);
    return strcmp(out, "abcdefg") != 0;
}
C
cat > test.sh <<'S'
#!/usr/bin/env bash
gcc -Wall -o ring ring.c && ./ring >/dev/null
S
chmod +x test.sh
git add -A; git commit -qm "ring demo works"
for i in 1 2 3 4 5; do echo "// note $i" >> ring.c; git commit -qam "comment $i"; done
sed -i.bak 's/out\[i\] = ring\[(head + i) & 15\]/out[i] = ring[(head + i) \& 14]/' ring.c && rm -f ring.c.bak
git commit -qam "cleanup: tighten ring index mask"
for i in 6 7 8 9 10 11; do echo "// note $i" >> ring.c; git commit -qam "comment $i"; done
echo "built $D with $(git rev-list --count HEAD) commits. ./test.sh fails at HEAD."
echo "next: cd $D && git bisect start HEAD \$(git rev-list --max-parents=0 HEAD) && git bisect run ./test.sh"
