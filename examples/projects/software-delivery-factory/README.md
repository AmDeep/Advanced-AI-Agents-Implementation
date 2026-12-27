# Software delivery factory reference project

This sample starts with `specs/brief.json`, generates a multi-module Python package, maps every requirement to a named test, scans generated source with an AST policy, compiles it, runs generated unit tests in a bounded subprocess, exercises the generated CLI, and emits a release evidence bundle.

## Run end to end

```bash
python -m agentlab use-case software-delivery-factory \
  --release-brief examples/projects/software-delivery-factory/specs/brief.json \
  --output-dir reports/use-cases/software-delivery-factory
```

Expected bundle contents include the validated brief, build plan, package source tree, per-file hashes, static-analysis report, compile and test outputs, CLI smoke result, stage events, release report and artifact manifest.

The generated code is deterministic template output. The local subprocess is bounded but is not a hostile-code sandbox; do not treat it as a secure environment for arbitrary code generation.
