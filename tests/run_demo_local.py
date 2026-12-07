"""Local end-to-end demo simulation against the stub GenVM runtime.

Mirrors scripts/demo.py step for step, with scripted LLM verdicts, and
prints a transcript that doubles as test evidence.

Run:  python3 tests/run_demo_local.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "contracts"))

import stub_genlayer as stub

stub.install()

from claimcheck_escrow import ClaimCheckEscrow  # noqa: E402

BUYER = "0x1111111111111111111111111111111111111111"
SELLER = "0x2222222222222222222222222222222222222222"
OWNER = "0x9999999999999999999999999999999999999999"
T0 = 1_800_000_000
GEN = 10**18


def main():
    stub.reset()
    stub.set_now(T0)
    stub.set_sender(OWNER)
    contract = ClaimCheckEscrow()
    print("ClaimCheck Escrow — local demo simulation (stub GenVM, scripted LLM)")
    print("=" * 72)

    print("\n[1] Buyer creates escrow: 0.05 GEN for a logo design")
    stub.set_sender(BUYER)
    stub.set_value(GEN // 20)
    escrow_id = contract.create_escrow(
        SELLER,
        "Logo design for Bear Crypto",
        "Seller delivers a logo PNG (1024x1024) and the editable source "
        "file within 3 days of funding. Delivery means posting both files "
        "at the agreed link and notifying the buyer.",
        600,
    )
    stub.set_value(0)
    print(f"    escrow id={escrow_id}, contract balance={contract.contract_balance()} wei")

    print("\n[2] Buyer files a non-delivery claim")
    stub.set_sender(BUYER)
    state = contract.submit_evidence(
        escrow_id,
        "The deadline passed and I received no files and no message.",
        "Chat history: seller last replied on day 1, then silence.",
        "",
    )
    print(f"    state={state}")

    print("\n[3] Seller files a delivery claim with an evidence URL")
    url = "https://example.com/delivery-receipt"
    stub.script_page(url, "Delivery receipt: logo_final.png and logo_source.fig uploaded day 2.")
    stub.set_sender(SELLER)
    state = contract.submit_evidence(
        escrow_id,
        "I delivered both files on day 2 and notified the buyer.",
        "The delivery page lists both files with timestamps.",
        url,
    )
    print(f"    state={state}")

    print("\n[4] Adjudication: leader + validator LLMs judge independently")
    verdict = {
        "verdict": "SELLER",
        "buyer_share_bp": 0,
        "reason": "The delivery receipt lists both required files on day 2, "
        "inside the 3-day window, matching the terms.",
    }
    stub.script_llm(dict(verdict), dict(verdict))
    result = contract.adjudicate(escrow_id)
    print(f"    agreed verdict: {result}")

    print("\n[5] Withdrawals from the pull-payment ledger")
    for label, who in (("buyer", BUYER), ("seller", SELLER)):
        credit = int(contract.get_credit(who))
        print(f"    {label} credit: {credit} wei")
        if credit > 0:
            stub.set_sender(who)
            paid = contract.withdraw()
            print(f"    {label} withdrew {paid} wei")

    print("\n[6] Final on-chain state")
    print("   ", contract.get_escrow(escrow_id))
    print(f"    contract balance: {contract.contract_balance()} wei")
    print(f"    transfers emitted: {stub.RUNTIME.transfers}")
    assert contract.contract_balance() == "0"
    print("\nDemo simulation OK: funds conserved, escrow settled, balance zero.")


if __name__ == "__main__":
    main()
