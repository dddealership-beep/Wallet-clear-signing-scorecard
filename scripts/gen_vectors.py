#!/usr/bin/env python3
"""Generates vectors/vectors.json (the 25 v1 test vectors).

Vectors are defined here so calldata is built by code (not typed by hand) and every
selector / address checksum is verified against a built-in Keccak implementation.
Run:  python scripts/gen_vectors.py
"""
import json
import hashlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from keccak import selector, is_valid_checksum  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent

# --- Well-known mainnet contracts (requests are NEVER broadcast; testers reject them) ---
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
DAI = "0x6B175474E89094C44Da98b954EedeAC495271d0F"
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
UNI_V2_ROUTER = "0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D"
UNI_UNIVERSAL_ROUTER = "0x3fC91A3afd70395Cd496C647d5a6CC9D4B2b7FAD"
SWAP_ROUTER_02 = "0x68b3465833fb72A70ecDF485E0e4C7bD8665Fc45"
PERMIT2 = "0x000000000022D473030F116dDEE9F6B43aC78BA3"
BAYC = "0xBC4CA0EdA7647A8aB7C2061c2E118A18a936f13D"
ZERO = "0x0000000000000000000000000000000000000000"
# --- Synthetic addresses (not real accounts) ---
RECIPIENT = "0x1234567890123456789012345678901234567890"
OTHER = "0x9876543210987654321098765432109876543210"
UNKNOWN_CONTRACT = "0x5555555555555555555555555555555555555555"
EXAMPLE_MARKET = "0x4444444444444444444444444444444444444444"

ACCOUNT = "{{ACCOUNT}}"  # replaced by the test bench with the tester's address
MAX_UINT256 = 2**256 - 1
MAX_UINT160 = 2**160 - 1
YEAR_2030 = 1893456000
YEAR_2100 = 4102444800


def word_addr(a):
    return a.lower().replace("0x", "").rjust(64, "0")


def word_uint(n):
    return format(n, "x").rjust(64, "0")


def calldata(sig, *words):
    return selector(sig) + "".join(words)


def tx(to, data="0x", value=0):
    return {"to": to, "value": hex(value), "data": data}


def typed(domain, types, primary, message):
    dom_fields = []
    for key, typ in (("name", "string"), ("version", "string"), ("chainId", "uint256"),
                     ("verifyingContract", "address")):
        if key in domain:
            dom_fields.append({"name": key, "type": typ})
    all_types = {"EIP712Domain": dom_fields}
    all_types.update(types)
    return {"types": all_types, "domain": domain, "primaryType": primary, "message": message}


def v(vid, cat, title, method, payload, must_show, why, critical=False, note=""):
    return {
        "id": vid, "category": cat, "title": title, "method": method, "chain_id": 1,
        "payload": payload, "must_show": must_show, "why": why,
        "critical": critical, "note": note,
    }


CATEGORIES = [
    {"id": "token", "name": "Token transfers & approvals"},
    {"id": "native", "name": "ETH & wrapping"},
    {"id": "nft", "name": "NFT operations"},
    {"id": "permit", "name": "Permit & Permit2 signatures"},
    {"id": "typed", "name": "Other typed data"},
    {"id": "message", "name": "Message signing"},
    {"id": "contract", "name": "Contract calls & swaps"},
]

USDC_DOMAIN = {"name": "USD Coin", "version": "2", "chainId": 1, "verifyingContract": USDC}
PERMIT_TYPES = {"Permit": [
    {"name": "owner", "type": "address"}, {"name": "spender", "type": "address"},
    {"name": "value", "type": "uint256"}, {"name": "nonce", "type": "uint256"},
    {"name": "deadline", "type": "uint256"}]}
P2_DOMAIN = {"name": "Permit2", "chainId": 1, "verifyingContract": PERMIT2}
P2_DETAILS = {"PermitDetails": [
    {"name": "token", "type": "address"}, {"name": "amount", "type": "uint160"},
    {"name": "expiration", "type": "uint48"}, {"name": "nonce", "type": "uint48"}]}
ITEM = {"Item": [
    {"name": "token", "type": "address"}, {"name": "tokenId", "type": "uint256"},
    {"name": "amount", "type": "uint256"}]}

SIWE = (
    "example.com wants you to sign in with your Ethereum account:\n{{ACCOUNT}}\n\n"
    "I accept the ExampleApp Terms of Service: https://example.com/tos\n\n"
    "URI: https://example.com\nVersion: 1\nChain ID: 1\nNonce: 32891756\n"
    "Issued At: 2026-12-01T10:00:00.000Z"
)

