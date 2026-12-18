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
HOT_HONEY = "Hot Honey (HONEY, CHILI PEPPER, VINEGAR, NATURAL FLAVOR)"
RANCH = "Buttermilk Ranch Dressing (BUTTERMILK (CULTURED PASTEURIZED PART-SKIM MILK, NONFAT MILK POWDER, SALT), SOYBEAN OIL AND/OR CANOLA OIL, WATER, EGG YOLK, CONTAINS LESS THAN 2% OF: DEHYDRATED GARLIC, DEHYDRATED ONION, DISTILLED VINEGAR, NATURAL FLAVORS, PHOSPHORIC ACID, SALT, SPICES (CONTAINS MUSTARD), XANTHAN GUM)"
TUSCAN_BUTTER = "Tuscan Herb Butter (BUTTER (CREAM, SALT), TOMATO PASTE, GARLIC, BASIL, SALT, BLACK PEPPER, CRUSHED RED PEPPER, PARSLEY, OREGANO, CORN STARCH)"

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


def test_classify_jerk_is_dont_waste_the_click():
    assert classify(meal("Chicken", JERK))["status"] == "DONT_WASTE_THE_CLICK"


def test_classify_paprika_blend_is_dont_waste_the_click_when_blocks_stay_hidden(monkeypatch):
    import src.rules as rules
    monkeypatch.setattr(rules, "PEPPER_BLOCKS_GO_TO_REVIEW", False)
    assert classify(meal("Ground Beef", STEAK_SEASONING))["status"] == "DONT_WASTE_THE_CLICK"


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


def test_hot_honey_with_chili_is_block():
    assert kinds(meal(HOT_HONEY)) == ["block"]


def test_hot_honey_by_name_alone_is_block():
    assert kinds(meal("Hot Honey")) == ["block"]


@pytest.mark.parametrize("ingredient", [
    HOT_HONEY,
    "Hot Honey (HONEY, CAYENNE PEPPER, VINEGAR)",
    "Hot Honey (HONEY, HABANERO, VINEGAR)",
    "Hot Honey (HONEY, SPICES, VINEGAR, NATURAL FLAVOR)",
    "Hot Honey",
])
def test_classify_hot_honey_is_dont_waste_the_click(ingredient):
    r = classify(meal("Chicken", ingredient))
    assert r["status"] == "DONT_WASTE_THE_CLICK"
    assert r["flags"][0].startswith("Hot Honey")


def test_plain_honey_is_not_flagged():
    assert find_pepper(meal("Honey (HONEY)")) == []


@pytest.mark.parametrize("ingredient", [
    "Spicy Mayo (MAYONNAISE, SUGAR)",
    "Spicy Brown Mustard (VINEGAR, MUSTARD SEED)",
    "Spicy Honey",
    "Hot Sauce",
    "Harissa",
])
def test_spicy_ingredient_names_are_block(ingredient):
    assert kinds(meal(ingredient)) == ["block"]


@pytest.mark.parametrize("ingredient", [
    "Sriracha",
    "Sriracha Sauce (WATER, SUGAR, GARLIC)",
    "Sambal Oelek",
    "Gochujang Sauce (WATER, SUGAR, SOY SAUCE)",
])
def test_chili_condiment_names_are_dont_waste_the_click(ingredient):
    assert classify(meal("Chicken", ingredient))["status"] == "DONT_WASTE_THE_CLICK"


def test_classify_spicy_ingredient_is_dont_waste_the_click():
    r = classify(meal("Chicken", "Sriracha"))
    assert r["status"] == "DONT_WASTE_THE_CLICK"
    assert r["flags"] == ["Sriracha: sriracha"]


def test_spicy_meal_name_alone_is_not_flagged():
    m = meal("Chicken", "Green Beans")
    m["name"] = "Spicy Red Curry Chicken"
    assert find_pepper(m) == []


@pytest.mark.parametrize("ingredient", [
    "Taco Seasoning (CHILI PEPPER, CUMIN, SALT)",
    "Enchilada Sauce (WATER, CHILE, PAPRIKA, SALT)",
    "Chipotle Crema (SOUR CREAM, CHIPOTLE PEPPER)",
    "Crispy Jalapenos (JALAPENO PEPPERS, FLOUR)",
    "Red Curry Paste (CHILI, GARLIC, LEMONGRASS)",
    "Poblano Peppers",
])
def test_chili_component_is_dont_waste_the_click(ingredient):
    assert classify(meal("Chicken", ingredient))["status"] == "DONT_WASTE_THE_CLICK"


@pytest.mark.parametrize("ingredient", [
    STEAK_SEASONING,
    "Caesar Dressing (SOYBEAN OIL, WATER, BLACK PEPPER)",
    "Italian Pork Sausage (PORK, SALT, PAPRIKA)",
])
def test_paprika_or_black_pepper_component_stays_review(ingredient):
    assert classify(meal("Chicken", ingredient))["status"] == "REVIEW"


def test_one_chili_component_beats_a_swappable_one():
    r = classify(meal(STEAK_SEASONING, "Chipotle Crema (SOUR CREAM, CHIPOTLE PEPPER)"))
    assert r["status"] == "DONT_WASTE_THE_CLICK"
    assert "Steak Seasoning: paprika" in r["flags"]


def test_unspecified_spices_in_dressing_is_review():
    f = find_pepper(meal(RANCH))
    assert [x["kind"] for x in f] == ["review"]
    assert f[0]["matched"] == ["unspecified spices"]


def test_spices_with_a_named_pepper_keep_the_pepper_finding():
    assert kinds(meal("Seasoning (SALT, SPICES, PAPRIKA)")) == ["block"]


def test_allspice_is_not_unspecified_spices():
    assert find_pepper(meal("Pumpkin Pie Filling (PUMPKIN, ALLSPICE)")) == []


def test_classify_unspecified_spices_beats_adaptable():
    r = classify(meal("Boneless Pork Chops", RANCH, TUSCAN_BUTTER))
    assert r["status"] == "REVIEW"
    assert "Buttermilk Ranch Dressing: unspecified spices" in r["flags"]
    assert any(a.startswith("Tuscan Herb Butter") for a in r["adaptations"])


def test_unspecified_spices_can_be_switched_off(monkeypatch):
    import src.rules as rules
    monkeypatch.setattr(rules, "FLAG_UNSPECIFIED_SPICES", False)
    assert classify(meal("Boneless Pork Chops", RANCH, TUSCAN_BUTTER))["status"] == "ADAPTABLE"
