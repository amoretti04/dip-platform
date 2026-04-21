from packages.common.src.provenance import build_record_uid

def test_record_uid_is_deterministic():
    first = build_record_uid("src", "natural-key", "2026-04-21")
    second = build_record_uid("src", "natural-key", "2026-04-21")
    assert first == second
