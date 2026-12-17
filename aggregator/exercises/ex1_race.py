# SPDX-License-Identifier: Apache-2.0
"""EXERCISE 1: race condition.
Eight threads each add 200. The total must be 1600. Fix Counter, not the test.
Hint: what happens between reading self.n and writing it back?"""
import threading
import time


class Counter:
    def __init__(self):
        self.n = 0

    def add(self):
        cur = self.n
        time.sleep(0)  # a thread switch can land right here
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
