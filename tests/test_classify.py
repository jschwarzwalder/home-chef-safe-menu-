from src.rules import classify

CREAM = "Cream Sauce Base (LIGHT CREAM, WATER, FOOD STARCH-MODIFIED (CORN))"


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