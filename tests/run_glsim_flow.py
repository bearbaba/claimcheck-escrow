"""GLSim integration flow: deterministic paths against the local simulator.

GLSim runs the Python runner natively (not full GenVM consensus) and its
LLM handler needs a real provider key, so this script exercises every
deterministic path (deploy, fund, evidence, duplicate rejection, cancel,
withdraw, balances) and leaves adjudication to Studionet validation.

Prerequisite: glsim server running on http://127.0.0.1:4000
Run:  python3 tests/run_glsim_flow.py
"""

import json
import os
import sys

from genlayer_py import create_account, create_client, localnet

GEN = 10**18
CONTRACT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "contracts", "claimcheck_escrow.py"
)


def fees_for(client, contract, fn, args, value=0):
    est = client.estimate_transaction_fees_for_write(
        address=contract, function_name=fn, args=args, value=value
    )
    return {"distribution": est["distribution"], "feeValue": est["feeValue"], "messageAllocations": []}


def write(client, contract, fn, args, value=0):
    tx = client.write_contract(
        address=contract, function_name=fn, args=args, value=value,
        fees=fees_for(client, contract, fn, args, value),
    )
    tx_str = tx.hex() if hasattr(tx, "hex") else str(tx)
    if not tx_str.startswith("0x"):
        tx_str = "0x" + tx_str
    receipt = client.wait_for_transaction_receipt(tx_str, wait_until="decided", interval=1000, retries=60)
    print(f"  {fn} tx={tx_str[:18]}... status={getattr(receipt, 'status', '?')}")
    return receipt


def rpc_fund(address, amount):
    import urllib.request

    payload = json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": "sim_fundAccount", "params": [address, str(amount)]}
    ).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:4000/api", data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode())
    print(f"  funded {address}: {body.get('result')}")


def main():
    buyer = create_account()
    seller = create_account()
    print(f"buyer={buyer.address}\nseller={seller.address}", flush=True)
    rpc_fund(buyer.address, 5 * GEN)
    rpc_fund(seller.address, 5 * GEN)
    buyer_client = create_client(chain=localnet, account=buyer)
    seller_client = create_client(chain=localnet, account=seller)

    with open(CONTRACT_PATH, "rb") as f:
        code = f.read()
    est = buyer_client.estimate_transaction_fees()
    fees = {"distribution": est["distribution"], "feeValue": est["feeValue"], "messageAllocations": []}
    tx = buyer_client.deploy_contract(code=code, args=[], fees=fees)
    tx_str = tx.hex() if hasattr(tx, "hex") else str(tx)
    if not tx_str.startswith("0x"):
        tx_str = "0x" + tx_str
    receipt = buyer_client.wait_for_transaction_receipt(tx_str, wait_until="decided", interval=1000, retries=60)
    contract = getattr(receipt, "recipient", None) or getattr(receipt, "contract_address", None)
    print(f"deploy tx={tx_str} status={getattr(receipt, 'status', '?')} contract={contract}")
    assert contract, "no contract address in receipt"

    print("[1] create escrow 0.05 GEN")
    write(buyer_client, contract, "create_escrow",
          [seller.address, "Logo design", "Deliver logo PNG and source file within 3 days.", 3600],
          value=GEN // 20)
    escrow_id = str(buyer_client.read_contract(address=contract, function_name="escrow_count", args=[]))
    print(f"  escrow_id={escrow_id}")
    state = json.loads(buyer_client.read_contract(address=contract, function_name="get_escrow", args=[escrow_id]))
    print(f"  state={state['state']} amount={state['amount_wei']}")
    assert state["state"] == "OPEN"

    print("[2] buyer evidence + duplicate rejection")
    write(buyer_client, contract, "submit_evidence", [escrow_id, "Nothing arrived.", "Chat silence.", ""])
    try:
        write(buyer_client, contract, "submit_evidence", [escrow_id, "Again.", "More.", ""])
        print("  duplicate evidence: tx submitted (checking state unchanged)")
    except Exception as exc:
        print(f"  duplicate evidence rejected at submission: {str(exc)[:160]}")
    state = json.loads(buyer_client.read_contract(address=contract, function_name="get_escrow", args=[escrow_id]))
    assert state["buyer_claim"] == "Nothing arrived.", "duplicate overwrote first claim"

    print("[3] seller evidence -> DISPUTED")
    write(seller_client, contract, "submit_evidence", [escrow_id, "Delivered day 2.", "Receipt attached.", ""])
    state = json.loads(buyer_client.read_contract(address=contract, function_name="get_escrow", args=[escrow_id]))
    print(f"  state={state['state']}")
    assert state["state"] == "DISPUTED"

    print("[4] second escrow: cancel + withdraw refund")
    write(buyer_client, contract, "create_escrow",
          [seller.address, "Banner", "Deliver banner within 1 day.", 3600], value=GEN // 10)
    escrow2 = str(buyer_client.read_contract(address=contract, function_name="escrow_count", args=[]))
    write(buyer_client, contract, "cancel_escrow", [escrow2])
    credit = buyer_client.read_contract(address=contract, function_name="get_credit", args=[buyer.address])
    print(f"  buyer credit after cancel: {credit}")
    assert int(credit) == GEN // 10
    write(buyer_client, contract, "withdraw", [])
    credit = buyer_client.read_contract(address=contract, function_name="get_credit", args=[buyer.address])
    print(f"  buyer credit after withdraw: {credit}")
    assert int(credit) == 0

    balance = buyer_client.read_contract(address=contract, function_name="contract_balance", args=[])
    print(f"[5] contract balance (escrow 1 still locked): {balance}")
    assert int(balance) == GEN // 20
    print("GLSim deterministic flow OK")


if __name__ == "__main__":
    main()
