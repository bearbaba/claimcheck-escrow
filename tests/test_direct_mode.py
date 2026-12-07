"""Direct-mode tests with the official genlayer-test SDK (in-memory GenVM).

Run:  python3 -m pytest tests/test_direct_mode.py -v
"""

import json
from pathlib import Path

CONTRACT_PATH = str(Path(__file__).resolve().parent.parent / "contracts" / "claimcheck_escrow.py")
GEN = 10**18


def _hex(addr) -> str:
    return addr.as_hex if hasattr(addr, "as_hex") else str(addr)


def _deploy(direct_vm, direct_deploy, direct_alice, direct_bob):
    direct_vm.deal(direct_alice, 10 * GEN)
    direct_vm.deal(direct_bob, 10 * GEN)
    return direct_deploy(CONTRACT_PATH)


def _create(direct_vm, contract, buyer, seller, amount, window=3600):
    direct_vm.sender = buyer
    direct_vm.value = amount
    escrow_id = contract.create_escrow(
        _hex(seller), "Logo design", "Deliver logo PNG and source file within 3 days.", window
    )
    direct_vm.value = 0
    return escrow_id


def test_full_flow_seller_wins(direct_vm, direct_deploy, direct_alice, direct_bob):
    contract = _deploy(direct_vm, direct_deploy, direct_alice, direct_bob)
    buyer, seller = direct_alice, direct_bob
    escrow_id = _create(direct_vm, contract, buyer, seller, GEN // 20)
    assert contract.escrow_count() == "1"

    direct_vm.sender = buyer
    contract.submit_evidence(escrow_id, "Nothing arrived.", "Chat silence.", "")

    direct_vm.mock_web(
        r"example\.com/delivery-receipt",
        {"method": "GET", "status": 200, "body": "logo_final.png uploaded day 2."},
    )
    direct_vm.sender = seller
    contract.submit_evidence(
        escrow_id, "Delivered day 2.", "Receipt:", "https://example.com/delivery-receipt"
    )

    direct_vm.mock_llm(
        r"impartial escrow adjudicator",
        json.dumps(
            {
                "verdict": "SELLER",
                "buyer_share_bp": 0,
                "reason": "Receipt confirms both files delivered on day 2.",
            }
        ),
    )
    contract.adjudicate(escrow_id)
    state = json.loads(contract.get_escrow(escrow_id))
    assert state["state"] == "DECIDED"
    assert state["verdict"] == "SELLER"
    assert contract.get_credit(_hex(seller)) == str(GEN // 20)

    direct_vm.sender = seller
    paid = contract.withdraw()
    assert paid == str(GEN // 20)
    assert contract.contract_balance() == "0"


def test_timeout_refund(direct_vm, direct_deploy, direct_alice, direct_bob):
    contract = _deploy(direct_vm, direct_deploy, direct_alice, direct_bob)
    buyer, seller = direct_alice, direct_bob
    escrow_id = _create(direct_vm, contract, buyer, seller, GEN // 10, window=120)
    direct_vm.warp("2030-01-01T00:00:00+00:00")
    contract.claim_timeout(escrow_id)
    state = json.loads(contract.get_escrow(escrow_id))
    assert state["state"] == "REFUNDED"
    assert contract.get_credit(_hex(buyer)) == str(GEN // 10)


def test_duplicate_evidence_reverts(direct_vm, direct_deploy, direct_alice, direct_bob):
    contract = _deploy(direct_vm, direct_deploy, direct_alice, direct_bob)
    buyer, seller = direct_alice, direct_bob
    escrow_id = _create(direct_vm, contract, buyer, seller, GEN // 10)
    direct_vm.sender = buyer
    contract.submit_evidence(escrow_id, "claim", "evidence", "")
    try:
        contract.submit_evidence(escrow_id, "claim again", "more", "")
        raise AssertionError("duplicate evidence was accepted")
    except Exception as exc:
        assert "already submitted" in str(exc)
