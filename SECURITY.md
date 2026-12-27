# Security policy

Do not run untrusted generated code with `ProcessSandbox`; it is a teaching harness, not a hardened sandbox. Do not connect the mock CUA agent to a real desktop without implementing least-privilege controls and confirmation gates. Do not put secrets in prompts, source code, test fixtures, reports, or issues. Use environment variables or a secret manager, rotate exposed credentials, and review provider data-handling terms before sending sensitive content.

To report a vulnerability, contact the repository maintainer privately before opening a public issue.
