#!/usr/bin/python3
# SPDX-FileCopyrightText: 2026  IMAGIN sp. z o.o.
# SPDX-FileContributor: Marcin Engelmann <mengelmann@octivi.com>
# SPDX-License-Identifier: MIT
#
# Part of the coredns-deb project https://github.com/octivi/coredns-deb
# Maintained by Octivi's DevOps team https://octivi.com/devops

import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


NOTICE_FILE = re.compile(r"(?:licen[cs]es?|copying|notice|copyright|patents)(?:[._-].+)?", re.I)
LICENSE_FILE = re.compile(r"(?:licen[cs]es?|copying)(?:[._-].+)?", re.I)


def go(*args, toolchain="local"):
    env = dict(os.environ, GOTOOLCHAIN=toolchain, GOWORK="off")
    return subprocess.check_output(["go", *args], env=env, text=True)


def download_modules(versions, toolchain):
    # go mod download emits consecutive JSON objects, rather than a JSON array.
    output = go("mod", "download", "-json", *versions, toolchain=toolchain).strip()
    decoder = json.JSONDecoder()
    while output:
        module, end = decoder.raw_decode(output)
        yield module
        output = output[end:].lstrip()


def is_notice(path):
    return (
        NOTICE_FILE.fullmatch(path.name)
        and path.suffix.lower() not in {".go", ".yml", ".yaml"}
        and all(part != "testdata" and not part.startswith(".") for part in path.parts)
    )


def module_notices(module):
    version = f"{module['Path']}@{module['Version']}"
    found_license = False
    with ZipFile(module["Zip"]) as archive:
        for name in sorted(archive.namelist()):
            path = PurePosixPath(name.removeprefix(f"{version}/"))
            if not name.endswith("/") and is_notice(path):
                found_license |= bool(LICENSE_FILE.fullmatch(path.name))
                yield f"{version}/{path}", archive.read(name)
    if not found_license:
        raise ValueError(f"No license file found for {version}.")


def toolchain_notices(toolchain):
    goroot = Path(go("env", "GOROOT", toolchain=toolchain).strip())
    yield f"Go {toolchain.removeprefix('go')}/LICENSE", (goroot / "LICENSE").read_bytes()
    paths = [goroot / "PATENTS"]
    paths.extend(sorted((goroot / "src/vendor").rglob("*")))
    for path in paths:
        relative = path.relative_to(goroot)
        if is_notice(relative) and path.is_file():
            yield f"Go {toolchain.removeprefix('go')}/{relative}", path.read_bytes()


def collect(tag, executable):
    # The first line is available on bootstrap Go releases without -json support.
    toolchain = go("version", "-m", executable).splitlines()[0].rsplit(": ", 1)[-1]
    if not re.fullmatch(r"go[0-9]+\.[0-9]+\.[0-9]+", toolchain):
        raise ValueError(f"Unexpected Go version in {executable}.")
    build = json.loads(go("version", "-m", "-json", executable, toolchain=toolchain))
    upstream = f"{build['Main']['Path']}@{tag}"
    versions = {upstream: None}
    for dependency in build["Deps"]:
        module = dependency.get("Replace", dependency)
        versions[f"{module['Path']}@{module['Version']}"] = module["Sum"]

    notices = {}
    for module in download_modules(list(versions), toolchain):
        version = f"{module['Path']}@{module['Version']}"
        expected_sum = versions.pop(version)
        if expected_sum is not None and module["Sum"] != expected_sum:
            raise ValueError(f"Module checksum does not match the executable for {version}.")
        for name, contents in module_notices(module):
            notices.setdefault(contents, []).append(name)
    if versions:
        raise ValueError(f"Missing downloaded modules: {', '.join(versions)}")

    for name, contents in toolchain_notices(toolchain):
        notices.setdefault(contents, []).append(name)

    for contents, names in notices.items():
        sys.stdout.buffer.write("\n".join(names).encode("utf-8") + b"\n\n" + contents + b"\n\n")


if __name__ == "__main__":
    try:
        collect(*sys.argv[1:])
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Could not collect CoreDNS licenses: {error}")
