"""
Ingredient-based screening rules for Home Chef meals.
"""

import re

# =====================================================================
# LEGACY: the original string-matching check. Kept only because
# tests/test_rules.py still covers it. Not used by classify().
# =====================================================================
PEPPER_FAMILY = [
    "black pepper", "white pepper", "paprika", "chili", "chile",
    "jalapeño", "chipotle", "serrano", "ancho",
]
BELL_PEPPER = ["bell pepper"]
SAUCE_BLOCKLIST = ["pesto", "bbq sauce", "chimichurri", "harissa", "katsu sauce", "marinara"]
HARD_BLOCKS = ["cream sauce base"]


def is_excluded(text: str) -> bool:
    text_lower = text.lower()
    for term in PEPPER_FAMILY + BELL_PEPPER + SAUCE_BLOCKLIST + HARD_BLOCKS:
        if term in text_lower:
            return True
    return False


# =====================================================================
# PERMANENT: the household's own restriction (pepper). Never changes.
# =====================================================================
PEPPER_TERMS = [
    "black pepper", "white pepper", "crushed red pepper", "red pepper flakes",
    "cayenne", "chili", "chilies", "chile", "chiles", "chilli",
    "jalapeño", "jalapeno", "serrano", "habanero", "chipotle", "ancho",
    "paprika", "piri piri", "piri-piri", "peppers?",
]
_PEPPER_RE = re.compile(r"\b(?:" + "|".join(PEPPER_TERMS) + r")\b", re.IGNORECASE)

# Bell/colored peppers: "red bell pepper", "green pepper", "bell peppers".
# Lookbehind/lookahead keep "crushed red pepper" and "red pepper flakes" restricted.
_BELL_RE = re.compile(
    r"(?<!crushed )\b(?:(?:red|green|yellow|orange)\s+(?:bell\s+)?|bell\s+)peppers?\b(?!\s+flakes)",
    re.IGNORECASE,
)

# Prepared sauces that always go to REVIEW, even when no pepper word shows up in
# their ingredient text, so a person can decide whether to swap or skip them.
SAUCE_REVIEW_TERMS = ["pesto", "bbq sauce", "chimichurri", "harissa", "katsu sauce", "marinara"]

# True: a prepared component that contains pepper (a seasoning blend, sausage,
# sauce...) sends the meal to REVIEW so a person can decide whether to swap or
# omit it. Only an integral Cream Sauce Base is still DONT_WASTE_THE_CLICK.
# False restores the old behavior (those meals are hidden as DONT_WASTE_THE_CLICK).
PEPPER_BLOCKS_GO_TO_REVIEW = True

# Ingredients the household can swap for its own version.
# Key: lowercase ingredient name (the text before the first parenthesis).
# To add one: add a line here. To retire one: delete it.
KNOWN_SUBSTITUTIONS = {
    "mayonnaise": "Use your own mayo.",
    "mashed potatoes": "Use your own mashed potatoes.",
}

def _ingredient_name(ingredient: str) -> str:
    return ingredient.split(" (")[0].strip()


def _pepper_adaptation(name: str):
    n = name.lower().strip()
    if n in KNOWN_SUBSTITUTIONS:
        return KNOWN_SUBSTITUTIONS[n]
    if n.startswith("garlic pepper"):
        return "Replace with garlic salt or garlic powder."
    if re.fullmatch(r"(?:black |white )?pepper|red pepper flakes|crushed red pepper", n):
        return "Omit."
    if "butter" in n:
        return "Use plain butter."
    return None


def find_pepper(meal: dict) -> list[dict]:
    """One finding per ingredient. kind: adaptable | review | block."""
    findings = []
    for ingredient in meal.get("ingredients", []):
        name = _ingredient_name(ingredient)
        before = len(findings)  # NEW

        # Mixed components (e.g. "Pepper and Onion Mix") can't be simply picked apart.
        if "mix" in name.lower() and (_BELL_RE.search(ingredient) or _PEPPER_RE.search(name)):
            findings.append({"kind": "review", "evidence": ingredient,
                             "matched": ["mixed pepper"], "adaptation": None})
            continue

        without_bell = _BELL_RE.sub(" ", ingredient)
        hits = sorted({m.group(0).lower() for m in _PEPPER_RE.finditer(without_bell)})

        if hits:
            adaptation = _pepper_adaptation(name)
            findings.append({
                "kind": "adaptable" if adaptation else "block",
                "evidence": ingredient, "matched": hits, "adaptation": adaptation,
            })
        elif _BELL_RE.search(ingredient):
            if _BELL_RE.search(name):
                findings.append({"kind": "adaptable", "evidence": ingredient,
                                 "matched": ["bell pepper"], "adaptation": "Remove the bell pepper."})
            else:
                findings.append({"kind": "review", "evidence": ingredient,
                                 "matched": ["bell pepper"], "adaptation": None})

        # NEW: a named sauce with no pepper finding still goes to REVIEW.
        if len(findings) == before:
            sauce = next((s for s in SAUCE_REVIEW_TERMS if s in name.lower()), None)
            if sauce:
                findings.append({"kind": "review", "evidence": ingredient,
                                 "matched": [sauce], "adaptation": None})
    return findings

