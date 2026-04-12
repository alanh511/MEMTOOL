.PHONY: install test run-init

install:
	pip install -e .[dev]

test:
	pytest

run-init:
	memtool init
