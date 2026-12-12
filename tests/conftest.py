import pytest


@pytest.fixture(autouse=True)
def guest_present(monkeypatch):
    """Tests should pass whether or not a guest is visiting this week."""
    import src.rules as rules
    monkeypatch.setattr(rules, "GUEST_PRESENT", True)
