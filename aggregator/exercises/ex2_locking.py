# SPDX-License-Identifier: Apache-2.0
"""EXERCISE 2: incorrect locking.
Per-device totals must add up. There is a lock in add(). Why does it not help?"""
import threading
import time


class Totals:
    def __init__(self):
        self.data = {}

    def add(self, key, value):
        with threading.Lock():
            cur = self.data.get(key, 0)
            time.sleep(0)
            self.data[key] = cur + value


def total_parallel(threads=8, per=200):
    t = Totals()

    def work():
        for _ in range(per):
            t.add("dev0", 1)

    ts = [threading.Thread(target=work) for _ in range(threads)]
    for x in ts:
        x.start()
    for x in ts:
        x.join()
    return t.data["dev0"]
