# Playwright browser CUA reference project

This is an actual Chromium-backed local browser workflow, not the mock desktop CUA used in the introductory lab. It opens a checked-in HTML fixture inside a fresh Playwright browser context, collects DOM/accessibility observations, fills an allowlisted report-name field and performs an allowlisted semantic button action, verifies a postcondition, and writes a JSONL trajectory and artifact manifest.

## Run

```bash
python -m pip install -e '.[cua]'
python -m playwright install chromium
python -m agentlab use-case browser-cua \
  --task examples/projects/browser-cua/specs/task.json \
  --fixture-root examples/projects/browser-cua/input \
  --browser-policy examples/projects/browser-cua/specs/policy.json \
  --output-dir reports/use-cases/browser-cua/my-run
```

In an environment with system Chromium, set `AGENTLAB_CHROMIUM_EXECUTABLE=/path/to/chromium` to avoid downloading another browser. The checked-in reference run is generated separately and contains initial/intermediate/final screenshots, redacted DOM observations, an ordered trajectory, runtime metadata and a SHA-256 artifact manifest. Cookie values and credentials are never exported.

## Safety boundary

- A new browser context is created for every task; cookies/local storage are not persisted.
- All network requests are denied by default, and downloads are disabled.
- Actions use accessible roles and names rather than arbitrary JavaScript or unrestricted coordinate clicks.
- The button name is allowlisted; action count, task steps, locator uniqueness, visible-text size and fixture size are bounded.
- This is not an OS-level sandbox. Chromium should run under an unprivileged account inside a hardened container/VM for untrusted page content.
