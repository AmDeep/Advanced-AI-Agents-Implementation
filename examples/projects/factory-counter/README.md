# Factory Counter Example

This is a small, reviewable project for the multi-file `SoftwareFactory` runner.
It has a structured brief, typed constraints, acceptance checks, production code,
and tests for normal, negative, empty, and invalid inputs.

Run the example from the repository root:

```bash
python examples/run_factory_project.py
```

The runner writes a copy into `reports/factory_counter/latest/`, parses/compiles
Python sources, executes unittest discovery, and writes `factory_manifest.json`.
The factory does not install dependencies and should only execute trusted sample
code. The example is intentionally dependency-free.
