# Research worker bootstrap · 29 November 2026

## Verified environment and routes

The clean starting revision was SYNAPSE v1.10.0, `4f58ede97e10c0680e31ab07563cb224ce768665`. Origin, production, its previous financial branch and live metadata matched. The machine reported Windows x64, Node 24.12.0, npm 11.6.2, Python 3.14.0, Git 2.52.0.windows.1 and 115,001,352,192 free disk bytes. There was no OpenCode installation and no populated NVIDIA credential in the checked process or user environment. No unrelated credential stores were inspected.

Installed official OpenCode 2.4.2 from the published [Windows standalone x64 ZIP](https://opencode.ai/docs/). ZIP SHA-256 `a8ab3034ca5b3ec8476e9ee73b1dc334b6d8e93edaaf224b3d2a5205e2cbfb99`. Executable SHA-256 `e6c299e3276d7f693eebaf24447101fa61a987be160d2ab0d1edeb90a7452e51`. `--version` and `run --help` passed. Installed location is `.worker-local/opencode/opencode.exe` relative to this checkout. Nothing was added to global PATH.

| Route | Verified state |
| --- | --- |
| `moonshotai/kimi-k3.1-pro` | NVIDIA documents the API model name, but its build instructions explicitly say it has no programmatic access. No request or registration. [Official build](https://build.nvidia.com/moonshotai/kimi-k3_1-pro/build) |
| `moonshotai/kimi-k3` | The NVIDIA free endpoint is deprecated. The live OpenCode catalogue prices both Kimi variants above zero. Both remain excluded. [Official build](https://build.nvidia.com/moonshotai/kimi-k3/build) · [OpenCode prices](https://opencode.ai/docs/console/models/) |
| `opencode/nemotron-3.5-lightning-free` | Zero input, output and documented cache prices. One isolated 2,048-token-limit synthetic request reached the endpoint. HTTP 429 in 5.31 seconds, no completion or token usage reported. The guard sent one request and did not retry. The provider's requested cooldown is until 30 November 2026 at 05:30 IST (00:00 UTC, plus one-second margin). |
| `opencode/nemotron-3.5-super-vl-free` | Same verified zero tariffs. The runner blocked a Super probe during the existing OpenCode cooldown before any new dispatch. No inference outcome. |

The catalogue advertises tool support for both Nemotron aliases. That capability has not been smoke-tested. For this trial, model tools are disabled. The trusted runner stages only a checked public synthetic text payload, applies data-only changes in an assigned worktree, and runs a fixed acceptance check. No workspace, machine paths or confidential data are included in the prompt body. Provider logging terms are documented. The user has not configured direct NVIDIA access. [OpenCode model and privacy documentation](https://opencode.ai/docs/console/models/)

## Executed validation and remaining work

- **Deterministic task completed.** The queue created and used `worker/local/iii-c-baseline-replay` at v1.10.0. The ENERGIA–NEXUS–ARTHA Node replay, independent Python verification of 56 rack candidates and archive inventory each exited zero. All 80 prior archived outputs across 57 manifests were verified. A fresh runner process confirmed no further eligible task. Zero inference calls belong to this task.
- **Local runner tests passed.** Five tests cover zero-price and model rejection, provider-wide limits, forbidden paths, exact fraction checking, and isolation and restart with an explicitly mocked model reply. The mock test wrote one allowed candidate to a separate Git worktree and resumed from that candidate after the request limit and provider cooldown, with no fresh call. This is local runner evidence. The 87 existing JavaScript tests also passed.
- **Hosted pilot remains gated.** The exact unit-conversion fixture is approved and queued for Lightning, after a passing live probe. No hosted output or real pilot file exists yet. After the provider cooldown, repeat the Lightning smoke once and check Super once. Proceed only if the chosen route passes. If the service stops being free or the bounded retry fails, preserve the task and stop.
- **III-C preparation.** A separate small exact investment-under-capacity-uncertainty fixture is documented for scientific review. The main mathematical input/output contract is pending. Kimi implementation remains blocked by route availability. The independent reference and scientific review are dependency-gated. III-B.2 and the wider research roadmap remain for their dedicated directives.

Actual totals at this checkpoint are two runnable approvals issued, one deterministic task completed, one provider request attempted, zero hosted completions, zero generated scientific observations, zero research-data downloads, and zero additional spending. Remaining research-data authorization is 59,334,795 bytes. No paid fallback was enabled.
