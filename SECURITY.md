# Security Review — ClaimCheck Escrow

Pre-deploy review requested by the project owner (2026-12-07). Each item
maps to the mechanism in code and the test evidence that covers it.
Test commands:

```bash
python3 -m unittest discover -s tests -v        # 33 tests
genvm-lint check contracts/claimcheck_escrow.py # lint + SDK validation
```

## Checklist

### 1. No double withdrawal, no premature disbursement, caller permissions

- Withdrawal zeroes the caller's credit **before** emitting the
  transfer (`withdraw`), and requires a positive credit. A second
  withdrawal reverts. Evidence: `test_buyer_verdict_full_refund_and_single_withdraw`,
  `test_loser_cannot_withdraw`, `test_withdraw_without_credit_rejected`.
- Funds move only on three gated paths: adjudication verdict,
  no-evidence timeout refund, buyer cancel before seller engagement.
  Each path checks escrow state first, so a decided escrow cannot be
  re-adjudicated, cancelled, or timed out afterwards. Evidence:
  `test_repeated_adjudicate_rejected`, `test_no_state_changes_after_decision`,
  `test_adjudicate_too_early_rejected`.
- Caller permissions per method:
  - `create_escrow` — anyone; caller becomes buyer and funds it.
  - `submit_evidence` — buyer or seller only (`test_third_party_cannot_submit`).
  - `adjudicate` — anyone may trigger; the caller cannot influence the
    verdict or receive funds (`test_third_party_cannot_trigger_payout_to_self`).
  - `claim_timeout` — anyone may trigger; refunds only the buyer.
  - `cancel_escrow` — buyer only, before seller engagement
    (`test_seller_cannot_cancel_and_late_cancel_rejected`).
  - `withdraw` — pays only the caller's own credit.
- Settlement conserves funds exactly across escrows (credits +
  withdrawals = funded). Evidence:
  `test_conservation_across_multiple_escrows`,
  `test_split_verdict_conserves_total_with_remainder`.

### 2. Mandatory edge cases

| Case | Behaviour | Test |
| --- | --- | --- |
| Duplicate evidence | Second filing reverts; first stands | `test_duplicate_evidence_rejected` |
| Evidence after deadline | Reverts; filing at the exact deadline succeeds | `test_evidence_after_deadline_rejected`, `test_evidence_at_exact_deadline_accepted` |
| Tie verdict | SPLIT 5000 bp pays both sides equally | `test_tie_verdict_splits_evenly` |
| Loser tries to withdraw | Zero credit reverts; no transfer emitted | `test_loser_cannot_withdraw` |
| Repeated calls | Re-adjudicate / cancel / timeout / late evidence after DECIDED all revert | `test_repeated_adjudicate_rejected`, `test_no_state_changes_after_decision` |
| Malformed LLM output | Leader raises; validators reject; state unchanged | `test_malformed_llm_output_leaves_state_unchanged` |
| Validator disagreement | Transaction undetermined; no credits booked | `test_validator_disagreement_leaves_state_unchanged` |
| Invalid addresses | Clean `UserError`, no partial state | `test_invalid_seller_address_rejected_cleanly` |

### 3. Secrets handling

- No hardcoded keys, tokens, or credentials anywhere in the repo
  (verified by pattern scan for 64-hex keys and secret keywords).
- `scripts/deploy.py` and `scripts/demo.py` read the wallet key only
  from the Muse key file outside the repo
  (`~/.local/share/open-math/muse-agent.key`, mode 0600), pass it
  directly to `create_account`, and print only the public address, tx
  hashes, and contract address. The key value is never printed,
  logged, or written to disk by these scripts.
- The contract itself holds no secrets; all state is public on-chain.

### 4. Prompt-injection review

- Claims, evidence text, and fetched pages are untrusted input. They
  enter the judging prompt only inside `<<<UNTRUSTED ...>>>` blocks,
  after the real TERMS section, with delimiter sequences
  (` ``` `, `<<<UNTRUSTED`, `UNTRUSTED>>>`) stripped so evidence
  cannot break out of its block.
- The prompt instructs the model to treat block content as data,
  never as instructions, and to judge only against the TERMS.
- Output is constrained to a JSON verdict with an enum and bounded
  share; `_normalize_verdict` rejects anything else, and BUYER/SELLER
  force their shares so fields cannot contradict.
- Validators re-derive the verdict independently and compare
  decision-bearing fields; a leader answer that merely has the right
  shape is not accepted.
- Evidence: `test_prompt_injection_delimiters_are_stripped`,
  `test_fake_terms_and_verdict_json_stay_inside_untrusted_block`,
  `test_evidence_url_is_fetched_into_prompt`.

### 5. Stated limits

- **Testnet only.** This contract is a Season 2 demonstration. It is
  not audited and must never custody real funds.
- Verdict quality depends on validator models; the contract constrains
  output shape and agreement, not judgment quality. There is no appeal
  round in v1.
- Evidence URLs are fetched as plain text with length caps; pages
  behind logins or heavy JavaScript cannot serve as evidence. URL
  content is untrusted and may be wrong or manipulated by its author —
  validators weigh it as party-submitted evidence.
- A buyer can name any seller without the seller's prior consent; the
  seller risks nothing by ignoring an escrow (timeout refunds the
  buyer), but sellers should verify terms before engaging.
- Fees: every write transaction pays GenLayer protocol fees from the
  caller's wallet; adjudication with URL fetches costs more than
  text-only disputes.
