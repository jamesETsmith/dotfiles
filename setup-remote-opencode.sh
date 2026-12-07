#!/usr/bin/env bash
set -euo pipefail

SCRIPT_NAME="$(basename "$0")"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
FISH_LOCAL_CONFIG="${CONFIG_HOME}/fish/config.local.fish"
OPENCODE_CONFIG=""
OPENCODE_VERSION=""
SSH_PORT=""
IDENTITY_FILE=""
PROXY_JUMP=""
ASSUME_YES=0
DESTINATION=""
LOCAL_TEMP_DIR=""
REMOTE_TEMP_DIR=""
REMOTE_CONFIG_NAME=""
SSH_ARGS=()
SCP_ARGS=()
SHARED_SSH_ARGS=()

log() {
  printf '[%s] %s\n' "${SCRIPT_NAME}" "$*"
}

usage() {
  cat <<EOF
Usage: ${SCRIPT_NAME} [options] [user@]hostname

Options:
  -p, --port PORT              SSH port
  -i, --identity FILE          SSH identity file
  -J, --proxy-jump HOST        Connect through an SSH jump host
      --ssh-arg ARG            Pass an argument to both ssh and scp (repeatable)
      --opencode-config FILE   Local opencode.json or opencode.jsonc
      --fish-config FILE       Local config.local.fish
      --opencode-version VER   OpenCode version, such as 2.3.2
  -y, --yes                    Skip the confirmation prompt
  -h, --help                   Show this help
EOF
}

cleanup() {
  if [[ -n "${LOCAL_TEMP_DIR}" && -d "${LOCAL_TEMP_DIR}" ]]; then
    rm -rf "${LOCAL_TEMP_DIR}"
  fi

  if [[ -n "${REMOTE_TEMP_DIR}" ]]; then
    "${SSH_ARGS[@]}" "${DESTINATION}" bash -s -- "${REMOTE_TEMP_DIR}" <<'REMOTE'
set -euo pipefail
rm -rf -- "$HOME/$1"
REMOTE
  fi
}

fail() {
  log "$*"
  exit 1
}

validate_safe_value() {
  local label="$1"
  local value="$2"

  if [[ "${value}" == *$'\n'* || "${value}" == *$'\r'* ]]; then
    fail "${label} contains a control character."
  fi
}

