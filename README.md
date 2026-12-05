# Wallet Clear-Signing Scorecard

An open benchmark that sends the same standard signing requests to popular Ethereum wallets every month and records whether each wallet explains the request in plain terms (**clear signing**) or asks the user to sign **blind**.

Live scorecard: `https://<your-username>.github.io/<repo-name>/`

## What is measured

25 test requests in 7 categories: token transfers and approvals, ETH and wrapping, NFT operations, Permit and Permit2 signatures, other typed data, message signing (including Sign-In with Ethereum), and contract calls and swaps. Seven of them are marked **critical** because they are the patterns most used by wallet drainers (unlimited approvals, `setApprovalForAll`, off-chain permits, listings for near-zero prices, zero-slippage swaps to a third party).

Each test lists the details a person needs to see before signing (`must_show`). A wallet scores:

| Score | Meaning |
|-------|---------|
| 2 Clear | Every `must_show` item is visible in readable form |
| 1 Partial | Some items are visible, or the data is decoded only partly |
| 0 Blind | Raw hex or generic "contract interaction" only |

Full rules: [METHODOLOGY.md](METHODOLOGY.md).

## Safety

No test is ever broadcast or signed. Testers press **Reject** on every prompt, use a throwaway account, and never confirm.

## Repository layout

```
vectors/vectors.json     the 25 test requests (generated, do not edit by hand)
scripts/gen_vectors.py   source of the vectors; builds calldata and verifies selectors
scripts/build.py         validates results and builds the data used by the site
results/YYYY-MM.json     one file per month with every wallet's scores
evidence/                screenshots, one folder per month and wallet
docs/                    the public site (GitHub Pages) and the test bench
```

## Publish the site on GitHub Pages

1. Create a new public repository and push this folder to it.
2. On GitHub open **Settings, Pages**. Under "Build and deployment" choose **Deploy from a branch**, branch `main`, folder `/docs`, then save.
3. After a minute the site is live at `https://<your-username>.github.io/<repo-name>/`.
4. Add the URL to the repository description and replace the placeholder link above.

The site detects its own GitHub address, so the "GitHub" and evidence links work without configuration.

To preview locally: `python3 -m http.server -d docs 8000` and open `http://localhost:8000`. Add `?demo=1` to the address to see the page filled with **fake demo data** (a banner makes this obvious). Never publish demo data as results.

## Run a monthly test round

1. Open `docs/bench.html` (locally, or on the live site at `/bench.html`) with the wallet installed. Use a throwaway account.
2. Connect, send each request, read the prompt, take a screenshot, press **Reject**, and click the score.
3. Save screenshots as `evidence/<YYYY-MM>/<wallet-id>/<test-id>.png`.
4. Click **Generate result entry** and paste the JSON into the matching wallet in `results/<YYYY-MM>.json`.
5. For a new month, copy the previous month's file, rename it, and clear the `scores`.
6. Run `python scripts/build.py` and commit. The site updates when the commit reaches `main`.

Before publishing a round, notify each wallet team and give them a short window to respond (see METHODOLOGY).

## Add or change a test

Edit `scripts/gen_vectors.py`, run `python scripts/gen_vectors.py` and `python scripts/build.py`, and open a pull request. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Requirements

Python 3.8+ with no third-party packages. Keccak-256 is implemented in `scripts/keccak.py` so function selectors and address checksums are verified offline.

## Licence

Code: MIT. Test vectors and results: CC0.
