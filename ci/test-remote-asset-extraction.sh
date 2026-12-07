#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
temp_dir="$(mktemp -d)"
trap 'rm -rf "${temp_dir}"' EXIT

source_dir="${temp_dir}/source"
destination_dir="${temp_dir}/destination"
archive_path="${destination_dir}/fish-setup.tar.gz"

mkdir -p \
  "${source_dir}/fish" \
  "${source_dir}/fontconfig" \
  "${source_dir}/llm/skills/orca-computer-use" \
  "${destination_dir}/llm/skills/computer-use"

cp "${repo_dir}/install-remote-setup-assets.sh" "${source_dir}/"
printf '#!/usr/bin/env bash\n' >"${source_dir}/setup-fish.sh"
printf '#!/usr/bin/env bash\n' >"${source_dir}/install-llm-agents-helpers.sh"
printf 'new\n' >"${source_dir}/fontconfig/50-terminal-nerd-font.conf"
printf 'new\n' >"${source_dir}/llm/skills/orca-computer-use/SKILL.md"
ln -s orca-computer-use "${source_dir}/llm/skills/computer-use"

printf 'stale\n' >"${destination_dir}/llm/skills/computer-use/old-file"
printf 'preserve\n' >"${destination_dir}/unmanaged-file"
mkdir -p "${destination_dir}/fontconfig"
printf 'preserve\n' >"${destination_dir}/fontconfig/unmanaged.conf"

tar -C "${source_dir}" -czf "${archive_path}" \
  install-remote-setup-assets.sh setup-fish.sh install-llm-agents-helpers.sh \
  fish fontconfig llm

tar -xOzf "${archive_path}" install-remote-setup-assets.sh |
  bash -s -- "${archive_path}" "${destination_dir}"

[[ -L "${destination_dir}/llm/skills/computer-use" ]]
[[ "$(readlink "${destination_dir}/llm/skills/computer-use")" == "orca-computer-use" ]]
[[ -f "${destination_dir}/llm/skills/orca-computer-use/SKILL.md" ]]
[[ ! -e "${destination_dir}/llm/skills/computer-use/old-file" ]]
[[ "$(cat "${destination_dir}/unmanaged-file")" == "preserve" ]]
[[ "$(cat "${destination_dir}/fontconfig/unmanaged.conf")" == "preserve" ]]
[[ -f "${archive_path}" ]]
