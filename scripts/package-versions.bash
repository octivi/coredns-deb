# SPDX-FileCopyrightText: 2026  IMAGIN sp. z o.o.
# SPDX-FileContributor: Marcin Engelmann <mengelmann@octivi.com>
# SPDX-License-Identifier: MIT
#
# This file is part of the configuration created by Octivi's DevOps team.
# Details at https://octivi.com/devops
# shellcheck shell=bash

readonly upstream_version_pattern='[0-9]+\.[0-9]+\.[0-9]+'
readonly revision_pattern='[1-9][0-9]*'
readonly packaging_suffix='-0octivi'
# shellcheck disable=SC2034 # Used by scripts that select an upstream tag.
readonly stable_tag_pattern="^v${upstream_version_pattern}\$"
readonly package_version_pattern="^${upstream_version_pattern}${packaging_suffix}${revision_pattern}\$"
readonly package_tag_pattern="^v${package_version_pattern#^}"

published_package_tags() {
  jq -c --arg pattern "${package_tag_pattern}" '
    [.[] | select(.draft == false and .prerelease == false and (.tag_name | test($pattern; "s"))) | .tag_name]
  '
}
