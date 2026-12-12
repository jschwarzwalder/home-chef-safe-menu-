import pytest
from src.rules import find_pepper, classify


def meal(*ingredients):
    return {"id": "t1", "name": "Test Meal", "ingredients": list(ingredients)}


def kinds(m):
    return [f["kind"] for f in find_pepper(m)]


GARLIC_PEPPER = "Garlic Pepper (DEHYDRATED VEGETABLES (GARLIC, ONION), SPICES INCLUDING PEPPER, BELL PEPPERS)"
JERK = "Jerk Sauce (PINEAPPLE JUICE, GINGER, HOT PEPPERS, BLACK PEPPER, THYME)"
MAYO = "Mayonnaise  (SOYBEAN OIL, WATER, EGGS, VINEGAR, PAPRIKA, NATURAL FLAVOR)"
MASHED = "Mashed Potatoes (COOKED POTATOES (POTATOES, WATER), WHOLE MILK, BLACK PEPPER)"
BLACK_GARLIC = "Black Garlic Seasoning (FERMENTED BLACK GARLIC, DEHYDRATED VEGETABLES (GARLIC, RED BELL PEPPERS, PARSLEY), SUGAR, SALT, NATURAL BUTTER FLAVOR (MILK), CITRIC ACID, SILICON DIOXIDE (TO PREVENT CAKING), LEMON OIL)"
STEAK_SEASONING = "Steak Seasoning (SALT, DEHYDRATE GARLIC, SPICES, SPICES EXTRACTIVES, EXTRACTIVES OF PAPRIKA)"

def test_garlic_pepper_is_adaptable():
    f = find_pepper(meal(GARLIC_PEPPER))
    assert [x["kind"] for x in f] == ["adaptable"]
    assert "garlic" in f[0]["adaptation"].lower()


def test_red_pepper_flakes_adaptable():
    assert kinds(meal("Red Pepper Flakes")) == ["adaptable"]

def test_standalone_black_pepper_is_omit():
    f = find_pepper(meal("Black Pepper"))
    assert [x["kind"] for x in f] == ["adaptable"]
    assert f[0]["adaptation"] == "Omit."

def test_bell_pepper_adaptable():
    assert kinds(meal("Green Bell Pepper")) == ["adaptable"]
    assert kinds(meal("Sliced Red Bell Pepper")) == ["adaptable"]


def test_pepper_and_onion_mix_is_review():
    assert kinds(meal("Pepper and Onion Mix (SLICED RED PEPPER, SLICED GREEN PEPPER, SLICED RED ONION)")) == ["review"]


def test_compound_butter_with_black_pepper_adaptable():
    assert kinds(meal("Roasted Garlic & Herb Butter (BUTTER (CREAM, SALT), BLACK PEPPER)")) == ["adaptable"]


def test_prepared_sauce_with_pepper_is_block():
    assert kinds(meal(JERK)) == ["block"]


def test_paprika_seasoning_is_block():
    assert kinds(meal("Chesapeake Seasoning (PAPRIKA (SWEET & SMOKED), SPICES INCLUDING BLACK PEPPER)")) == ["block"]


def test_not_spicy_metadata_is_ignored():
    m = meal(GARLIC_PEPPER)
    m["spice_level"] = "Not Spicy"
    assert kinds(m) == ["adaptable"]


@pytest.mark.parametrize("ingredient", [
    "Peppercorn-free Salt",
    "Butter Crackers (FLOUR, SALT)",
    "Cream Cheese (PASTEURIZED MILK AND CREAM, SALT)",
])
def test_no_pepper_false_positives(ingredient):
    assert find_pepper(meal(ingredient)) == []


def test_classify_jerk_is_review():
    assert classify(meal("Chicken", JERK))["status"] == "REVIEW"


def test_classify_jerk_is_dont_waste_the_click_when_blocks_stay_hidden(monkeypatch):
    import src.rules as rules
    monkeypatch.setattr(rules, "PEPPER_BLOCKS_GO_TO_REVIEW", False)
    assert classify(meal("Chicken", JERK))["status"] == "DONT_WASTE_THE_CLICK"


