# Contributing

1. Keep offline execution working with Python 3.10+ and standard-library dependencies.
2. Add a test for every new behavior and failure mode.
3. Add or update a named demo that returns JSON-serializable results.
4. State what is simulated, what is live, and what safety boundary exists.
5. Never commit API keys, local databases, private prompts, customer data, or machine-specific output.
6. Run `python -m unittest discover -s tests -v` and `python scripts/build_reference_report.py` before submitting.
7. Prefer interfaces that permit deterministic tests and optional provider/tool adapters.
