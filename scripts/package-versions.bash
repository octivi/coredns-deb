# SPDX-FileCopyrightText: 2026  IMAGIN sp. z o.o.
# SPDX-FileContributor: Marcin Engelmann <mengelmann@octivi.com>
# SPDX-License-Identifier: MIT
#
# Part of the coredns-deb project https://github.com/octivi/coredns-deb
# Maintained by Octivi's DevOps team https://octivi.com/devops

# shellcheck shell=bash
# shellcheck disable=SC2034 # Callers use the suffix and version patterns.

readonly upstream_version_pattern='[0-9]+\.[0-9]+\.[0-9]+'
readonly revision_pattern='[1-9][0-9]*'
readonly suffix_pattern='[A-Za-z0-9+.]+'
readonly managed_tag_pattern="^v${upstream_version_pattern}-0${suffix_pattern}${revision_pattern}\$"
readonly stable_tag_pattern="^v${upstream_version_pattern}\$"

configure_package_versions() {
  local suffix="${DEB_PACKAGE_SUFFIX:-}" escaped_suffix
  if [[ ! "${suffix}" =~ ^${suffix_pattern}$ || "${suffix}" == *..* ]]; then
    printf '%s\n' 'Set DEB_PACKAGE_SUFFIX to a nonempty value using letters, digits, plus signs, or single periods.' >&2
    return 2
  fi

  escaped_suffix="${suffix//./[.]}"
  escaped_suffix="${escaped_suffix//+/[+]}"
  readonly packaging_suffix="-0${suffix}"
  readonly package_version_pattern="^${upstream_version_pattern}-0${escaped_suffix}${revision_pattern}\$"
  readonly package_tag_pattern="^v${package_version_pattern#^}"
}

published_package_tags() {
  jq -c --arg pattern "${package_tag_pattern}" '
    [.[] | select(.draft == false and .prerelease == false and (.tag_name | test($pattern; "s"))) | .tag_name]
  '
}
