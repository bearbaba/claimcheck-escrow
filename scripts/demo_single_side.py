#!/usr/bin/env python3
"""Single-side on-chain demo: buyer evidence only, adjudicate after deadline.

Uses the Muse wallet as buyer and a non-signing counterparty address as
seller (seller never submits). After the evidence deadline passes with only
the buyer's evidence on record, adjudicate() runs validator consensus and
the buyer withdraws any credit. Prints every tx hash for the submission pack.
"""

import json
import os
import sys
import time

from genlayer_py import create_account, create_client, studionet

KEY_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent.key")
EXPECTED = "0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0"
CONTRACT = "0xcCed552aB32A2e7Cbe6c35a9f337022f5c19caaA"
SELLER = "0x000000000000000000000000000000000000dEaD"
ESCROW_WEI = 50_000_000_000_000_000  # 0.05 GEN
WINDOW_SECONDS = 180


def write(client, function_name, args, value=0):
    estimate = client.estimate_transaction_fees_for_write(
        address=CONTRACT, function_name=function_name, args=args, value=value
    )
    fees = {
        "distribution": estimate["distribution"],
        "feeValue": estimate["feeValue"],
        "messageAllocations": [],
    }
    tx_hash = client.write_contract(
        address=CONTRACT, function_name=function_name, args=args, value=value, fees=fees
    )
    tx_hash_str = tx_hash.hex() if hasattr(tx_hash, "hex") else str(tx_hash)
    if not tx_hash_str.startswith("0x"):
        tx_hash_str = "0x" + tx_hash_str
    receipt = client.wait_for_transaction_receipt(
        tx_hash_str, wait_until="decided", interval=3000, retries=60
    )
    print(f"  tx {tx_hash_str}")
    print(f"  explorer https://explorer-studio.genlayer.com/tx/{tx_hash_str}")
    return tx_hash_str


def read(client, function_name, args):
    return client.read_contract(address=CONTRACT, function_name=function_name, args=args)


def main() -> int:
    with open(KEY_PATH) as f:
        buyer = create_account(f.read().strip())
    assert buyer.address.lower() == EXPECTED.lower(), "wallet mismatch"
    client = create_client(chain=studionet, account=buyer)

    print("escrow_count before:", read(client, "escrow_count", []))
    print("contract_balance before:", read(client, "contract_balance", []))

    print("[1] buyer creates escrow 0.05 GEN, 180s evidence window")
    write(
        client,
        "create_escrow",
        [
            SELLER,
            "Logo design delivery dispute",
            "Seller delivers a logo PNG (1024x1024) and the editable source "
            "file within 3 days of funding. Delivery means posting both files "
            "at the agreed link and notifying the buyer.",
            WINDOW_SECONDS,
        ],
        value=ESCROW_WEI,
    )
    escrow_id = str(read(client, "escrow_count", []))
    print("  escrow id:", escrow_id)

    print("[2] buyer submits non-delivery evidence")
    write(
        client,
        "submit_evidence",
        [
            escrow_id,
            "The 3-day deadline passed and I received no files and no message.",
            "Chat history: seller last replied on day 1, then silence. "
            "The agreed delivery link stayed empty for the whole period.",
            "",
        ],
    )

    print(f"[3] waiting {WINDOW_SECONDS + 20}s for the evidence deadline")
    time.sleep(WINDOW_SECONDS + 20)

    print("[4] adjudicate (validator LLM consensus)")
    write(client, "adjudicate", [escrow_id])
    state = read(client, "get_escrow", [escrow_id])
    print("  escrow:", json.dumps(json.loads(state), indent=2))

    print("[5] withdraw buyer credit if any")
    credit = int(read(client, "get_credit", [buyer.address]))
    print("  buyer credit wei:", credit)
    if credit > 0:
        write(client, "withdraw", [])
        time.sleep(15)

    print("[6] final state")
    print("  escrow:", read(client, "get_escrow", [escrow_id]))
    print("  buyer credit wei:", read(client, "get_credit", [buyer.address]))
    print("  contract_balance:", read(client, "contract_balance", []))
    return 0


if __name__ == "__main__":
    sys.exit(main())
