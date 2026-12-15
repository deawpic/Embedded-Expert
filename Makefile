# Embedded & Electronic Circuit Design Expert Harness - Automation Shortcuts
PYTHON ?= python

.PHONY: sync-pinout wiring ee-demo audit eval bench ping pio-build pio-check

sync-pinout:
	$(PYTHON) scripts/sync_pinout.py

wiring:
	$(PYTHON) scripts/sync_pinout.py --wiring-md

ee-demo:
	$(PYTHON) scripts/ee_calc.py power --vin 5.0 --vout 3.3 --iload 0.42 --imax 1.0 --rtheta 65
	$(PYTHON) scripts/ee_calc.py trace --current 2.0 --dt 10 --oz 1.0 --length-mm 50

eval:
	$(PYTHON) evals/eval_benchmarks.py

bench:
	$(PYTHON) evals/run_performance_bench.py

ping:
	$(PYTHON) scripts/ping_mcp.py

pio-build:
	pio run -d firmware

pio-check:
	pio check -d firmware --severity=high --fail-on-defect=high
