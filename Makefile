# CAN-Guard Makefile. Every target delegates to tasks.py so Windows users
# without `make` can run `python tasks.py <target>` with identical behaviour.
PY ?= python

.PHONY: setup lint test quick data train eval dashboard all audit

setup:
	$(PY) tasks.py setup
lint:
	$(PY) tasks.py lint
test:
	$(PY) tasks.py test
quick:
	$(PY) tasks.py quick
data:
	$(PY) tasks.py data
train:
	$(PY) tasks.py train
eval:
	$(PY) tasks.py eval
dashboard:
	$(PY) tasks.py dashboard
all:
	$(PY) tasks.py all
audit:
	$(PY) tasks.py audit