def test_classify_garlic_pepper_only_is_adaptable():
    r = classify(meal("Chicken", GARLIC_PEPPER))
    assert r["status"] == "ADAPTABLE"
    assert r["adaptations"]


def test_classify_garlic_pepper_plus_walnuts_is_exclude():
    assert classify(meal(GARLIC_PEPPER, "Walnut Halves"))["status"] == "EXCLUDE"


def test_classify_review_beats_adaptable():
    r = classify(meal(GARLIC_PEPPER, "Pepper and Onion Mix (SLICED RED PEPPER, SLICED RED ONION)"))
    assert r["status"] == "REVIEW"

def test_mayo_is_known_substitution():
    f = find_pepper(meal(MAYO))
    assert [x["kind"] for x in f] == ["adaptable"]
    assert "mayo" in f[0]["adaptation"].lower()


def test_mashed_potatoes_is_known_substitution():
    f = find_pepper(meal(MASHED))
    assert [x["kind"] for x in f] == ["adaptable"]
    assert "microwave" not in f[0]["adaptation"].lower()


def test_substitution_requires_exact_ingredient_name():
    # A different paprika/pepper product must not inherit the mayo exception.
    assert kinds(meal("Chipotle Mayonnaise (MAYONNAISE, CHIPOTLE PEPPER)")) == ["block"]


def test_classify_mayo_only_meal_is_adaptable():
    r = classify(meal("Chicken", MAYO))
    assert r["status"] == "ADAPTABLE"
    assert r["adaptations"]


def test_substitution_does_not_rescue_cream_sauce_base():
    r = classify(meal(MASHED, "Cream Sauce Base (LIGHT CREAM, WATER)"))
    assert r["status"] == "DONT_WASTE_THE_CLICK"


def test_bell_pepper_inside_seasoning_blend_is_review():
    f = find_pepper(meal(BLACK_GARLIC))
    assert [x["kind"] for x in f] == ["review"]
    assert f[0]["matched"] == ["bell pepper"]


def test_prepared_seasoning_with_paprika_extractive_is_block():
    assert kinds(meal(STEAK_SEASONING)) == ["block"]


@pytest.mark.parametrize("ingredient", [
    "Basil Pesto (BASIL, CANOLA OIL, GARLIC)",
    "BBQ Sauce (WATER, SUGAR, VINEGAR)",
    "Marinara Sauce (TOMATO PUREE, SPICE, SALT)",
    "Chimichurri (PARSLEY, OIL)",
    "Katsu Sauce (SOY SAUCE, SUGAR)",
    "Harissa",
])
def test_named_sauce_is_review(ingredient):
    assert kinds(meal(ingredient)) == ["review"]


def test_named_sauce_with_pepper_is_block():
    assert kinds(meal("BBQ Sauce (WATER, SUGAR, PAPRIKA)")) == ["block"]


def test_classify_bell_pepper_blend_is_review():
    r = classify(meal("Chicken", BLACK_GARLIC))
    assert r["status"] == "REVIEW"
    assert "Black Garlic Seasoning: bell pepper" in r["flags"]


def test_classify_prepared_seasoning_is_review():
    r = classify(meal("Ground Beef", STEAK_SEASONING))
    assert r["status"] == "REVIEW"
    assert "Steak Seasoning: paprika" in r["flags"]


def test_classify_review_lists_the_easy_swaps_too():
    r = classify(meal(GARLIC_PEPPER, BLACK_GARLIC))
    assert r["status"] == "REVIEW"
    assert any(a.startswith("Garlic Pepper") for a in r["adaptations"])


def test_classify_named_sauce_is_review():
    r = classify(meal("Chicken", "Basil Pesto (BASIL, CANOLA OIL, GARLIC)"))
    assert r["status"] == "REVIEW"
