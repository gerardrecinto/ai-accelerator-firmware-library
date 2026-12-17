# SPDX-License-Identifier: Apache-2.0
from django.db import models


class Sdk(models.Model):
    version = models.CharField(max_length=64, unique=True)
    mode = models.CharField(max_length=16)  # monorepo | multirepo
    created = models.CharField(max_length=32)
    promoted = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created", "-id"]

    @property
    def passed(self):
        runs = self.lane_runs.all()
        return bool(runs) and all(r.status == "pass" for r in runs)


class ComponentPin(models.Model):
    sdk = models.ForeignKey(Sdk, on_delete=models.CASCADE, related_name="pins")
    name = models.CharField(max_length=32)
    sha = models.CharField(max_length=64)
    version = models.CharField(max_length=16)
    abi = models.IntegerField()

    class Meta:
        unique_together = [("sdk", "name")]


class LaneRun(models.Model):
    sdk = models.ForeignKey(Sdk, on_delete=models.CASCADE, related_name="lane_runs")
    lane = models.CharField(max_length=16)
    status = models.CharField(max_length=8)
    seconds = models.FloatField(default=0)

    class Meta:
        unique_together = [("sdk", "lane")]
        indexes = [models.Index(fields=["lane", "status"])]


class Coverage(models.Model):
    sdk = models.ForeignKey(Sdk, on_delete=models.CASCADE, related_name="coverage")
    tool = models.CharField(max_length=16)  # gcc | llvm | qemu-func
    path = models.CharField(max_length=200)
    percent = models.FloatField()

    class Meta:
        unique_together = [("sdk", "tool", "path")]
