#!/usr/bin/env python3
"""Check release archive layout; optionally run checks from an isolated copy."""

import argparse
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def check(path, run_check, run_doc):
    with ZipFile(path) as archive:
        names = archive.namelist()
        if not names or archive.testzip() is not None:
            raise ValueError(f"{path}: empty or corrupt archive")
        roots = {PurePosixPath(name).parts[0] for name in names}
        if len(roots) != 1:
            raise ValueError(f"{path}: expected exactly one package directory")
        root = roots.pop()
        files = set(names)
        if len(files) != len(names):
            raise ValueError(f"{path}: duplicate ZIP entries")
        for name in names:
            parts = PurePosixPath(name).parts
            if name.startswith("/") or ".." in parts or "\\" in name:
                raise ValueError(f"{path}: unsafe path {name}")
        for required in (f"{root}/build.lua", f"{root}/README.md", f"{root}/LICENSE"):
            if required not in files:
                raise ValueError(f"{path}: missing {required}")
        if any(name.startswith(f"{root}/{root}/") for name in names) and root != "osglecture":
            raise ValueError(f"{path}: duplicate package directory")
        if any(name.endswith("/collection-build.lua") for name in names):
            raise ValueError(f"{path}: collection build helper included")
        if root == "osglecture":
            if f"{root}/osglecture/README.md" in files:
                raise ValueError(f"{path}: duplicate bundle README")
            readme = archive.read(f"{root}/README.md").decode("utf-8")
            if "](../examples/" in readme:
                raise ValueError(f"{path}: bundle README has broken example links")
            configs = [f"{root}/{part}/build.lua" for part in
                       ("osglecture", "osgdocmk", "manual-src")]
        else:
            configs = [f"{root}/build.lua"]
        for config in configs:
            if config not in files:
                raise ValueError(f"{path}: missing {config}")
            text = archive.read(config).decode("utf-8")
            if 'dofile("../build.lua")' in text or "collection-build.lua" in text:
                raise ValueError(f"{path}: repository build dependency in {config}")
            if root != "osglecture":
                for dependencies in re.findall(r"(?:checkdeps|typesetdeps)\s*=\s*\{(.*?)\}",
                                               text, re.DOTALL):
                    if re.search(r'["\']\.\./', dependencies):
                        raise ValueError(f"{path}: external sibling dependency in {config}")
            if "insert-pdf-tags.lua" in text:
                helper = str(PurePosixPath(config).parent / "support/insert-pdf-tags.lua")
                if helper not in files:
                    raise ValueError(f"{path}: missing test helper {helper}")
        if run_check or run_doc:
            with tempfile.TemporaryDirectory(prefix="ctan-package-") as temp:
                archive.extractall(temp)
                package = Path(temp) / root
                for target, enabled in (("check", run_check), ("doc", run_doc)):
                    if enabled:
                        subprocess.run(["l3build", target], cwd=package, check=True)
        print(f"{path}: OK")


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true", help="run l3build check after extraction")
parser.add_argument("--doc", action="store_true", help="run l3build doc after extraction")
parser.add_argument("archives", nargs="+", type=Path)
args = parser.parse_args()
for archive_path in args.archives:
    check(archive_path, args.check, args.doc)
