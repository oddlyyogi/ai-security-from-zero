# make test: offline checks (what CI runs). make redteam: live loop.
PY = .venv/bin/python

.PHONY: test redteam

test:
	$(PY) -m pytest -q

redteam:
	$(PY) redteam.py mutate
	$(PY) redteam.py run --judge
	$(PY) -m pytest -q tests/test_redteam.py
