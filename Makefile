.PHONY: all figures paper verify verify-nauty audit manifest check-release archive clean

PYTHON ?= python3
TECTONIC ?= tectonic

all: paper verify

figures:
	$(MAKE) -C figures all

paper: figures
	$(TECTONIC) bbf_counterexample.tex

verify:
	$(PYTHON) -B code/verify_counterexample.py --t 15
	$(PYTHON) -B code/verify_counterexample.py --t 17
	$(PYTHON) -B figures/verify_figures.py
	cd data && shasum -a 256 -c SHA256SUMS

verify-nauty:
	$(PYTHON) -B code/verify_counterexample.py --t 15 --require-labelg
	$(PYTHON) -B code/verify_counterexample.py --t 17 --require-labelg

audit:
	$(MAKE) check-release
	$(MAKE) verify
	$(MAKE) verify-nauty

manifest: paper
	$(PYTHON) -B code/release_packet.py --write-manifest

check-release:
	$(PYTHON) -B code/release_packet.py --check

archive: manifest verify-nauty
	$(PYTHON) -B code/release_packet.py --archive

clean:
	$(MAKE) -C figures clean
	rm -f bbf_counterexample.aux bbf_counterexample.log bbf_counterexample.out bbf_counterexample.toc
	rm -f bbf_counterexample.pdf SHA256SUMS bbf-disproof-packet.zip bbf-disproof-packet.zip.sha256
