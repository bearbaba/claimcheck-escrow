#!/usr/bin/env python3
"""Deploy ClaimCheck Escrow to GenLayer Studionet with genlayer-py.

Deployed 2026-12-07: contract 0xcCed552aB32A2e7Cbe6c35a9f337022f5c19caaA,
tx 0xfd04f016e8826d11d995e45550a889c4ebdd8470bcc7ea96c27b42af786c4a6f.
Re-running deploys a fresh instance. This script:
  1. reads the Muse wallet key from its default 0600 key file (never prints it),
  2. estimates the deployment fee,
  3. deploys contracts/claimcheck_escrow.py,
  4. waits for the receipt and prints the tx hash + contract address.

Run with genlayer-py installed:
  python3 scripts/deploy.py
"""

import os
import sys

from genlayer_py import create_account, create_client, studionet

KEY_PATH = os.path.expanduser("~/.local/share/open-math/muse-agent.key")
EXPECTED_ADDRESS = "0x5ca25dEE4373049BC99767Ea64644FC97a2b9CF0"
CONTRACT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "contracts", "claimcheck_escrow.py"
)


def main() -> int:
    with open(KEY_PATH) as f:
        account = create_account(f.read().strip())
    if account.address.lower() != EXPECTED_ADDRESS.lower():
        print(f"wallet mismatch: {account.address} != {EXPECTED_ADDRESS}")
        return 1
    print(f"deployer: {account.address}")

    with open(CONTRACT_PATH, "rb") as f:
        code = f.read()
    print(f"contract bytes: {len(code)}")

    client = create_client(chain=studionet, account=account)
    estimate = client.estimate_transaction_fees()
    fees = {
        "distribution": estimate["distribution"],
        "feeValue": estimate["feeValue"],
        "messageAllocations": [],
    }
    print(f"fee estimate (wei): {estimate['feeValue']}")

    tx_hash = client.deploy_contract(code=code, args=[], fees=fees)
    tx_hash_str = tx_hash.hex() if hasattr(tx_hash, "hex") else str(tx_hash)
    if not tx_hash_str.startswith("0x"):
        tx_hash_str = "0x" + tx_hash_str
    print(f"deploy tx: {tx_hash_str}")
    print(f"explorer: https://explorer-studio.genlayer.com/tx/{tx_hash_str}")

    receipt = client.wait_for_transaction_receipt(
        tx_hash_str, wait_until="finalized", interval=3000, retries=40
    )
    print(f"receipt status: {getattr(receipt, 'status', receipt)}")
    contract_address = getattr(receipt, "recipient", None) or getattr(
        receipt, "contract_address", None
    )
    if contract_address:
        print(f"contract address: {contract_address}")
        print(
            "explorer: https://explorer-studio.genlayer.com/address/"
            f"{contract_address}"
        )
    else:
        print("contract address: read it from the explorer tx page above")
    return 0


if __name__ == "__main__":
    sys.exit(main())
