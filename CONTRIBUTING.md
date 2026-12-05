# Contributing

## Add a wallet result
Run the test bench (see README), add your screenshots under `evidence/`, paste the generated entry into the month file in `results/`, run `python scripts/build.py`, and open a pull request. CI re-validates everything.

## Add or change a test request
1. Add a `v(...)` entry to `VECTORS` in `scripts/gen_vectors.py` with a new id (V26, V27, ...).
2. Fill `must_show` with what a person needs to see, and `why` with one sentence on the risk.
3. Run `python scripts/gen_vectors.py` and `python scripts/build.py`.
4. Update the count in `verify()` and in the README.

Keep requests deterministic and safe: no real private data, nothing that can move funds if accidentally confirmed by a throwaway account.

## Dispute a score
Open an issue with the wallet version, a screenshot of the prompt, and the test id.
