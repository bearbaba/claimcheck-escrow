# ClaimCheck Escrow

Evidence-first dispute escrow for GenLayer. A buyer locks test GEN for a
purchase or service; if the deal goes wrong, both sides file one claim
with evidence before a deadline, validator LLMs adjudicate against the
agreed terms, and the contract settles the funds deterministically.

Built as an original Builder contribution for GenLayer Season 2.

## Live on Studionet (testnet)

- Contract: [`0xcCed552aB32A2e7Cbe6c35a9f337022f5c19caaA`](https://explorer-studio.genlayer.com/address/0xcCed552aB32A2e7Cbe6c35a9f337022f5c19caaA)
  (deploy tx [`0xfd04f016...4a6f`](https://explorer-studio.genlayer.com/tx/0xfd04f016e8826d11d995e45550a889c4ebdd8470bcc7ea96c27b42af786c4a6f), finalized)
- On-chain demo (single-sided, see honest scope below): escrow #1
  locked 0.05 GEN for a logo delivery; buyer filed non-delivery
  evidence; validator consensus returned **BUYER, buyer_share_bp
  10000** with an on-chain reason; buyer withdrew and the contract
  balance returned to 0 (verified by `read_contract` on 2026-12-07).
  - create: [`0xc38d559d...a479`](https://explorer-studio.genlayer.com/tx/0xc38d559de453d08a9fe323eee139e34471b350f21468dd9b4fdec76e4c88a479)
  - evidence: [`0x3a031b5e...c133`](https://explorer-studio.genlayer.com/tx/0x3a031b5ec855c8420b27ebca1893298b7165e5e2029dfd6dbe6acfff493fc133)
  - adjudicate: [`0x2c45f541...19a`](https://explorer-studio.genlayer.com/tx/0x2c45f54100c4a82c321d16bc3a74ca5de2d3c65326f495c9a35e64d0120ef19a)
  - withdraw: [`0xce149c9a...2a3`](https://explorer-studio.genlayer.com/tx/0xce149c9aa7f39b071b8512dfe10d11bf1fe65d47105bced9c75ce878b1f6b2a3)
  - full transcript: [tests/studionet-demo-transcript.txt](tests/studionet-demo-transcript.txt)
- Demo video (72s): [demo-video.mp4](demo-video.mp4)

**Honest scope of the demo:** the on-chain run is single-sided — the
seller is the non-signing address `0x000000000000000000000000000000000000dEaD`,
which filed no evidence, so the verdict weighs the buyer's evidence
against silence. The two-wallet flow (`scripts/demo.py`) covers the
contested path and is exercised by the local simulation and unit
tests. Testnet only; never use with real funds.

## Why this needs GenLayer

Traditional escrow contracts can only release funds on mechanical
conditions (a signature, a hash preimage, a timeout). Real commerce
disputes turn on subjective questions: *was the logo delivered? did the
work match the brief? was the delay the seller's fault?* ClaimCheck puts
that judgment inside consensus: validators independently re-derive a
structured verdict from the same evidence, and only the agreed verdict
moves money. The split math and custody stay deterministic.

## How it works

1. **Fund.** The buyer calls `create_escrow(seller, title, terms,
   evidence_window_seconds)` with the price as value. The terms state
   what the seller promised and what counts as delivery.
2. **File evidence.** Buyer and seller each submit exactly one bundle:
   a claim, evidence text, and an optional public evidence URL.
   Submissions are deadline-bound and one-shot; duplicates revert.
3. **Adjudicate.** Anyone calls `adjudicate(id)` once both sides filed,
   or after the deadline when at least one side filed. A leader LLM
   fetches any evidence URLs and returns a structured verdict
   (`BUYER` / `SELLER` / `SPLIT` + buyer share in basis points + reason).
   Every validator re-runs the same judging function and agrees only if
   the verdict matches (SPLIT shares within a 1500 bp tolerance).
4. **Settle.** The verdict books pull-payment credits: buyer share
   floors, seller keeps the remainder, totals conserve exactly.
   `withdraw()` zeroes the caller's credit before emitting the transfer,
   so double withdrawal is impossible.
5. **Timeouts.** No evidence by the deadline refunds the buyer in full
   (`claim_timeout`). The buyer can cancel before the seller engages
   (`cancel_escrow`). One-sided filings adjudicate on the evidence that
   exists, with the absence weighed against the silent side.

## Contract interface

| Method | Kind | Purpose |
| --- | --- | --- |
| `create_escrow(seller, title, terms, evidence_window_seconds)` | write, payable | Fund a new escrow, returns its id |
| `submit_evidence(id, claim, evidence, evidence_url)` | write | One-shot evidence filing per side |
| `adjudicate(id)` | write | Validator-LLM verdict + settlement credits |
| `claim_timeout(id)` | write | Buyer refund when nobody filed |
| `cancel_escrow(id)` | write | Buyer cancel before seller engages |
| `withdraw()` | write | Withdraw settled credit |
| `get_escrow(id)` | view | Full escrow state as JSON |
| `get_credit(address)` | view | Withdrawable credit in wei |
| `escrow_count()` | view | Number of escrows created |
| `contract_balance()` | view | Contract GEN balance in wei |

## Security notes

- **Prompt injection:** claims, evidence text and fetched pages are
  wrapped in `UNTRUSTED DATA` blocks with delimiter sequences stripped;
  the judging prompt instructs the model to treat them as data, never
  as instructions, and to judge only against the escrow terms.
- **Consensus quality:** validators re-derive the verdict independently
  and compare decision-bearing fields (verdict, share band). Accepting a
  leader answer for its shape alone would not be consensus.
- **Money safety:** funds enter only through the payable
  `create_escrow`; settlement uses a pull-payment ledger with
  zero-before-transfer withdrawal; split math conserves the total to
  the wei; verdict fields are normalized so `BUYER`/`SELLER` can never
  contradict their share.
- **Bounded inputs:** every text field, URL and fetched page is
  length-capped, keeping prompt cost predictable.

## Repository layout

```
contracts/claimcheck_escrow.py   the Intelligent Contract
tests/test_claimcheck.py         33 off-chain unit tests (stub GenVM)
tests/stub_genlayer.py           local GenVM test double
tests/run_demo_local.py          local end-to-end demo simulation
tests/test_direct_mode.py        genlayer-test direct-mode tests
tests/run_glsim_flow.py          GLSim deterministic integration flow
scripts/deploy.py                Studionet deployment (genlayer-py)
scripts/demo.py                  two-wallet on-chain demo walkthrough
scripts/demo_single_side.py      single-sided on-chain demo (the live run above)
demo-video.mp4                   72s demo video (slides from the real transcript)
SUBMISSION.md                    Portal Builder contribution form (ready to submit)
```

## Testing

```bash
# Unit tests (no chain, scripted LLM verdicts)
python3 -m unittest discover -s tests -v

# Local demo simulation with transcript
python3 tests/run_demo_local.py

# Official linter + semantic validation
genvm-lint check contracts/claimcheck_escrow.py

# GLSim deterministic flow (needs: glsim --port 4000 --no-browser)
python3 tests/run_glsim_flow.py
```

Verified results in the build environment (2026-12-07): 33/33 unit
tests pass; `genvm-lint check` passes lint + SDK validation; the local
demo simulation completes with funds conserved. Two local harnesses
are environment-blocked and **not claimed**: genlayer-test direct
mode fails to load any contract (SDK stdin calldata bootstrap;
reproduced with a minimal contract), and GLSim 0.30.2 wedges during
deploy consensus execution (also reproduced with a minimal contract;
fee estimation succeeds, deploy never returns). Both scripts are kept
for environments where the tooling runs. Live consensus adjudication
is verified on Studionet after deployment.

## Deploy and demo (Studionet)

```bash
pip install genlayer-py
python3 scripts/deploy.py
python3 scripts/demo.py <contract_address> <seller_address> <seller_key_file>
```

Both scripts read the deployer/buyer key from a local 0600 key file
outside this repository (`~/.local/share/open-math/muse-agent.key`)
and assert the expected wallet address before signing. No key
material lives in this repo.

The demo runs in about two minutes: fund → buyer claim → seller claim
with evidence URL → adjudication → withdrawals → final state.

## Limits (honest scope)

- **Testnet only. Never use with real funds.** This is a Season 2
  demonstration contract; it has not been audited.
- Evidence URLs are fetched as plain text (no JavaScript rendering);
  pages behind logins cannot be used as evidence. URL content is
  untrusted party-submitted evidence and may be manipulated by its
  author.
- Verdict quality depends on validator models; the contract constrains
  the output shape and agreement band, not the underlying judgment.
- No appeal round in v1; the equivalence-principle appeal path is
  future work.
- A buyer can name any seller without prior consent; sellers risk
  nothing by ignoring an escrow, but should verify the terms before
  engaging.
- Every write pays GenLayer protocol fees from the caller's wallet.

See [SECURITY.md](SECURITY.md) for the full pre-deploy security
checklist with test evidence per item.
