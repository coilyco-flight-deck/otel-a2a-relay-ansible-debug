# Dependencies for otel-a2a-relay-ansible-debug.
#
#   ward pkg brew bundle         install everything below (idempotent, audited)
#   ward pkg brew bundle check   answer "are deps satisfied?" without installing
#
# or via the gate: `ward exec deps` / `ward exec check` (-> make -> the above).

brew "jc"          # parse probe output (ping/traceroute/dig) into JSON
brew "yq"          # read parser specs as JSON (yq -o=json)
brew "ansible"     # the localhost playbook runner
brew "tailscale"   # tailnet reachability probes (tailscale ping/status)

# python3 is assumed present on PATH. Uncomment for a brew-managed interpreter:
# brew "python@3.13"

# o2r (otel-a2a-relay-cli) has no public tap yet - install from a release asset:
#   https://forgejo.coilysiren.me/coilyco-flight-deck/otel-a2a-relay-cli
