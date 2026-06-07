#!/bin/bash
# Post-power-cycle recovery battery for kai-server. Run AFTER reboot from repo root.
# Resolves target from SSM, opens an o2r channel, runs the battery (public tier only).
set -euo pipefail
cd "$(dirname "$0")/.."

export DBG_SOURCE="${DBG_SOURCE:-kais-macbook-pro}"
export DBG_TARGET="${DBG_TARGET:-kai-server}"

# Resolve the target tailnet address from SSM unless already set. SecureString,
# so decrypt; the literal stays out of the repo and the shell history.
if [ -z "${DBG_TARGET_ADDR:-}" ]; then
  DBG_TARGET_ADDR="$(coily ops aws ssm get-parameter \
    --name /coilysiren/kai-server/tailnet-fqdn --with-decryption \
    --query Parameter.Value --output text)"
  export DBG_TARGET_ADDR
fi
[ -n "$DBG_TARGET_ADDR" ] || { echo "could not resolve DBG_TARGET_ADDR from SSM" >&2; exit 1; }

echo ">> source=$DBG_SOURCE target=$DBG_TARGET (addr resolved, not echoed)"
scripts/session.py start
ansible-playbook site.yml
echo ">> battery complete. Review the o2r channel, then bless green probes: scripts/bless.py <id>"
