# Reproducing StreamBench results

Use this checklist from a clean checkout. No benchmark submission service is connected.

1. Follow [setup](docs/setup.md). Compare the on-time and one-frame-late demo reports.
2. Run the example adapter. Verify nonzero loss, then run your own detector on the same profile.
3. Run `python -m unittest discover -s tests -q` and `python tools/figures.py --check`. Install the optional video extra to include the encoded fixture check.
4. For a code change, include a minimal synthetic reproduction and a regression test. Changes to scoring need a separate version and before/after comparisons on fixed traces.

## Recording results

Keep a local record of the benchmark commit, track, exact split, input and scorer fingerprints, adapter revision, model revision, settings, hardware, timing mode, denominators and failures. Record any training or tuning overlap. A quick run and a full run should be labelled separately.

For a review, share aggregate results only. Keep private splits, predictions on reserved inputs, real screenshots, contact details, credentials and model binaries outside this repository. Never run untrusted adapters in an environment with private inputs.
