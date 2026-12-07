# Remote OpenCode symlink extraction fix

## Summary

Fixed repeated `setup-remote-opencode.sh` runs failing when an archived symlink, such as
`llm/skills/computer-use -> orca-computer-use`, conflicts with an existing remote directory.

The setup archive now includes `install-remote-setup-assets.sh`. The remote extracts the complete
archive into a staging directory, validates all expected assets, and only then replaces the
setup-managed roots. This allows a stale directory to be replaced by the intended symlink without
using tar's broad `--recursive-unlink` behavior. Unmanaged files outside those roots, including
other files under `fontconfig`, are preserved.

## Tests

- `ci/test-remote-asset-extraction.sh`: passed; reproduces the directory-to-symlink transition and
  verifies unmanaged files survive.
- `ci/test-remote-opencode-args.sh`: passed.
- `bash -n` for the changed shell scripts: passed.
- Pre-commit on the affected files with `yamlfmt` skipped: passed, including ShellCheck and shfmt.

## Full output

- `/home/jamesmit/.cache/opencode/tmp/opencode/remote-asset-test-final.log`
- `/home/jamesmit/.cache/opencode/tmp/opencode/remote-opencode-args-final.log`
- `/home/jamesmit/.cache/opencode/tmp/opencode/remote-opencode-precommit.log`
