# SPDX-License-Identifier: Apache-2.0
import threading
import time


class Counter:
    def __init__(self):
        self.n = 0
        self._lock = threading.Lock()  # one lock for the object's lifetime

    def add(self):
        with self._lock:
            cur = self.n
            time.sleep(0)
            self.n = cur + 1


def count_parallel(threads=8, per=200):
    c = Counter()

    def work():
        for _ in range(per):
            c.add()

    ts = [threading.Thread(target=work) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return c.n
