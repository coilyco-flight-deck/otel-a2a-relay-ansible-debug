# o2r coupling - observability, not critical path

How tightly is this debugger wired to o2r? The short answer: **o2r is the witness layer, not the engine.** The debugging mechanics produce a diff with the relay dead. o2r is the telemetry strapped to that engine, which is exactly the role o2r is meant to play.

This note exists because the README says "the point is the channel, not the probe battery," and that line is easy to misread as "o2r is in the runtime critical path." It is not. **Deliverable** and **runtime critical path** are different axes, and o2r sits on the first, not the second.

## The post is the last thing that happens

`scripts/step.py` runs six steps in order:

1. Run the probe exactly once.
2. Save the raw capture (`raw/NNNN.{cmd,out}`, gitignored).
3. Normalize the saved raw via `jc` (drop volatile fields).
4. Anonymize normalized into the public tier (scrub IPs, FQDNs, named ids).
5. Diff the public tier vs baseline.
6. `o2r_post` the `{command_id, diff}`.

Steps 1-5 are pure local Python. The only o2r touch is step 6, dead last. Kill the relay mid-session and you keep every artifact on disk under `outputs/<src>__<tgt>/`. You lose the broadcast, not the work. That non-destructive failure mode is the signature of an observability sink rather than a dependency.

## The one real coupling is setup-time, not pipeline-time

`step.py` opens with `d.active_channel()`, which reads `.session`. That file only exists if `scripts/session.py start` reached the relay once to open a channel and get an id to post against. So o2r has to be up **at session open**. Once `.session` exists, the probe pipeline runs end to end regardless of whether the relay is still alive - it just fails the final post.

So the dependency is "o2r up once, to mint a channel id," not "o2r up for every probe."

## Where it is more than observability is teleological, not runtime

The relay's existence is **why** the architecture has its shape. The whole public-tier discipline - capture-once, parse-thrice, fail-closed when a command has no parser - only earns its keep because the output gets broadcast to a shared channel that a human or another agent is watching.

Remove o2r and the `public/` tier is dead weight. You would diff `normalized/` locally and skip anonymization entirely, because there is no longer an audience the scrub protects. So o2r does not drive the debugging. It justifies the rigor of it.

## Practical consequence

- **Relay down at session open** - you cannot start a session (no channel id). Fix the relay or debug raw and post later by hand.
- **Relay down mid-session** - keep probing. Artifacts land on disk. The posts fail, the diffs do not. Re-post from `public/current.yml` once the relay is back.
- **Reading a session** - the channel is the convenient live view, but `outputs/` is the source of truth on the box that ran the play.

## See also

- [README.md](../README.md) - mental model and usage.
- [AGENTS.md](../AGENTS.md) - hard rules for agents working here.
