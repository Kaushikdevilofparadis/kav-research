from pathlib import Path

import pytest

from kavos.registry import RegistryError, load_registry, render_all

ROOT = Path(__file__).resolve().parents[1]


def test_twenty_roles_with_unique_ids():
    reg = load_registry(ROOT)
    assert sorted(reg.agents) == [f"{i:02d}" for i in range(1, 21)]
    assert len({a.slug for a in reg.agents.values()}) == 20


def test_every_division_is_staffed():
    reg = load_registry(ROOT)
    assert {a.division for a in reg.agents.values()} == set(reg.divisions)


def test_no_agent_reviews_itself():
    reg = load_registry(ROOT)
    for a in reg.agents.values():
        assert a.reviewed_by != a.id


def test_evaluators_are_reviewed_by_founder():
    # Independent evaluation division answers to the founder, not to the people it reviews.
    reg = load_registry(ROOT)
    for aid in ("11", "13"):
        assert reg.get(aid).reviewed_by == "founder"


def test_outbound_roles_carry_gates():
    reg = load_registry(ROOT)
    assert "G2" in reg.get("16").gates          # outreach
    assert "G1" in reg.get("17").gates          # publication
    assert "G1" in reg.get("18").gates


def test_prompts_in_sync_with_registry():
    reg = load_registry(ROOT)
    assert render_all(ROOT, reg, write=False) == []


def test_prompt_contains_constitution_and_role():
    reg = load_registry(ROOT)
    text = (ROOT / "agents" / "prompts" / reg.get("07").prompt_filename).read_text()
    assert "Never fabricate" in text
    assert "Hand-roll cryptographic primitives" in text


def test_invalid_registry_rejected(tmp_path):
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "constitution.md").write_text("rules")
    (tmp_path / "agents" / "registry.yaml").write_text(
        "divisions: {x: X}\nagents:\n  - id: '01'\n    slug: a\n    name: A\n    division: x\n"
        "    tier: genius\n    mission: m\n    responsibilities: [r]\n    outputs: [o]\n"
        "    must_not: [n]\n    done_when: [d]\n    reviewed_by: '01'\n    gates: [G9]\n"
    )
    with pytest.raises(RegistryError) as exc:
        load_registry(tmp_path)
    msg = str(exc.value)
    assert "invalid tier" in msg and "invalid gates" in msg and "cannot review itself" in msg
