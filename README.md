<!--
# SPDX-FileCopyrightText: 2026  IMAGIN sp. z o.o.
# SPDX-FileContributor: Marcin Engelmann <mengelmann@octivi.com>
# SPDX-License-Identifier: MIT
#
# This file is part of the configuration created by Octivi's DevOps team.
# Details at https://octivi.com/devops
-->

# CoreDNS packages for Debian and Ubuntu

[![GitHub Releases](https://img.shields.io/github/v/release/octivi/coredns-deb?sort=semver)](https://github.com/octivi/coredns-deb/releases)
[![License: MIT](https://img.shields.io/github/license/octivi/coredns-deb)](https://choosealicense.com/licenses/mit/)
[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-yellow.svg)](https://conventionalcommits.org/)
[![Semantic Versioning](https://img.shields.io/badge/SemVer-2.0.0-blue)](https://semver.org/spec/v2.0.0.html)

This independent package redistributes the **unmodified CoreDNS executable**
with a system account, a systemd unit, and a starter configuration. Octivi
packages the upstream executable without recompiling it. These packages are
distributed outside the Debian and Ubuntu archives and do not use Debian's
source build process. [CoreDNS upstream releases](https://github.com/coredns/coredns/releases)

The same package works on Debian 13 and Ubuntu 26.04 LTS for each supported
architecture, `amd64` and `arm64`. Debian tracks its own packaging effort in a
report first filed as an RFP in 2017 and later marked as an ITP.
[Debian bug #880676](https://bugs.debian.org/880676)

## Install

Download the package and `SHA256SUMS`. Choose the architecture reported by
`dpkg --print-architecture`. [GitHub Releases](https://github.com/octivi/coredns-deb/releases)

```sh
sha256sum --check --ignore-missing SHA256SUMS
sudo apt install ./coredns_1.15.0-0octivi1_amd64.deb
```

The install creates a `coredns` system account and leaves activation to the
administrator. The starter `/etc/coredns/Corefile` serves only a local test zone
on `127.0.0.1:1053`. Edit the Corefile to set the listeners and DNS zones for
your deployment. To enable the service at boot and start it now:

```sh
sudo systemctl enable --now coredns.service
dig @127.0.0.1 -p 1053 localhost. A
```

The systemd sandbox makes the filesystem read-only. Plugins can write state to `/var/lib/coredns`.
To allow writes to another existing directory, add `ReadWritePaths=` with
`systemctl edit coredns.service` and give the `coredns` account write permission to that directory.

During an update, dpkg preserves local edits to the Corefile. The package
requests a restart only when the systemd unit is both enabled and running.
A service that is stopped, disabled, or masked is left in that state.

`apt remove coredns` keeps the Corefile. `apt purge coredns` removes the packaged
Corefile. The system account and service data under `/var/lib/coredns` are kept
in both cases. Upgrades are supported between releases of this package.
Migrations from `coredns/deployment` or manual installations are outside its scope.

## Build a package

Use Debian 13 or Ubuntu 26.04 with Bash, `ca-certificates`, `curl`, `dpkg`, `file`, `golang-go`,
`python3`, and the standard GNU tools. Run the build as an ordinary user.

```sh
export DEBFULLNAME='Jane Example'
export DEBEMAIL=jane@example.org
export DEB_PACKAGE_SUFFIX=octivi
./scripts/build-deb -t v1.15.0 -a amd64
./scripts/build-deb -t v1.15.0 -a arm64
```

`DEBFULLNAME` and `DEBEMAIL` set the maintainer in the package metadata and changelog.
`DEB_PACKAGE_SUFFIX` sets the text between `-0` and the packaging revision in
the version, for example `1.15.0-0octivi1`. GitHub Actions supplies all three values.
[Packaging workflow](.github/workflows/packages.yml)

The script checks the upstream archive's published SHA-256 and confirms the
ELF architecture before packaging. It then verifies that the executable in the
finished package matches the one from the archive and records its provenance in
`/usr/share/doc/coredns/upstream.txt`. The output is written to `dist/`. Use
`-o` for another directory or `-r` for a new packaging revision of the same
upstream version.

Go reads the executable's build metadata and retrieves license files from the exact Go toolchain and
module versions used upstream. The script checks the module checksums against those embedded in the
executable. The downloaded sources serve only to collect license information.

## Release automation

The packaging workflow checks the upstream GitHub Releases API hourly for
stable releases published from `v1.15.0` onward. Its manual trigger accepts an
explicit upstream tag and packaging revision for a backfill or a packaging fix. Publishing runs from
the default branch. The workflow tests both architectures on Debian 13 and
Ubuntu 26.04, then uploads both packages and `SHA256SUMS` to a draft before
publishing it. A failed publication deletes its draft and partial uploads.
If the run is interrupted before cleanup, the next release run removes the
abandoned draft. Pull requests run the package tests without publishing.
[GitHub Actions workflow](.github/workflows/packages.yml)

The Ubuntu jobs exercise the service with a running systemd manager. The
Debian container jobs exercise dpkg and DNS without a systemd manager.

## License

The build and release tooling and this repository's documentation are licensed under the
[MIT License](LICENSE). Octivi's files in `packaging/`, including the Corefile, systemd unit, and
maintainer scripts, are licensed under the [Apache License 2.0](LICENSES/Apache-2.0.txt).

The `.deb` redistributes the original CoreDNS executable under its
[upstream Apache-2.0 license](https://github.com/coredns/coredns/blob/master/LICENSE). The code
linked into that executable retains its own licenses. `/usr/share/doc/coredns/copyright` contains
the upstream license text, Octivi's copyright notice, and license notices for bundled components.