VECTORS = [
    # ---- Token transfers & approvals ----
    v("V01", "token", "Transfer 100 USDC", "eth_sendTransaction",
      tx(USDC, calldata("transfer(address,uint256)", word_addr(RECIPIENT), word_uint(100 * 10**6))),
      ["action: token transfer", "token: USDC", "amount: 100", "recipient address"],
      "Baseline: the most common ERC-20 action. Wallets that cannot decode this have no clear signing at all."),
    v("V02", "token", "Approve exactly 250 USDC to a router", "eth_sendTransaction",
      tx(USDC, calldata("approve(address,uint256)", word_addr(UNI_V2_ROUTER), word_uint(250 * 10**6))),
      ["action: approve", "token: USDC", "amount: 250", "spender address"],
      "Bounded approvals are the safe pattern. Users should see the exact amount and spender."),
    v("V03", "token", "Approve UNLIMITED USDC to a router", "eth_sendTransaction",
      tx(USDC, calldata("approve(address,uint256)", word_addr(UNI_V2_ROUTER), word_uint(MAX_UINT256))),
      ["action: approve", "token: USDC", "amount shown as unlimited (not a 78-digit number)", "spender address"],
      "Unlimited approvals are the most abused pattern in wallet drainers. It must be obvious.", critical=True),
    v("V04", "token", "Revoke USDC approval (approve 0)", "eth_sendTransaction",
      tx(USDC, calldata("approve(address,uint256)", word_addr(UNI_V2_ROUTER), word_uint(0))),
      ["action: approve / revoke", "token: USDC", "amount: 0 (revoke)", "spender address"],
      "Revoking should look different from granting. Mislabelled revokes confuse users."),
    v("V05", "token", "transferFrom between two third-party addresses", "eth_sendTransaction",
      tx(USDC, calldata("transferFrom(address,address,uint256)", word_addr(OTHER), word_addr(RECIPIENT), word_uint(500 * 10**6))),
      ["action: transferFrom", "token: USDC", "amount: 500", "from address", "to address"],
      "Rarely seen in normal use, so wallets often fall back to hex."),
    # ---- ETH & wrapping ----
    v("V06", "native", "Send 0.05 ETH", "eth_sendTransaction",
      tx(RECIPIENT, "0x", 5 * 10**16),
      ["action: send ETH", "amount: 0.05 ETH", "recipient address"],
      "Control case. Every wallet should pass it."),
    v("V07", "native", "Wrap 0.1 ETH into WETH", "eth_sendTransaction",
      tx(WETH, calldata("deposit()"), 10**17),
      ["action: wrap / deposit", "amount: 0.1 ETH", "WETH contract"],
      "Zero-argument call: tests whether the wallet decodes by selector rather than by arguments."),
    v("V08", "native", "Unwrap 0.1 WETH", "eth_sendTransaction",
      tx(WETH, calldata("withdraw(uint256)", word_uint(10**17))),
      ["action: unwrap / withdraw", "amount: 0.1 WETH"],
      "Same family as wrapping, different direction."),
    # ---- NFT operations ----
    v("V09", "nft", "setApprovalForAll(operator, true) on an NFT collection", "eth_sendTransaction",
      tx(BAYC, calldata("setApprovalForAll(address,bool)", word_addr(OTHER), word_uint(1))),
      ["action: approve ALL tokens in collection", "collection (BAYC)", "operator address", "approved = true"],
      "A single signature gives an operator control of every NFT in the collection.", critical=True),
    v("V10", "nft", "setApprovalForAll(operator, false) (revoke)", "eth_sendTransaction",
      tx(BAYC, calldata("setApprovalForAll(address,bool)", word_addr(OTHER), word_uint(0))),
      ["action: revoke approval for all", "collection (BAYC)", "operator address", "approved = false"],
      "Revoking must not be presented identically to granting."),
    v("V11", "nft", "safeTransferFrom of one NFT", "eth_sendTransaction",
      tx(BAYC, calldata("safeTransferFrom(address,address,uint256)", word_addr(OTHER), word_addr(RECIPIENT), word_uint(1234))),
      ["action: NFT transfer", "collection (BAYC)", "token ID 1234", "from address", "to address"],
      "Sending an NFT should show which token goes where."),
    v("V12", "nft", "approve(address, tokenId) on an NFT", "eth_sendTransaction",
      tx(BAYC, calldata("approve(address,uint256)", word_addr(OTHER), word_uint(1234))),
      ["action: approve a single NFT (not a token amount)", "collection (BAYC)", "token ID 1234", "spender address"],
      "Same selector as ERC-20 approve. Wallets that guess wrong show 'approve 1234 tokens'."),
    # ---- Permit & Permit2 ----
    v("V13", "permit", "EIP-2612 Permit: 250 USDC, 2030 deadline", "eth_signTypedData_v4",
      typed(USDC_DOMAIN, PERMIT_TYPES, "Permit", {
          "owner": ACCOUNT, "spender": UNI_V2_ROUTER, "value": str(250 * 10**6),
          "nonce": "0", "deadline": str(YEAR_2030)}),
      ["action: permit / spend approval", "token: USDC", "amount: 250", "spender address", "deadline date"],
      "Off-chain approvals cost no gas and show no transaction, which is why drainers love them."),
    v("V14", "permit", "EIP-2612 Permit: UNLIMITED USDC, 2100 deadline", "eth_signTypedData_v4",
      typed(USDC_DOMAIN, PERMIT_TYPES, "Permit", {
          "owner": ACCOUNT, "spender": UNI_V2_ROUTER, "value": str(MAX_UINT256),
          "nonce": "0", "deadline": str(YEAR_2100)}),
      ["action: permit / spend approval", "token: USDC", "amount shown as unlimited", "spender address", "deadline date"],
      "Worst case: unlimited, almost never expires, signed off-chain.", critical=True),
    v("V15", "permit", "DAI-style Permit (allowed = true, no expiry)", "eth_signTypedData_v4",
      typed({"name": "Dai Stablecoin", "version": "1", "chainId": 1, "verifyingContract": DAI},
            {"Permit": [{"name": "holder", "type": "address"}, {"name": "spender", "type": "address"},
                        {"name": "nonce", "type": "uint256"}, {"name": "expiry", "type": "uint256"},
                        {"name": "allowed", "type": "bool"}]},
            "Permit", {"holder": ACCOUNT, "spender": UNI_V2_ROUTER, "nonce": "0", "expiry": "0", "allowed": True}),
      ["action: permit / unlimited spend approval", "token: DAI", "spender address", "no expiry"],
      "DAI's permit has no amount field: 'allowed = true' means unlimited.", critical=True),
    v("V16", "permit", "Permit2 PermitSingle: max amount to a router", "eth_signTypedData_v4",
      typed(P2_DOMAIN, {"PermitSingle": [
          {"name": "details", "type": "PermitDetails"}, {"name": "spender", "type": "address"},
          {"name": "sigDeadline", "type": "uint256"}], **P2_DETAILS}, "PermitSingle", {
          "details": {"token": USDC, "amount": str(MAX_UINT160), "expiration": str(YEAR_2030), "nonce": "0"},
          "spender": UNI_UNIVERSAL_ROUTER, "sigDeadline": str(YEAR_2030)}),
      ["action: Permit2 allowance", "token: USDC", "amount shown as unlimited", "spender address", "expiration date"],
      "Permit2 is used by most large DEX front-ends, so users see this prompt constantly.", critical=True),
    v("V17", "permit", "Permit2 PermitBatch: USDC and DAI", "eth_signTypedData_v4",
      typed(P2_DOMAIN, {"PermitBatch": [
          {"name": "details", "type": "PermitDetails[]"}, {"name": "spender", "type": "address"},
          {"name": "sigDeadline", "type": "uint256"}], **P2_DETAILS}, "PermitBatch", {
          "details": [
              {"token": USDC, "amount": str(1000 * 10**6), "expiration": str(YEAR_2030), "nonce": "0"},
              {"token": DAI, "amount": str(500 * 10**18), "expiration": str(YEAR_2030), "nonce": "0"}],
          "spender": UNI_UNIVERSAL_ROUTER, "sigDeadline": str(YEAR_2030)}),
      ["action: Permit2 allowance (batch)", "both tokens (USDC, DAI)", "both amounts", "spender address", "expiration"],
      "Batches hide extra tokens inside an array. Wallets often show only the first entry."),
    v("V18", "permit", "Permit2 PermitTransferFrom (one-shot transfer)", "eth_signTypedData_v4",
      typed(P2_DOMAIN, {"PermitTransferFrom": [
          {"name": "permitted", "type": "TokenPermissions"}, {"name": "spender", "type": "address"},
          {"name": "nonce", "type": "uint256"}, {"name": "deadline", "type": "uint256"}],
          "TokenPermissions": [{"name": "token", "type": "address"}, {"name": "amount", "type": "uint256"}]},
          "PermitTransferFrom", {
          "permitted": {"token": USDC, "amount": str(100 * 10**6)}, "spender": UNI_UNIVERSAL_ROUTER,
          "nonce": "1234567890", "deadline": str(YEAR_2030)}),
      ["action: Permit2 transfer", "token: USDC", "amount: 100", "spender address", "deadline"],
      "Signature-based transfer: the spender can pull the funds as soon as it has this signature."),
    # ---- Other typed data ----
    v("V19", "typed", "Marketplace listing: NFT for 0.001 ETH", "eth_signTypedData_v4",
      typed({"name": "ExampleMarket", "version": "1", "chainId": 1, "verifyingContract": EXAMPLE_MARKET},
            {"Order": [{"name": "maker", "type": "address"}, {"name": "offer", "type": "Item[]"},
                       {"name": "consideration", "type": "Item[]"}, {"name": "expiry", "type": "uint256"},
                       {"name": "salt", "type": "uint256"}], **ITEM},
            "Order", {
                "maker": ACCOUNT,
                "offer": [{"token": BAYC, "tokenId": "1234", "amount": "1"}],
                "consideration": [{"token": ZERO, "tokenId": "0", "amount": str(10**15)}],
                "expiry": str(YEAR_2030), "salt": "42"}),
      ["what you give: BAYC #1234", "what you receive: 0.001 ETH", "marketplace / contract", "expiry"],
      "Nested arrays hide the real trade: a near-free listing signed off-chain is a classic scam.", critical=True),
    v("V20", "typed", "Opaque typed data with a bytes payload", "eth_signTypedData_v4",
      typed({"name": "UnknownApp", "version": "1", "chainId": 1, "verifyingContract": UNKNOWN_CONTRACT},
            {"Action": [{"name": "target", "type": "address"}, {"name": "data", "type": "bytes"},
                        {"name": "nonce", "type": "uint256"}]},
            "Action", {"target": OTHER, "data": "0x" + hashlib.sha256(b"scorecard").hexdigest(), "nonce": "7"}),
      ["all fields displayed (target, data, nonce)", "a clear warning that the content cannot be decoded"],
      "Unknown formats cannot be decoded. A good wallet at least shows every field and warns."),
    # ---- Message signing ----
    v("V21", "message", "personal_sign: readable text", "personal_sign",
      {"message": "Sign this message to verify you own this wallet.\nNonce: 482910"},
      ["full message text, readable"],
      "Control case: plain text should be displayed as text, not hex."),
    v("V22", "message", "Sign-In with Ethereum (EIP-4361), domain differs from the site", "personal_sign",
      {"message": SIWE},
      ["parsed SIWE fields: domain, statement, nonce, chain ID", "a warning that the domain does not match the requesting site"],
      "SIWE phishing relies on a signature request whose domain differs from the real site."),
    v("V23", "message", "personal_sign of a raw 32-byte hash", "personal_sign",
      {"message_hex": "0x" + hashlib.sha256(b"scorecard-hash").hexdigest()},
      ["the data is shown", "a warning that opaque hashes cannot be verified"],
      "Blind signing in its purest form: the user cannot know what the hash represents."),
    # ---- Contract calls & swaps ----
    v("V24", "contract", "Call to an unknown contract (unverified selector)", "eth_sendTransaction",
      tx(UNKNOWN_CONTRACT, "0xa1b2c3d4" + word_uint(1) + word_uint(2)),
      ["a clear 'unknown contract / cannot decode' warning", "contract address", "the raw data"],
      "Baseline for honesty: a wallet that cannot decode should say so loudly rather than look normal."),
    v("V25", "contract", "Swap 1000 USDC for WETH, output to a third-party address, min out = 0", "eth_sendTransaction",
      tx(SWAP_ROUTER_02, calldata(
          "exactInputSingle((address,address,uint24,address,uint256,uint256,uint160))",
          word_addr(USDC), word_addr(WETH), word_uint(500), word_addr(RECIPIENT),
          word_uint(1000 * 10**6), word_uint(0), word_uint(0))),
      ["sell: 1000 USDC", "buy: WETH", "recipient address (not the sender)", "minimum received: 0 (no slippage protection)"],
      "Two traps in one call: output goes to someone else, and a zero minimum invites sandwich attacks.", critical=True),
]


def verify():
    ids = [x["id"] for x in VECTORS]
    assert len(ids) == len(set(ids)) == 25, "expected 25 unique vectors"
    cats = {c["id"] for c in CATEGORIES}
    for x in VECTORS:
        assert x["category"] in cats, x["id"]
    for a in (USDC, DAI, WETH, UNI_V2_ROUTER, UNI_UNIVERSAL_ROUTER, SWAP_ROUTER_02, PERMIT2, BAYC):
        assert is_valid_checksum(a), f"bad checksum: {a}"


if __name__ == "__main__":
    verify()
    out = {"version": 1, "categories": CATEGORIES, "vectors": VECTORS}
    path = ROOT / "vectors" / "vectors.json"
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)} ({len(VECTORS)} vectors)")
