import pytest
from src.rules import classify

CREAM = "Cream Sauce Base (LIGHT CREAM, WATER, FOOD STARCH-MODIFIED (CORN))"
SAUSAGE = "Italian Pork Sausage (PORK, NATURAL FLAVORINGS, SALT, DEXTROSE, PAPRIKA, BHA, BHT, CITRIC ACID)"
PEANUTS = "Roasted & Salted Peanuts (PEANUTS, PEANUT OIL AND/OR CANOLA OIL, SALT)"


def meal(*ingredients):
    return {"id": "t1", "name": "Test Meal", "ingredients": list(ingredients)}


def test_cream_sauce_base_is_dont_waste_the_click():
    result = classify(meal("Sliced Pork", CREAM, "Garlic Pepper (SPICES INCLUDING PEPPER)"))
    assert result["status"] == "DONT_WASTE_THE_CLICK"
    assert "Cream Sauce Base" in result["evidence"][0]


def test_allergen_beats_cream_sauce_base():
    result = classify(meal("Salmon (SALMON (SALMO SALAR))", CREAM))
    assert result["status"] == "EXCLUDE"


def test_allergen_is_exclude():
    assert classify(meal("Cashews (CASHEWS, CANOLA OIL)"))["status"] == "EXCLUDE"


def test_cream_sauce_base_beats_prepared_seasoning():
    result = classify(meal(CREAM, SAUSAGE))
    assert result["status"] == "DONT_WASTE_THE_CLICK"
    assert "Italian Pork Sausage: paprika" in result["flags"]


def test_peanut_garnish_is_exclude_when_guest_present(monkeypatch):
    import src.rules as rules
    monkeypatch.setattr(rules, "GUEST_PRESENT", True)
    assert classify(meal("Chicken", PEANUTS))["status"] == "EXCLUDE"


@pytest.mark.xfail(reason="Undecided: should a removable garnish allergen go to REVIEW?")
def test_peanut_garnish_should_be_review(monkeypatch):
    import src.rules as rules
    monkeypatch.setattr(rules, "GUEST_PRESENT", True)
    assert classify(meal("Chicken", PEANUTS))["status"] == "REVIEW"
