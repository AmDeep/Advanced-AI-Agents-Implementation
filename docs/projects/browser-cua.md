# Browser Computer-Use Agent (Playwright)

This project adds a real Chromium-backed browser execution target alongside the earlier deterministic mock desktop CUA lab. It is limited to checked-in local HTML fixtures. It is not an unrestricted web agent and must not be treated as an OS sandbox.

![Browser CUA workflow](../figures/use-case-browser-cua.svg)

![Browser CUA runtime evidence](../figures/browser-cua-evidence.svg)

## Architecture

```text
Task contract (JSON + schema)
  └── BrowserTask loader
       ├── fixture-root containment
       ├── bounded task/action/step budgets
       └── exact field validation
            ↓
PlaywrightBrowserSession
  ├── fresh browser context per run
  ├── downloads disabled
  ├── service workers blocked
  ├── network requests denied
  └── bounded DOM / semantic observation
            ↓
BrowserTaskAgent
  ├── observe
  ├── plan allowlisted semantic action
  ├── enforce unique locator + action budget
  ├── execute click/fill/press
  ├── re-observe
  └── verify explicit postcondition
            ↓
Evidence bundle
  ├── screenshots/
  ├── actions.json + observations.json
  ├── trajectory.jsonl + runtime.json
  ├── result.json
  └── SHA-256 manifest
```

The package boundaries are in `src/agentlab/browser_cua/`:

| Module | Responsibility |
|---|---|
| `models.py` | Task, action and observation contracts; path-safe fixture loading |
| `policy.py` | Allowed action types, accessible target allowlist and budgets |
| `privacy.py` | Redaction of emails, phone numbers and token-like strings in text observations |
| `session.py` | Chromium lifecycle, ephemeral context, request-deny routing, DOM observation and semantic execution |
| `agent.py` | Observe-plan-act-verify loop, trajectory and evidence artifacts |
| `application.py` | Fixture-root and policy orchestration |

## Run it

Install the optional dependency and a Chromium browser:

```bash
python -m pip install -e '.[cua]'
python -m playwright install chromium
python -m agentlab use-case browser-cua \
  --task examples/projects/browser-cua/specs/task.json \
  --fixture-root examples/projects/browser-cua/input \
  --browser-policy examples/projects/browser-cua/specs/policy.json \
  --output-dir reports/use-cases/browser-cua/my-run
```

For a system Chromium binary, pass `--browser-executable /path/to/chromium` or set `AGENTLAB_CHROMIUM_EXECUTABLE`.

The checked-in reference run is `reports/use-cases/browser-cua/v0.12.0-reference/`. It operates on `report_dashboard.html`, fills the allowlisted `Report name` field, clicks the unique accessible button named `Open report`, then verifies that `Status: complete` is visible.

### Screenshots from the actual local run

![Initial observation](../../reports/use-cases/browser-cua/v0.12.0-reference/screenshots/01-initial.png)

![After filling the report name](../../reports/use-cases/browser-cua/v0.12.0-reference/screenshots/02-after-action.png)

![After opening the report](../../reports/use-cases/browser-cua/v0.12.0-reference/screenshots/03-after-action.png)

## Output contract

- `task.json`: normalized task contract (does not contain credentials).
- `observations.json`: bounded, redacted semantic observations and DOM digests.
- `actions.json`: attempted action metadata; fill values are replaced with `[REDACTED]` plus length/hash.
- `trajectory.jsonl`: ordered observe/action/postcondition events.
- `runtime.json`: browser mode, denied network requests, ephemeral storage counts and redaction counters.
- `screenshots/`: initial, intermediate and final screenshots for the synthetic fixture.
- `result.json`: high-level outcome and execution metrics.
- `artifact_manifest.json`: SHA-256 and size for the evidence bundle.

The expected portable outcome is described in `examples/projects/browser-cua/expected/result.json`. Runtime hashes and elapsed time are intentionally not fixed because they vary across platforms and Chromium builds.

### Negative security scenario: reject a destructive action

The second checked-in task, `specs/policy-rejection-task.json`, attempts to click `Delete all records`, which is absent from the policy allowlist. The correct outcome is a failed task with `BrowserPolicyError`, zero executed actions, a terminal `run-failed` event and a valid artifact manifest. This is an expected security success, not a broken run. The reference output is `reports/use-cases/browser-cua/policy-rejection-v0.12.0/` and the independent verifier is:

```bash
python scripts/verify_browser_cua_artifacts.py
```

The verifier checks both success and denial bundles, including zero persisted cookies/origins, network-deny configuration, redacted fill values, event termination and manifest integrity.

## Safety model and limitations

1. The task loader requires the HTML fixture to resolve below the configured fixture root and caps fixture size.
2. Browser contexts are newly created for every task. Cookies and origin storage are counted but values are never exported.
3. Downloads are disabled; service workers are blocked; all browser network requests are denied when the network-deny policy is enabled.
4. The action policy allows only explicitly configured semantic action types and targets. Locators must be unique and visible.
5. Action and event budgets are bounded. DOM text, nodes, and action timeouts are bounded.
6. Observed textual content is redacted before JSON export. Screenshots are retained only for the synthetic fixture in the checked-in reference run; screenshots can contain rendered PII in other tasks and must be handled as sensitive artifacts.

This implementation does **not** provide OS process isolation, browser exploit containment, arbitrary-domain access, authenticated website support, secure profile persistence, coordinate-based desktop interaction, visual grounding, or a production approval service. For untrusted content, run Chromium under an unprivileged identity in a hardened container/VM with resource limits, seccomp/AppArmor/SELinux as applicable, strict egress controls, clean browser profiles and artifact quarantine. Do not load arbitrary Internet pages into this local reference profile.

## Tests

`tests/test_browser_cua.py` includes pure validation/policy/privacy tests and optional actual Chromium integration tests. The integration cases verify two-step form interaction, isolated cookie contexts, blocked request routing, redaction, duplicate locator rejection, pre-execution policy denial, sealed failure evidence, and screenshot/artifact manifest integrity. On systems without Playwright/Chromium, only browser integration tests are skipped; the other tests still run.

## Research references

- [Playwright browser contexts](https://playwright.dev/python/docs/browser-contexts): isolated browser state.
- [Playwright network routing](https://playwright.dev/python/docs/network): request interception and blocking.
- [SWE-agent ACI](https://swe-agent.com/latest/): constrained, task-oriented interfaces rather than arbitrary shell access.
- [OpenAI Codex security and sandboxing](https://developers.openai.com/codex/security/): explicit policy boundaries and sandbox configuration.

The project borrows these design principles; it is not a Playwright security certification or a reproduction of any commercial computer-use system.