parse_args() {
  while (($#)); do
    case "$1" in
      -p | --port)
        (($# >= 2)) || fail "$1 requires a value."
        SSH_PORT="$2"
        shift 2
        ;;
      -i | --identity)
        (($# >= 2)) || fail "$1 requires a value."
        IDENTITY_FILE="$2"
        shift 2
        ;;
      -J | --proxy-jump)
        (($# >= 2)) || fail "$1 requires a value."
        PROXY_JUMP="$2"
        shift 2
        ;;
      --ssh-arg)
        (($# >= 2)) || fail "$1 requires a value."
        SHARED_SSH_ARGS+=("$2")
        shift 2
        ;;
      --opencode-config)
        (($# >= 2)) || fail "$1 requires a value."
        OPENCODE_CONFIG="$2"
        shift 2
        ;;
      --fish-config)
        (($# >= 2)) || fail "$1 requires a value."
        FISH_LOCAL_CONFIG="$2"
        shift 2
        ;;
      --opencode-version)
        (($# >= 2)) || fail "$1 requires a value."
        OPENCODE_VERSION="$2"
        shift 2
        ;;
      -y | --yes)
        ASSUME_YES=1
        shift
        ;;
      -h | --help)
        usage
        exit 0
        ;;
      --)
        shift
        (($# == 1)) || fail "Expected one SSH destination."
        DESTINATION="$1"
        shift
        ;;
      -*)
        fail "Unknown option: $1"
        ;;
      *)
        [[ -z "${DESTINATION}" ]] || fail "Expected one SSH destination."
        DESTINATION="$1"
        shift
        ;;
    esac
  done
}

resolve_inputs() {
  local command_path
  local local_version

  [[ -n "${DESTINATION}" ]] || {
    read -r -p "SSH destination ([user@]hostname): " DESTINATION
  }
  [[ -n "${DESTINATION}" ]] || fail "SSH destination is required."

  if [[ -z "${OPENCODE_CONFIG}" ]]; then
    if [[ -f "${CONFIG_HOME}/opencode/opencode.json" ]]; then
      OPENCODE_CONFIG="${CONFIG_HOME}/opencode/opencode.json"
    elif [[ -f "${CONFIG_HOME}/opencode/opencode.jsonc" ]]; then
      OPENCODE_CONFIG="${CONFIG_HOME}/opencode/opencode.jsonc"
    else
      fail "No OpenCode config found at ${CONFIG_HOME}/opencode/opencode.json or ${CONFIG_HOME}/opencode/opencode.jsonc."
    fi
  fi

  [[ -f "${OPENCODE_CONFIG}" ]] || fail "OpenCode config is not a regular file: ${OPENCODE_CONFIG}"
  [[ -f "${FISH_LOCAL_CONFIG}" ]] || fail "Fish local config is not a regular file: ${FISH_LOCAL_CONFIG}"

  REMOTE_CONFIG_NAME="$(basename "${OPENCODE_CONFIG}")"
  [[ "${REMOTE_CONFIG_NAME}" == "opencode.json" || "${REMOTE_CONFIG_NAME}" == "opencode.jsonc" ]] || fail "OpenCode config must be named opencode.json or opencode.jsonc."

  if [[ -z "${OPENCODE_VERSION}" ]]; then
    command_path="$(command -v opencode || true)"
    [[ -n "${command_path}" ]] || fail "OpenCode is unavailable locally; pass --opencode-version."
    local_version="$(opencode --version)"
    OPENCODE_VERSION="${local_version##* }"
  fi

  OPENCODE_VERSION="${OPENCODE_VERSION#v}"
  [[ "${OPENCODE_VERSION}" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail "OpenCode version must look like 2.3.2."

  validate_safe_value "SSH destination" "${DESTINATION}"
  validate_safe_value "OpenCode config path" "${OPENCODE_CONFIG}"
  validate_safe_value "Fish config path" "${FISH_LOCAL_CONFIG}"
  validate_safe_value "SSH proxy jump" "${PROXY_JUMP}"
  for command_path in "${SHARED_SSH_ARGS[@]}"; do
    validate_safe_value "SSH argument" "${command_path}"
  done

  SSH_ARGS+=("${SHARED_SSH_ARGS[@]}")
  SCP_ARGS+=("${SHARED_SSH_ARGS[@]}")

  if [[ -n "${PROXY_JUMP}" ]]; then
    SSH_ARGS+=("-J" "${PROXY_JUMP}")
    SCP_ARGS+=("-J" "${PROXY_JUMP}")
  fi

  if [[ -n "${SSH_PORT}" ]]; then
    [[ "${SSH_PORT}" =~ ^[0-9]+$ ]] || fail "SSH port must be numeric."
    SSH_ARGS+=("-p" "${SSH_PORT}")
    SCP_ARGS+=("-P" "${SSH_PORT}")
  fi

  if [[ -n "${IDENTITY_FILE}" ]]; then
    [[ -f "${IDENTITY_FILE}" ]] || fail "SSH identity file is not a regular file: ${IDENTITY_FILE}"
    SSH_ARGS+=("-i" "${IDENTITY_FILE}")
    SCP_ARGS+=("-i" "${IDENTITY_FILE}")
  fi

  SSH_ARGS=(ssh "${SSH_ARGS[@]}")
  SCP_ARGS=(scp "${SCP_ARGS[@]}")
}

validate_local_setup() {
  local command_name
  local required_path
  local required_paths=(
    "install-remote-setup-assets.sh"
    "setup-fish.sh"
    "install-llm-agents-helpers.sh"
    "llm/AGENTS.md"
    "fish/config.fish"
    "fish/conf.d/path.fish"
    "fish/conf.d/rust-tools.fish"
    "fish/conf.d/uv.fish"
    "fish/conf.d/setup-hooks.fish"
    "fish/fish_variables.tide"
    "fontconfig/50-terminal-nerd-font.conf"
  )

  for command_name in ssh scp tar; do
    command -v "${command_name}" >/dev/null 2>&1 || fail "Required command not found: ${command_name}"
  done

  for required_path in "${required_paths[@]}"; do
    [[ -f "${SCRIPT_DIR}/${required_path}" ]] || fail "Required setup asset not found: ${SCRIPT_DIR}/${required_path}"
  done
}

check_remote() {
  "${SSH_ARGS[@]}" "${DESTINATION}" bash -s <<'REMOTE'
set -euo pipefail
printf 'Connected to %s (%s).\n' "$(hostname)" "$(uname -m)"
[[ "$(uname -s)" == "Linux" ]] || {
  printf 'Remote operating system is not Linux.\n' >&2
  exit 1
}
[[ -w "$HOME" ]] || {
  printf 'Remote home is not writable: %s\n' "$HOME" >&2
  exit 1
}
for command_name in bash curl base64 od sha512sum; do
  command -v "$command_name" >/dev/null 2>&1 || {
    printf '%s is required remotely.\n' "$command_name" >&2
    exit 1
  }
done
REMOTE
}

confirm_setup() {
  local answer

  printf '\nRemote setup summary:\n'
  printf '  Destination: %s\n' "${DESTINATION}"
  printf '  OpenCode version: %s\n' "${OPENCODE_VERSION}"
  printf '  OpenCode config: %s\n' "${OPENCODE_CONFIG}"
  printf '  Fish local config: %s\n\n' "${FISH_LOCAL_CONFIG}"

  if ((ASSUME_YES)); then
    return
  fi

  read -r -p "Continue with remote changes? [y/N] " answer
  [[ "${answer}" == "y" || "${answer}" == "Y" || "${answer}" == "yes" || "${answer}" == "YES" ]] || fail "Cancelled."
}

run_fish_setup() {
  local remote_setup_dir=".local/share/dotfiles"

  LOCAL_TEMP_DIR="$(mktemp -d)"
  chmod 700 "${LOCAL_TEMP_DIR}"

  tar -C "${SCRIPT_DIR}" -czf "${LOCAL_TEMP_DIR}/fish-setup.tar.gz" \
    install-remote-setup-assets.sh setup-fish.sh install-llm-agents-helpers.sh \
    fish fontconfig/50-terminal-nerd-font.conf llm

  "${SSH_ARGS[@]}" "${DESTINATION}" bash -s -- "${remote_setup_dir}" <<'REMOTE'
set -euo pipefail
mkdir -p -- "$HOME/$1"
chmod 700 -- "$HOME/$1"
REMOTE

  "${SCP_ARGS[@]}" "${LOCAL_TEMP_DIR}/fish-setup.tar.gz" "${DESTINATION}:${remote_setup_dir}/fish-setup.tar.gz"

  "${SSH_ARGS[@]}" "${DESTINATION}" bash -s -- "${remote_setup_dir}" <<'REMOTE'
set -euo pipefail
cd "$HOME/$1"
tar -xOzf fish-setup.tar.gz install-remote-setup-assets.sh |
  bash -s -- "$PWD/fish-setup.tar.gz" "$PWD"
rm -f fish-setup.tar.gz
bash setup-fish.sh
bash install-llm-agents-helpers.sh
REMOTE

  rm -rf "${LOCAL_TEMP_DIR}"
  LOCAL_TEMP_DIR=""
}

install_opencode() {
  "${SSH_ARGS[@]}" "${DESTINATION}" bash -s -- "${OPENCODE_VERSION}" <<'REMOTE'
set -euo pipefail
version="$1"
opencode_bin="$HOME/.local/bin/opencode"

if [[ -x "$opencode_bin" ]] && [[ "$("$opencode_bin" --version 2>/dev/null)" == *"$version" ]]; then
  printf 'OpenCode %s is already installed at %s.\n' "$version" "$opencode_bin"
  exit 0
fi

case "$(uname -m)" in
  x86_64 | amd64) arch="x64" ;;
  aarch64 | arm64) arch="arm64" ;;
  *)
    printf 'Unsupported architecture for OpenCode: %s\n' "$(uname -m)" >&2
    exit 1
    ;;
esac

target="linux-$arch"
if [[ "$arch" == "x64" ]] && ! grep -qwi avx2 /proc/cpuinfo 2>/dev/null; then
  target="$target-baseline"
fi
if [[ -f /etc/alpine-release ]] || { command -v ldd >/dev/null 2>&1 && ldd --version 2>&1 | grep -qi musl; }; then
  target="$target-musl"
fi

metadata=""
for scope in "@opencode" "@opencode-ai"; do
  if metadata="$(curl -fsSL "https://registry.npmjs.org/${scope}%2fcli-${target}/${version}")"; then
    break
  fi
  metadata=""
done
[[ -n "$metadata" ]] || {
  printf 'OpenCode %s is not published for %s.\n' "$version" "$target" >&2
  exit 1
}

tarball="$(printf '%s' "$metadata" | sed -n 's/.*"tarball":"\([^"]*\)".*/\1/p')"
integrity="$(printf '%s' "$metadata" | sed -n 's/.*"integrity":"sha512-\([^"]*\)".*/\1/p')"
[[ "$tarball" == https://registry.npmjs.org/* && -n "$integrity" ]] || {
  printf 'Could not resolve the OpenCode package tarball and checksum.\n' >&2
  exit 1
}
checksum="$(printf '%s' "$integrity" | base64 -d | od -An -v -tx1 | tr -d ' \n')"
[[ "$checksum" =~ ^[0-9a-f]{128}$ ]] || {
  printf 'Could not decode the OpenCode package checksum.\n' >&2
  exit 1
}

download_dir="$(mktemp -d)"
trap 'rm -rf "$download_dir"' EXIT
curl -fL "$tarball" -o "$download_dir/opencode.tgz"
printf '%s  %s\n' "$checksum" "$download_dir/opencode.tgz" | sha512sum -c -
tar -xzf "$download_dir/opencode.tgz" -C "$download_dir"

mkdir -p "$HOME/.local/bin"
install -m 755 -- "$download_dir/package/bin/opencode" "${opencode_bin}.new.$$"
mv -f -- "${opencode_bin}.new.$$" "$opencode_bin"
"$opencode_bin" --version
REMOTE
}

copy_configs() {
  REMOTE_TEMP_DIR=".remote-opencode-config.$(date -u +%Y%m%dT%H%M%SZ).$$"

  "${SSH_ARGS[@]}" "${DESTINATION}" bash -s -- "${REMOTE_TEMP_DIR}" <<'REMOTE'
set -euo pipefail
umask 077
mkdir -p -- "$HOME/$1"
chmod 700 -- "$HOME/$1"
REMOTE

  "${SCP_ARGS[@]}" "${OPENCODE_CONFIG}" "${DESTINATION}:${REMOTE_TEMP_DIR}/${REMOTE_CONFIG_NAME}"
  "${SCP_ARGS[@]}" "${FISH_LOCAL_CONFIG}" "${DESTINATION}:${REMOTE_TEMP_DIR}/config.local.fish"

  "${SSH_ARGS[@]}" "${DESTINATION}" bash -s -- "${REMOTE_TEMP_DIR}" "${REMOTE_CONFIG_NAME}" <<'REMOTE'
set -euo pipefail
staging_dir="$HOME/$1"
config_name="$2"
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
opencode_dir="$config_home/opencode"
fish_dir="$config_home/fish"
timestamp="$(date -u +%Y%m%dT%H%M%SZ)"

umask 077
mkdir -p "$opencode_dir" "$fish_dir"
chmod 700 "$opencode_dir" "$fish_dir"

install_private_file() {
  source_path="$1"
  destination_path="$2"
  temporary_path="${destination_path}.new.$$"

  if [[ -e "$destination_path" ]]; then
    backup_path="${destination_path}.backup-${timestamp}"
    cp -p -- "$destination_path" "$backup_path"
    chmod 600 "$backup_path"
    printf 'Backup: %s\n' "$backup_path"
  fi

  install -m 600 -- "$source_path" "$temporary_path"
  mv -f -- "$temporary_path" "$destination_path"
}

if [[ "$config_name" == "opencode.json" ]]; then
  obsolete_config="$opencode_dir/opencode.jsonc"
else
  obsolete_config="$opencode_dir/opencode.json"
fi

if [[ -e "$obsolete_config" ]]; then
  backup_path="${obsolete_config}.backup-${timestamp}"
  cp -p -- "$obsolete_config" "$backup_path"
  chmod 600 "$backup_path"
  rm -f -- "$obsolete_config"
  printf 'Backup: %s\n' "$backup_path"
fi

install_private_file "$staging_dir/$config_name" "$opencode_dir/$config_name"
install_private_file "$staging_dir/config.local.fish" "$fish_dir/config.local.fish"
rm -rf -- "$staging_dir"
REMOTE
  REMOTE_TEMP_DIR=""
}

verify_setup() {
  "${SSH_ARGS[@]}" "${DESTINATION}" bash -s -- "${REMOTE_CONFIG_NAME}" "${OPENCODE_VERSION}" <<'REMOTE'
set -euo pipefail
config_name="$1"
expected_version="$2"
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
opencode_path="$config_home/opencode/$config_name"
fish_path="$config_home/fish/config.local.fish"
opencode_bin="$HOME/.local/bin/opencode"

[[ -x "$opencode_bin" ]]
[[ "$($opencode_bin --version)" == *"$expected_version" ]]
[[ -f "$opencode_path" && -f "$fish_path" ]]
[[ -L "$HOME/.agents/AGENTS.md" && -L "$HOME/.agents/skills" ]]
[[ "$(readlink -f "$HOME/.agents/AGENTS.md")" == "$HOME/.local/share/dotfiles/llm/AGENTS.md" ]]
[[ "$(readlink -f "$HOME/.agents/skills")" == "$HOME/.local/share/dotfiles/llm/skills" ]]
[[ "$(stat -c '%a' "$opencode_path")" == "600" ]]
[[ "$(stat -c '%a' "$fish_path")" == "600" ]]

printf 'Remote host: %s\n' "$(hostname)"
printf 'OpenCode: %s (%s)\n' "$($opencode_bin --version)" "$opencode_bin"
printf 'OpenCode config: %s (600)\n' "$opencode_path"
printf 'Fish local config: %s (600)\n' "$fish_path"
printf 'LLM helpers: %s\n' "$HOME/.agents"
REMOTE
}

main() {
  trap cleanup EXIT
  parse_args "$@"
  resolve_inputs
  validate_local_setup
  check_remote
  confirm_setup
  run_fish_setup
  install_opencode
  copy_configs
  verify_setup
  trap - EXIT
  log "Remote OpenCode setup complete."
}

main "$@"
