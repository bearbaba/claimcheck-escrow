#!/usr/bin/env python3
"""On-chain demo flow for ClaimCheck Escrow on Studionet.

DO NOT RUN until the contract is deployed and the main agent approves.
The demo plays both sides with two testnet wallets derived from the Muse
key file location convention: the buyer is the Muse wallet; the seller is
a second funded testnet address passed as an argument (its key file path
is the second argument). Steps:

  1. buyer creates an escrow (0.05 GEN, 10-minute evidence window)
  2. buyer files a non-delivery claim
  3. seller files a delivery claim with an evidence URL
  4. anyone calls adjudicate -> validator LLMs decide
  5. winner(s) withdraw their pull-payment credit
  6. final state + credits are printed for screenshots

Usage:
  python3 scripts/demo.py \
      <contract_address> <seller_address> <seller_key_file>
"""

import json
import os
import sys
import time

from genlayer_py import create_account, create_client, studionet

BUYER_KEY_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent.key")
ESCROW_WEI = 50_000_000_000_000_000  # 0.05 GEN
WINDOW_SECONDS = 600


def load_account(path):
    with open(path) as f:
        return create_account(f.read().strip())


def write(client, contract, function_name, args, value=0):
    estimate = client.estimate_transaction_fees_for_write(
        address=contract, function_name=function_name, args=args, value=value
    )
    fees = {
        "distribution": estimate["distribution"],
        "feeValue": estimate["feeValue"],
        "messageAllocations": [],
    }
    tx_hash = client.write_contract(
        address=contract, function_name=function_name, args=args, value=value, fees=fees
    )
    tx_hash_str = tx_hash.hex() if hasattr(tx_hash, "hex") else str(tx_hash)
    if not tx_hash_str.startswith("0x"):
        tx_hash_str = "0x" + tx_hash_str
    receipt = client.wait_for_transaction_receipt(
        tx_hash_str, wait_until="decided", interval=3000, retries=40
    )
    print(f"  tx {tx_hash_str} status={getattr(receipt, 'status', '?')}")
    return receipt


def read(client, contract, function_name, args):
    return client.read_contract(address=contract, function_name=function_name, args=args)


def main() -> int:
    contract, seller_address, seller_key_path = sys.argv[1], sys.argv[2], sys.argv[3]
    buyer = load_account(BUYER_KEY_PATH)
    seller = load_account(seller_key_path)
    assert seller.address.lower() == seller_address.lower(), "seller key/address mismatch"
    buyer_client = create_client(chain=studionet, account=buyer)
    seller_client = create_client(chain=studionet, account=seller)

    print("[1] buyer creates escrow (0.05 GEN)")
    write(
        buyer_client,
        contract,
        "create_escrow",
        [
            seller_address,
            "Logo design for Bear Crypto",
            "Seller delivers a logo PNG (1024x1024) and the editable source "
            "file within 3 days of funding. Delivery means posting both "
            "files at the agreed link and notifying the buyer.",
            WINDOW_SECONDS,
        ],
        value=ESCROW_WEI,
    )
    escrow_id = str(read(buyer_client, contract, "escrow_count", []))
    print(f"  escrow id: {escrow_id}")

    print("[2] buyer files non-delivery claim")
    write(
        buyer_client,
        contract,
        "submit_evidence",
        [
            escrow_id,
            "The deadline passed and I received no files and no message.",
            "Chat history: seller last replied on day 1, then silence.",
            "",
        ],
    )

    print("[3] seller files delivery claim with evidence URL")
    write(
        seller_client,
        contract,
        "submit_evidence",
        [
            escrow_id,
            "I delivered both files on day 2 and notified the buyer.",
            "The delivery page lists both files with timestamps.",
            "https://example.com/delivery-receipt",
        ],
    )

    print("[4] adjudication by validator LLMs")
    write(buyer_client, contract, "adjudicate", [escrow_id])
    state = read(buyer_client, contract, "get_escrow", [escrow_id])
    print("  escrow:", json.dumps(json.loads(state), indent=2))

    print("[5] withdrawals")
    for label, client, who in (
        ("buyer", buyer_client, buyer.address),
        ("seller", seller_client, seller.address),
    ):
        credit = int(read(client, contract, "get_credit", [who]))
        print(f"  {label} credit: {credit} wei")
        if credit > 0:
            write(client, contract, "withdraw", [])

    print("[6] final state")
    print("  escrow:", read(buyer_client, contract, "get_escrow", [escrow_id]))
    print("  contract balance:", read(buyer_client, contract, "contract_balance", []))
    return 0


if __name__ == "__main__":
    sys.exit(main())
