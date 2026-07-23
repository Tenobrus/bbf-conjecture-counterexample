.PHONY: all clean verify

PYTHON ?= python3
OUTPUTS = quotient_graph.svg quotient_graph.pdf quotient_graph.png \
	parity_release.svg parity_release.pdf parity_release.png \
	full_counterexample.svg full_counterexample.pdf full_counterexample.png

all:
	$(PYTHON) build_figures.py

verify:
	$(PYTHON) verify_figures.py

clean:
	rm -f $(OUTPUTS)
