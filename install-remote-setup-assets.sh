#!/usr/bin/env bash
set -euo pipefail

archive_path="${1:?archive path is required}"
destination_dir="${2:?destination directory is required}"
staging_dir="$(mktemp -d "${destination_dir}/.setup-assets.XXXXXX")"
trap 'rm -rf -- "${staging_dir}"' EXIT

tar -xzf "${archive_path}" -C "${staging_dir}"

for asset in \
  install-remote-setup-assets.sh \
  setup-fish.sh \
  install-llm-agents-helpers.sh \
  fish \
  fontconfig/50-terminal-nerd-font.conf \
  llm; do
  [[ -e "${staging_dir}/${asset}" || -L "${staging_dir}/${asset}" ]] || {
    printf 'Setup archive is missing required asset: %s\n' "${asset}" >&2
    exit 1
  }
done

for asset in \
  install-remote-setup-assets.sh \
  setup-fish.sh \
  install-llm-agents-helpers.sh \
  fish \
  llm; do
  rm -rf -- "${destination_dir:?}/${asset}"
  mv -- "${staging_dir}/${asset}" "${destination_dir}/${asset}"
done

mkdir -p -- "${destination_dir}/fontconfig"
rm -f -- "${destination_dir}/fontconfig/50-terminal-nerd-font.conf"
mv -- \
  "${staging_dir}/fontconfig/50-terminal-nerd-font.conf" \
  "${destination_dir}/fontconfig/50-terminal-nerd-font.conf"