# =====================================================================
# TEMPORARY: guest allergies. When the guest leaves, set
# GUEST_PRESENT = False. To remove entirely, delete this section and
# tests/test_allergens.py.
# =====================================================================
GUEST_PRESENT = False
GUEST_ALLERGENS = {
    "fish": [
        "salmon", "snapper", "tuna", "cod", "haddock", "halibut", "trout",
        "tilapia", "mahi-mahi", "mahi mahi", "bass", "catfish", "anchovy",
        "anchovies", "sardine", "mackerel", "herring", "pollock", "bonito",
        "fish",
    ],
    "shellfish": [
        "shrimp", "prawn", "crab", "lobster", "crayfish", "crawfish",
        "langoustine", "clam", "mussel", "oyster", "scallop", "squid",
        "octopus", "abalone",
    ],
    "peanut": ["peanut"],
    "tree_nut": [
        "almond", "cashew", "walnut", "pecan", "pistachio", "hazelnut",
        "filbert", "macadamia", "brazil nut", "pine nut", "pinenut",
    ],
}

# Phrases that contain an allergen word but are not the allergen.
ALLERGEN_FALSE_POSITIVES = ["oyster mushroom", "crab apple"]


def _compile(terms):
    return re.compile(
        r"\b(?:" + "|".join(re.escape(t) for t in terms) + r")s?\b",
        re.IGNORECASE,
    )


_ALLERGEN_PATTERNS = {k: _compile(v) for k, v in GUEST_ALLERGENS.items()}


def find_guest_allergens(meal: dict) -> list[dict]:
    """Return one finding per (ingredient, allergen_type) match."""
    if not GUEST_PRESENT:
        return []
    findings = []
    for ingredient in meal.get("ingredients", []):
        text = ingredient
        for phrase in ALLERGEN_FALSE_POSITIVES:
            text = re.sub(re.escape(phrase), " ", text, flags=re.IGNORECASE)
        for allergen_type, pattern in _ALLERGEN_PATTERNS.items():
            match = pattern.search(text)
            if match:
                findings.append({
                    "allergen_type": allergen_type,
                    "evidence": ingredient,
                    "matched": match.group(0),
                    "location": "ingredient",
                })
    return findings


# =====================================================================
# CLASSIFICATION: combines the sections above.
# =====================================================================
def _flag(evidence: str, matched) -> str:
    """Short reason for display, never cut off: 'Steak Seasoning: paprika'."""
    if isinstance(matched, (list, tuple)):
        matched = ", ".join(matched)
    return f"{_ingredient_name(evidence)}: {matched}"


def classify(meal: dict) -> dict:
    """Precedence: EXCLUDE > DONT_WASTE_THE_CLICK > REVIEW > ADAPTABLE > UNCLASSIFIED."""
    allergens = find_guest_allergens(meal)
    if allergens:
        return {"status": "EXCLUDE", "reason": "Contains a guest allergen.",
                "evidence": [f["evidence"] for f in allergens], "adaptations": [],
                "flags": [_flag(f["evidence"], f["matched"]) for f in allergens]}

    cream = [i for i in meal.get("ingredients", []) if i.lower().startswith("cream sauce base")]
    pepper = find_pepper(meal)
    blocks = [f for f in pepper if f["kind"] == "block"]
    adaptable = [f for f in pepper if f["kind"] == "adaptable"]
    adaptations = [f"{_ingredient_name(f['evidence'])}: {f['adaptation']}" for f in adaptable]

    if cream or (blocks and not PEPPER_BLOCKS_GO_TO_REVIEW):
        reason = ("Integral Cream Sauce Base is not practical to replace."
                  if cream else "Prepared component contains pepper or paprika.")
        return {"status": "DONT_WASTE_THE_CLICK", "reason": reason,
                "evidence": cream + [f["evidence"] for f in blocks], "adaptations": [],
                "flags": [f"{_ingredient_name(i)}: integral to the dish" for i in cream]
                         + [_flag(f["evidence"], f["matched"]) for f in blocks]}

    # With PEPPER_BLOCKS_GO_TO_REVIEW, prepared components that contain pepper land here too.
    flagged = [f for f in pepper if f["kind"] in ("review", "block")]
    if flagged:
        reason = ("Prepared component contains pepper or paprika; decide whether to swap or omit it."
                  if blocks else "Combined, mixed, or sauce component needs a human look.")
        return {"status": "REVIEW", "reason": reason,
                "evidence": [f["evidence"] for f in flagged], "adaptations": adaptations,
                "flags": [_flag(f["evidence"], f["matched"]) for f in flagged]}

    if adaptable:
        return {"status": "ADAPTABLE", "reason": "Pepper is removable or replaceable.",
                "evidence": [f["evidence"] for f in adaptable], "adaptations": adaptations,
                "flags": [_flag(f["evidence"], f["matched"]) for f in adaptable]}

    # Unknown seasoning blends and coconut are not handled yet.
    return {"status": "UNCLASSIFIED", "reason": "No rule matched yet.", "evidence": [],
            "adaptations": [], "flags": []}

## Temporary pass-through, kept because other code may import it.
def evaluate_meals(meals):
    return meals