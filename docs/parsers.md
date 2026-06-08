# Parsers - normalize / anonymize rationale

Each `parsers/<id>.yml` defines a command-id's **normalize** (raw stdout to a stable doc) and **anonymize** (to the public tier posted to o2r) rules. `step.py` halts on a missing parser - the manual-first gate. This file holds the reasoning the YAML no longer inlines. See [README.md](../README.md#the-parser-layer-is-a-manual-first-gate).

## Registry batteries

`_registry.yml` maps command-id to file + normalizer + `desc` (the purpose stamped into each public output). The probes group into batteries:

- **Recovery** (`site.yml` order) - ping, traceroute, dig, nc-ssh, nc-api, ssh-exec, kubectl-readyz, kubectl-pods. Post-power-cycle path + control-plane check: run after a reboot, bless when green. ssh-exec is THE signal (Tailscale SSH back). kubectl-* confirm the front-proxy recovered / Bad Gateway cleared - agent runs hit the `Bash(kubectl:*)` deny gate (9KP5), human runs do not.
- **On-box root-cause** (C1-onbox-rootcause, 9KP5) - k3s-service, k3s-journal, host-pressure, recent-reboots. Diagnoses the flapping-502 on the box.
- **Loopback / hairpin** (HDBF) - tailscale-ping (DIRECT vs RELAYED-via-DERP), nc-hairpin (nc the public WAN path from inside the LAN; timed-out = no hairpin NAT).
- nc-ssh (:22), nc-api (:6443), nc-hairpin share `nc-zv.yml`; the id keys the capture. Un-parsed until authored (step.py halts): getent.

## normalize.text parsers

`jc` has no parser, so `normalize.text: true` structures lines + rc. All keep `ip_scrub: true` (backstop) with an empty `redact` - the framework name-scrub blanks friendly host/user names.

- **k3s-service** - `systemctl status k3s`; Active/PID/since lines carry the restart story. Container-shim ids + since-timestamp survive (#3), keep local.
- **k3s-journal** - `journalctl -u k3s --since '-30min'`, grep apiserver|etcd|oom|panic. Highest-leak surface: timestamps, pod UIDs, container SHAs survive (#3). Review raw before any bless + repost.
- **host-pressure** - `free` + `df` (`/`, `/var/lib/rancher`) + `uptime` in one `bash -lc`. OOM / etcd-disk-full: mem+swap, % used, load avg - friendly.
- **recent-reboots** - `last -x reboot shutdown`; reboot-loop vs one clean reboot. Wall-clock times survive (#3), keep local.
- **kubectl-readyz** - `kubectl get --raw=/readyz`; rc=0 + "readyz check passed" = healthy. Kube subsystem names only.
- **kubectl-pods** - `-o custom-columns` projects name/ready/phase/restarts. READY "true,false" = wedged container. Bools + counts only.
- **nc-zv** (nc-ssh / nc-api / nc-hairpin) - `nc -zv`; rc=0/"succeeded" = open, rc!=0 = filtered/closed. Host/IP blanked; port survives. o2r: open / timed-out / refused per port.
- **ssh-exec** - `ssh BatchMode ... true` emits nothing on success, so rc is the answer (0 = SSH back; !=0 = timeout/publickey/kex). Auth-method words survive - diagnosis, not secret. o2r: did exec succeed, else failure class.
- **tailscale-ping** - `tailscale ping`; "via DERP(...)" = RELAYED (hairpin failed), "via <ip>:<port>" = DIRECT. Region not sensitive. o2r: DIRECT vs RELAYED.

## jc parsers

Pipe raw through `jc`, then drop volatile fields so two healthy runs diff identically.

- **ping** (`jc --ping`) - drop `.responses[].time_ms` + the four `.round_trip_ms_*` (timing jitter). Redact `.destination_ip`, `.responses[].response_ip`. o2r: sent/received, loss %, reply-or-timeout per response - no addresses, no timing.
- **traceroute** (`jc --traceroute`) - drop `.hops[].probes[].rtt`. Redact `.destination_ip`, `.hops[].probes[].ip`, `.hops[].probes[].name`. Hop count + answered survive; addresses do not.
- **dig** (`jc --dig`) - drop volatile `.[].query_time/.when/.rcvd/.id/.server` (survives: status + answer counts). Redact `.[].question[].name`, `.[].answer[].name`, `.[].answer[].data`. o2r: did magicDNS resolve at all, no address.

## See also

- [README.md](../README.md) - mental model, manual-first gate, public tier.
- [docs/FEATURES.md](FEATURES.md) - inventory + the #3 anonymize-hardening gap.
