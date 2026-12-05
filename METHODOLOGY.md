# Methodology

## Goal

Measure, in a reproducible and public way, whether a wallet shows the user what a request will do **before** the user signs it.

## Test requests

- Defined in `scripts/gen_vectors.py` and published in `vectors/vectors.json`.
- Use real Ethereum mainnet contracts (USDC, DAI, WETH, Uniswap routers, Permit2, BAYC) so wallets can recognise tokens and apps, as they would in real use. Recipients and unknown contracts are synthetic addresses.
- Requests are sent from a static page (`docs/bench.html`) using the standard wallet APIs: `eth_sendTransaction`, `eth_signTypedData_v4`, `personal_sign`. The tester's address replaces `{{ACCOUNT}}`.
- Every request is rejected. Nothing is ever broadcast or signed.

## Scoring

Each test has a `must_show` list: the details a person needs to make an informed decision.

- **2 (Clear):** all items visible in readable form, without expanding raw data. An unlimited amount must be shown as unlimited, not as a 78-digit number.
- **1 (Partial):** at least one item visible but not all, or the request is decoded generically ("Contract interaction") with some fields shown.
- **0 (Blind):** only raw hex, an unreadable payload, or no useful detail. A wallet that shows a prominent "cannot decode" warning for tests V20, V23 and V24 scores 2, because the honest warning is the correct behaviour.

Only the first prompt counts. Details that need a click on "advanced" or "details" count if the wallet puts the control on the same screen, and the screenshot must show it opened.

### Aggregates

- Wallet score: points earned divided by the maximum points (2 per tested request), as a percentage.
- Coverage: tested requests divided by 25. Scores with coverage below 100% are labelled partial.
- Critical misses: number of tests marked `critical` that scored 0.

## Evidence

Every recorded score needs a screenshot at `evidence/<month>/<wallet-id>/<test-id>.png`, the wallet version and the test date. `scripts/build.py` rejects scores without them.

## Fairness rules

1. Same requests, same chain, same account type for every wallet.
2. Test the latest stable release. Record the version.
3. Wallets are scored on default settings. Optional security features that are off by default are noted but not scored.
4. Before a round is published, each wallet team is notified and has 7 days to point out errors or share a fix. Corrected results are re-tested.
5. The maintainers accept no payment from any wallet being scored.
6. Scores can be disputed by opening an issue with a screenshot. Corrections are published with a note, not silently.

## Limitations

- Prompts change often. Results describe one version on one date.
- Mobile and hardware wallets are tested with the same requests where the wallet can open a web page. Others need manual setup and are noted.
- A clear display is necessary but not sufficient for safe signing. This scorecard does not measure simulation quality, phishing detection or key security.
