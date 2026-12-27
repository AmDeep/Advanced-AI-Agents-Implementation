.PHONY: install test test-strict demo workflow factory trajectory topic-labs calibration environment-evals formal-contract schema-contract docs verify lint security report package clean

install:
	python -m pip install -e .

test:
	python -m unittest discover -s tests -v

test-strict:
	python -W error::ResourceWarning -m unittest discover -s tests -v

demo:
	python -m agentlab demo all --output reports/latest_demo_results.json

workflow:
	python -m agentlab workflow invoice-quality --input examples/projects/invoice-quality/input/invoices.csv --brief examples/projects/invoice-quality/specs/brief.json --output-dir reports/end_to_end/latest

factory:
	python examples/run_factory_project.py

trajectory:
	python scripts/verify_trajectory_fixtures.py

topic-labs:
	python -m agentlab topic-lab all --output-dir reports/topic-labs/latest
	python scripts/verify_topic_lab_artifacts.py reports/topic-labs/latest

calibration:
	python scripts/run_grader_calibration.py

environment-evals:
	python scripts/run_environment_evaluation.py

formal-contract:
	python scripts/check_formal_model_contract.py

schema-contract:
	python scripts/validate_topic_lab_schemas.py

docs:
	python scripts/check_repository_contracts.py

verify:
	python -m compileall -q src tests examples scripts
	$(MAKE) test-strict
	$(MAKE) demo
	$(MAKE) workflow
	$(MAKE) factory
	$(MAKE) trajectory
	$(MAKE) topic-labs
	$(MAKE) calibration
	$(MAKE) environment-evals
	$(MAKE) formal-contract
	$(MAKE) schema-contract
	$(MAKE) docs
	$(MAKE) security

lint:
	ruff check src tests scripts examples

security:
	python scripts/check_secrets.py

report:
	python scripts/build_validation_report.py

package:
	python scripts/build_release.py

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete
