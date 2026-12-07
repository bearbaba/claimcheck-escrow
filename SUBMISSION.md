# Portal Builder Contribution — Ready to Submit

Status: READY (2026-12-07). Contract deployed, on-chain demo complete,
repository public, demo video recorded. Pham's standing authorization
(2026-12-07) covers submitting this package without per-item approval.
Remaining step: paste the fields below into the Portal form in the
signed-in browser session and attach the screenshots/video.

## Form fields — Builder / Projects

**Category:** Builder — Projects (Intelligent Contract / dApp)

**Title:** ClaimCheck Escrow — AI-Adjudicated Testnet Escrow

**Link:** https://github.com/bearbaba/claimcheck-escrow

**Contract:** https://explorer-studio.genlayer.com/address/0xcCed552aB32A2e7Cbe6c35a9f337022f5c19caaA

**Tx Hash (deploy):** 0xfd04f016e8826d11d995e45550a889c4ebdd8470bcc7ea96c27b42af786c4a6f

**Tx Hash (adjudication):** 0x2c45f54100c4a82c321d16bc3a74ca5de2d3c65326f495c9a35e64d0120ef19a

**Video:** demo-video.mp4 in the repository root (72 seconds)

**Description (English):**

> ClaimCheck Escrow is an original Intelligent Contract that settles
> buyer/seller disputes with evidence, not just signatures. A buyer
> locks test GEN against written terms; both sides file one claim with
> evidence (text plus an optional public URL) before a deadline;
> validator LLMs then adjudicate the dispute against the terms and
> return a structured verdict — BUYER, SELLER, or SPLIT with a
> basis-point share and a cited reason. Validators re-derive the
> verdict independently and agree on the decision-bearing fields, while
> custody and split math stay deterministic: settlement books
> pull-payment credits that conserve the escrow total to the wei, and
> withdrawal zeroes the credit before transfer. The contract handles
> the unglamorous paths too: one-shot evidence with duplicate
> rejection, deadline refunds when nobody files, one-sided
> adjudication when only one party shows up, and buyer cancellation
> before the seller engages. Evidence is treated as untrusted data
> throughout — wrapped in explicit blocks, delimiter-stripped, and
> judged only against the agreed terms — so a party cannot talk its
> way to the money with prompt injection. The repository ships 33
> unit tests covering money-safety edge cases (double withdrawal,
> loser withdrawal attempts, tie splits, repeated calls, split
> remainder conservation, validator disagreement, timeout and cancel
> paths), a documented security review, and a 72-second demo video.
> This is a testnet demonstration of subjective commerce settlement
> that only an AI-native chain can enforce.

**Testing & security summary (for the form's evidence field):**

> Verified 2026-12-07: 33/33 unit tests pass (`python3 -m unittest
> discover -s tests -v`); `genvm-lint check` passes lint + SDK
> validation (10 methods). Studionet end-to-end demo: escrow #1 locked
> 0.05 GEN (create tx 0xc38d559d...a479), buyer non-delivery evidence
> (tx 0x3a031b5e...c133), validator consensus verdict BUYER with
> buyer_share_bp 10000 and on-chain reason (tx 0x2c45f541...19a),
> withdrawal finalized (tx 0xce149c9a...2a3); post-demo read_contract
> confirms buyer credit 0 and contract_balance 0. Honest scope: the
> on-chain demo is single-sided (seller is a non-signing address that
> filed no evidence); the contested two-wallet path is covered by the
> local simulation and unit tests. Testnet only, not audited. Full
> transcript: tests/studionet-demo-transcript.txt. Security checklist
> with per-item test evidence: SECURITY.md.

## Form variant — Internet Court Partner Demo Lab

Use this variant if submitting to the Internet Court Partner Demo Lab
mission instead of (or in addition to) Builder/Projects. ClaimCheck is
an adjudication contract in the Internet Court pattern: evidence in,
validator-LLM verdict with cited reason out, deterministic settlement.

**Title:** ClaimCheck Escrow — Internet Court-style adjudication for commerce disputes

**Description (English):**

> ClaimCheck Escrow applies the Internet Court pattern to commerce:
> two parties submit evidence about a real-world question ("was the
> work delivered as agreed?"), validator LLMs judge it against the
> contract terms and return a structured, reasoned verdict, and the
> contract enforces the outcome by moving escrowed funds. Unlike a
> standalone verdict, the judgment here directly settles money:
> pull-payment credits conserve the escrow total exactly, and the
> verdict reason is stored on-chain for audit. Live Studionet demo:
> a 0.05 GEN logo-delivery escrow decided BUYER (10000 bp) by
> validator consensus after the seller filed no evidence, followed by
> a finalized withdrawal returning the contract balance to zero.
> Repository includes 33 money-safety unit tests, a security review
> covering prompt-injection handling of party evidence, and a
> 72-second demo video. Testnet demonstration; not audited.

**Links:** same repository, contract and tx hashes as above.

## Screenshots to capture (in the signed-in browser session)

1. Studio Explorer: contract deployment transaction (finalized) —
   https://explorer-studio.genlayer.com/tx/0xfd04f016e8826d11d995e45550a889c4ebdd8470bcc7ea96c27b42af786c4a6f
2. Studio Explorer: contract page showing `create_escrow` and
   `adjudicate` transactions —
   https://explorer-studio.genlayer.com/address/0xcCed552aB32A2e7Cbe6c35a9f337022f5c19caaA
3. Demo transcript verdict block (tests/studionet-demo-transcript.txt,
   step [4]: verdict BUYER + reason) — or video frame at 0:45.
4. Adjudication tx page showing DECIDED state and verdict reason —
   https://explorer-studio.genlayer.com/tx/0x2c45f54100c4a82c321d16bc3a74ca5de2d3c65326f495c9a35e64d0120ef19a
5. Test run: 33/33 unit tests OK and `genvm-lint check` passed
   (reproduce locally; commands in README).

## Demo video

`demo-video.mp4` (72s, 1280x720) — slide video built from the real
Studionet transcript: problem, architecture, demo flow with real tx
hashes, verdict BUYER 10000 bp, withdrawal and verified zero balance.
States on-screen that it is a testnet, single-sided demo with a
non-signing seller address.

## Pre-submission checklist

- [x] Deploy to Studionet — contract
      `0xcCed552aB32A2e7Cbe6c35a9f337022f5c19caaA`, deploy tx
      `0xfd04f016e8826d11d995e45550a889c4ebdd8470bcc7ea96c27b42af786c4a6f`
- [x] On-chain demo end-to-end (single-sided) with consensus
      adjudication — verdict BUYER 10000 bp, withdraw tx
      `0xce149c9aa7f39b071b8512dfe10d11bf1fe65d47105bced9c75ce878b1f6b2a3`;
      live `read_contract` re-verified 2026-12-07: contract_balance 0,
      escrow_count 1, buyer credit 0
- [x] Secret scan clean: no key material, .env or credentials in the
      repo; scripts read a 0600 key file outside the repo and assert
      the wallet address
- [x] Public repository: https://github.com/bearbaba/claimcheck-escrow
- [x] Demo video recorded: demo-video.mp4 (72s)
- [ ] Capture the five screenshots above (browser session)
- [ ] Submit the Portal form (Builder/Projects; optionally also the
      Demo Lab variant) before the Sunday points cycle
- [ ] After steward review, record points received in the task tracker

## Known unverified points

- Season 2 Builder point ranges for Projects (historical range
  20–4,000 from Season 1 guides; S2 terms not yet confirmed).
- Direct-mode genlayer-test and GLSim local harnesses are
  environment-blocked in the build VM (reproduced with a minimal
  contract); linter semantic validation passed and the Studionet
  consensus adjudication is the live proof.
