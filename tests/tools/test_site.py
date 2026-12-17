# SPDX-License-Identifier: Apache-2.0
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def test_site_page_matches_its_sources():
    """site/index.html is generated. If this fails: python3 tools/build_site.py"""
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_site.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_site_has_no_external_requests_besides_links():
    html = open(os.path.join(ROOT, "site", "index.html")).read()
    assert "<script src=" not in html and "<link rel=\"stylesheet\"" not in html
