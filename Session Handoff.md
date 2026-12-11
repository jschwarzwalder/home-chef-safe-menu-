# Session Handoff — October 16, 2026

## Where We Left Off

We are building the **Home Chef Safe Menu** project.

Repository:

```text
C:\Users\jschw\GitHub\home-chef-safe-menu\repo
```

The authoritative long-term project description is now in:

```text
Master Project Notes
```

`README.md` remains the project-facing documentation.

This handoff is intentionally shorter than the Master Project Notes. It records **current development state and recent decisions**, not the entire project history.

**(updated Oct 16)** The practical rule engine now exists and runs end to end on real menu JSON. All work is committed locally (HEAD `5b821f5`). **Run `git push`**: the branch is 4 commits ahead of origin and the push has not been confirmed.

---

## Current Environment

Python:

```text
Python 3.14.6
```

Project virtual environment:

```text
repo\.venv
```

Use the repository-level `.venv`.

PowerShell should show:

```text
(.venv)
```

Do not use:

```text
C:\Users\jschw\GitHub\home-chef-safe-menu\.venv
```

The separate `homechef` environment is also not the project environment.

---

## Changes Since the October 13 Handoff (new Oct 16)

**Tests are green: 141 passing.** Use `python -m pytest`.

**The rule engine is implemented in `src/rules.py`**, one file with bannered sections:

- **PERMANENT: household pepper restriction.** `PEPPER_TERMS`, `_PEPPER_RE`, `_BELL_RE`, `KNOWN_SUBSTITUTIONS`, `_pepper_adaptation`, `find_pepper`. It never changes.
- **TEMPORARY: guest allergies.** `GUEST_PRESENT`, `GUEST_ALLERGENS`, `find_guest_allergens`. When the guest leaves, set `GUEST_PRESENT = False`. To remove entirely, delete this section and `tests/test_allergens.py`.
- **CLASSIFICATION.** `classify(meal)` returns `status`, `reason`, `evidence`, and `adaptations`.

**Shifts in logic since the last handoff:**

- **Pepper is now detected in ingredient text, not by title or metadata.** Paprika counts as pepper (decided). `spice_level` and meal titles are ignored.
- **Pepper findings have three kinds.**
  - `adaptable`: standalone Black Pepper or Red Pepper Flakes (omit), Garlic Pepper (garlic salt or powder), bell pepper as its own ingredient (remove), compound butter (plain butter), and anything in `KNOWN_SUBSTITUTIONS`.
  - `review`: mixed components such as "Pepper and Onion Mix", which can't be picked apart.
  - `block`: a prepared component whose ingredient text contains a pepper term and has no known adaptation. This maps to DON'T WASTE THE CLICK.
- **`KNOWN_SUBSTITUTIONS` is the place for household workarounds.** It matches by exact ingredient name, so "Mayonnaise" is rescued but "Chipotle Mayonnaise" is not. Currently it holds Mayonnaise ("use your own mayo") and Mashed Potatoes ("use your own mashed potatoes"). To add a workaround, add one line to the dict. It only affects pepper findings, so allergens and Cream Sauce Base still outrank it.
- **PROMISING is not emitted yet.** `classify` returns `UNCLASSIFIED` when no rule matched. Unknown seasoning blends and coconut are not handled, so calling a meal PROMISING would claim more than the code checks.
- **Status precedence changed** to EXCLUDE > DONT_WASTE_THE_CLICK > REVIEW > ADAPTABLE > UNCLASSIFIED. DONT_WASTE_THE_CLICK is now an implemented status that outranks REVIEW.
- **Guest allergen matching uses word boundaries**, so nutmeg and butternut do not match. Sesame, coconut, and oyster mushroom are not flagged.
- **Dead code was deleted:** `src/classifier.py`, `is_excluded` and the legacy pepper lists, `evaluate_meals`, and `tests/test_rules.py`. Nothing else referenced them.
- **New tool:** `python -m tools.screen_menu <json> [--all]`. By default it shows the non-excluded meals grouped by status. `--all` also shows EXCLUDE and DON'T WASTE THE CLICK meals with evidence. This replaced `tools/screen_allergens.py`.

**Real results (`data/19-oct-2026-clean.json`, 26 meals):**

- **ADAPTABLE (4):** Classic Chicken Parmesan, Fuss-Free Fig Mostarda Chicken (mayo), French Onion Soup (butter), Sheet Pan Mango Coconut Chicken (Garlic Pepper).
- **DONT_WASTE_THE_CLICK (19):** mostly paprika in seasoning blends, plus Cream Sauce Base.
- **EXCLUDE (3):** two salmon meals and the cashew chicken.

**Known gap between the code and the rules below:** the Seasoning Blends section says a blend is not an automatic block. The current code blocks any blend whose ingredient text contains a pepper term, including paprika-only blends. That is stricter than the rules and is why only 4 meals survive. See open decision A.

---

## Earlier Changes (August 28 and October 13 Handoffs)

**`--amount` semantics changed.** `is_included` in `src/clean_menu.py` now returns `MIN_SERVINGS <= meal_amount <= amount` (`MIN_SERVINGS = 2`).

- `--amount 2` returns only 2-serving meals.
- `--amount 4` returns 2-serving and 4-serving meals. A 2-serving meal can be doubled, and it helps to know what the guest might want to eat.
- 0- and 1-serving meals are never included.
- `get_meal_amount` is unchanged: an explicit 0 stays 0, and missing servings default to 2.
- Against `tests/fixtures/sample-menu.json`: 4 meals for `amount=2`, 7 for `amount=4`. Meals 1011-1014 are 1-serving and are dropped.

**Guest allergies were added.** The guest is allergic to fish, shellfish, and nuts (including peanuts). Confirmed allergens are a hard `EXCLUDE` gate that applies before ranking. They are never "adaptable", unlike pepper. The full rules are in the Master Project Notes. **(updated Oct 16)** This is now implemented in `find_guest_allergens` and `classify`. See the status precedence above.

**Open decisions (updated Oct 16):**

- **C. Coconut.** It is REVIEW until the guest's coconut avoidance is specified. Not implemented, so Mango Coconut Chicken currently shows ADAPTABLE, which over-promises. If the guest must avoid coconut, add it to the hard allergen vocabulary instead.
- **A. Paprika-only seasoning blends → REVIEW** instead of DONT_WASTE_THE_CLICK, since the household makes its own blends. This could rescue Marinara Pork Chop (Rotisserie seasoning), Tomato-y Turkey Meatballs and Herby Tzatziki Chicken (Chimichurri seasoning), and Mediterranean Pork Wraps (Seasoned Salt).
- **Unknown seasoning blend and unknown pesto → REVIEW.** Not implemented.
- **Pre-seasoned components** are only caught today if their ingredient text contains a pepper term. There is no dedicated rule yet.
- Raw eggs are not in the allergy rules. Decide between a guest allergen (EXCLUDE) and a preparation concern (REVIEW).
- Tier fallback: decide how to re-include Culinary Collection and Premium (a flag, or an automatic fallback when fewer than 3 Standard candidates survive screening).
- Minced Garlic and Chili Pepper (Seoul Beef) is blocked, though it is arguably a replaceable standalone item. Review later.
- Not checked yet: recipe instructions, `contains` and `may contain` statements. The fixtures have no such fields.

---

## Current Repository

Primary files:

```text
src/parser.py
src/rules.py
src/clean_menu.py
src/output.py
src/debug_html.py
tools/homechef_urls.py
tools/screen_menu.py
main.py
tests/
data/
requirements.txt
run.ps1
README.md
Session Handoff.md
```

**(updated Oct 16)** `tools/screen_menu.py` is new. `src/classifier.py` is deleted. `main.py` is the old HTML-scraper debug script. It still runs and was left alone, and it may have an unused `build_output_json` import. Whether to delete it, or point it at `classify` on the JSON, is undecided.

Tests: `tests/test_allergens.py` (guest), `tests/test_pepper.py` (pepper, substitutions, classify precedence), `tests/test_classify.py`, plus the existing parser, cleaner, and URL tests.

Important captured data:

```text
data/31-aug-2026.json
data/19-oct-2026-clean.json
```

Parser tests and fixtures exist under:

```text
tests/
tests/fixtures/
```

Before doing anything else next session:

```powershell
git status
python -m pytest
python -m tools.screen_menu data\19-oct-2026-clean.json
```

Expect a clean tree, 141 passing tests, and the 4 ADAPTABLE meals listed above.

---

# Important Architectural State

The project has moved away from HTML scraping as its primary data source.

Current intended pipeline:

```text
Home Chef structured JSON
        ↓
JSON parser
        ↓
Normalized meal objects
        ↓
Practical screening
        ↓
Candidate shortlist
        ↓
Human investigation/selection
```

The captured Home Chef JSON is the important development fixture.

**Do not restart parser development unless the tests or actual data show a problem.**

**(updated Oct 16)** Practical screening is now connected to the JSON meal objects through `classify`. The remaining work is the REVIEW rules and the shortlist step.

---

# Current Project Philosophy

The project is **not** trying to make an absolute medical safety determination.

It is a **practical meal-triage tool**.

The question is:

> Which meals are worth spending limited attention on, given what can realistically be removed or substituted without turning dinner into a project?

The computer should eliminate obvious time-wasters and surface useful candidates.

The human makes the final decision.

The tool never describes a meal as "safe". Its output says it is a screening result, not a medical safety determination.

---

# Major Rule Correction From Earlier Notes

The older allergy-rule description was too conservative for the actual household workflow.

The current model is:

```text
PROBLEMATIC?
      ↓
CAN IT BE ADAPTED?
      ↓
IS THE ADAPTATION WORTH THE EFFORT?
```

Those are three separate questions.

The presence of pepper does **not** automatically mean "reject."

---

# Current Practical Screening Rules

## Bell Pepper

Bell pepper is generally removable.

```text
Bell Pepper
    ↓
remove it
    ↓
KEEP CANDIDATE
```

Do **not** automatically exclude a meal because it contains bell pepper.

---

## Standalone Garlic Pepper

Standalone Garlic Pepper is generally replaceable.

Typical household substitutions:

```text
Garlic Salt
Garlic Powder
```

Therefore:

```text
Standalone Garlic Pepper
    ↓
ADAPTABLE
```

Keep the meal as a candidate.

---

## Pepper in Instructions

Pepper appearing only in cooking instructions is normally ignored.

The household is accustomed to simply skipping it.

Example:

```text
Season with pepper.
```

This does not make the meal a bad candidate.

(updated Oct 16: not implemented or testable yet, because the fixtures have no instructions field.)

---

## Compound Butter

Compound butter is generally adaptable.

Examples:

```text
Herb Butter
Compound Butter
Beurre Blanc Butter
```

Plain butter may be substituted when practical.

Do not automatically reject these meals.

---

## Known Household Substitutions (new Oct 16)

Some prepared ingredients the household simply replaces with its own version. Examples are Mayonnaise and Mashed Potatoes. These live in `KNOWN_SUBSTITUTIONS` in `src/rules.py` and are matched by exact ingredient name. A meal blocked only by such an ingredient is ADAPTABLE.

Do not suggest microwaving potatoes as a workaround.

---

## Cream Sauce Base

An integral prepared Home Chef Cream Sauce Base is a hard practical block.

The issue is not merely pepper.

The issue is that recreating or replacing the component can turn a normal meal into a substantial cooking/research project.

```text
Integral Cream Sauce Base
    ↓
DON'T WASTE THE CLICK
```

---

## Prepared Pepper-Containing Sauces

A major prepared sauce containing problematic seasoning is generally not worth investigating when replacing it would require substantial research or recreation.

This is especially important for weeknight meals.

A theoretical substitution is not enough.

If replacing the sauce turns:

```text
30-minute meal
```

into:

```text
research + shopping + recipe recreation + extended cooking
```

the meal should generally be removed from the candidate pool.

---

## Pre-Seasoned Components

Avoid pre-seasoned/prepared seasoned components when the seasoning cannot be controlled.

Examples:

```text
Pre-seasoned potatoes
Seasoned potatoes
Pre-seasoned protein
Prepared seasoned components
```

The concern is both seasoning control **and** preserving the time-saving purpose of the meal.

Do not recommend replacing a Home Chef pre-cooked component with cooking the equivalent ingredient from scratch as though that were a trivial substitution.

Also:

> Do not suggest microwaving potatoes as a workaround.

That has already proven to be an undesirable solution.

---

# Seasoning Blends

Seasoning blends are **not automatic exclusions**.

This is an important correction to the older rules.

(updated Oct 16: the code does not yet follow this section. See "Known gap" above and open decision A.)

### Known problematic blend

If the actual ingredients clearly contain a prohibited ingredient:

```text
EXCLUDE / DON'T WASTE THE CLICK
```

### Unknown blend

If Home Chef gives only something like:

```text
Southwest Seasoning
Steak Seasoning
House Seasoning
```

without enough information:

```text
🟡 REVIEW
```

Do not automatically reject it.

### Potentially replaceable blend

The household already makes and uses its own seasoning blends.

Examples of available household-style substitutions include:

* homemade chili-style blend without chilis, paprika, or pepper
* herbs de Provence
* za'atar
* garlic-based seasonings

Therefore the tool should **flag the blend and let the user decide whether an existing substitute works**.

Do not assume that an unknown blend is safe.

Do not assume that an unknown blend is automatically unusable.

---

# Spicy-Sounding Meal Titles

A spicy-sounding title is **not a first-pass rejection**.

Examples:

```text
Spicy Chicken
Chipotle Beef
Cajun Chicken
Black Pepper Steak
```

Title language is evidence, but actual ingredient/component data is more useful.

The practical workflow is:

1. First find at least three meals that actually sound appealing.
2. If there are enough good choices, spicy-sounding meals can remain lower priority.
3. If fewer than three appealing candidates survive, reconsider these meals during the second pass.

The goal is **choice**, not maximum conservatism.

---

# Minimum Candidate Rule

The practical target is:

```text
AT LEAST 3 meals the user would actually consider eating
```

The first pass should therefore be intentionally generous enough to preserve choice.

Conceptually:

```text
FULL MENU
    ↓
FIRST PASS
    ↓
obvious time-wasters removed
    ↓
Do we have ≥ 3 appealing candidates?
       │
       ├── YES → continue
       │
       └── NO → reconsider adaptable/review candidates
```

A result of zero or one technically "safe" meals is not useful if several meals could have been practically adapted.

(updated Oct 16: the current menu yields 4 ADAPTABLE meals, one of which, Mango Coconut, still needs the coconut rule. The second pass that reconsiders review candidates is not built.)

---

# Candidate Categories

The rule engine should move toward these practical categories:

### 🟢 PROMISING

Straightforward meal with little/no adaptation required.

(updated Oct 16: not emitted yet. `classify` returns `UNCLASSIFIED` until unknown blends and coconut are handled.)

### 🟢 ADAPTABLE

A known, practical substitution/removal works.

Examples:

```text
Bell Pepper → remove
Garlic Pepper → garlic powder/salt
Instruction pepper → omit
Compound butter → plain butter
Mayonnaise → use your own
Mashed Potatoes → use your own
```

### 🟡 REVIEW

Something needs a human judgment or additional recipe inspection.

Examples:

```text
Unknown seasoning blend
Ambiguous seasoning system
Unclear prepared component
Mixed pepper component (implemented)
```
### 🔴 EXCLUDE

A guest allergen (fish, shellfish, peanut, tree nut) is confirmed. This is a compatibility gate, not an effort judgment. Salmon, Walnut Halves, and Peanut Butter are examples. A meal with Garlic Pepper plus walnuts is EXCLUDE, because the adaptable pepper never masks the allergen.


### 🔴 DON'T WASTE THE CLICK

The available information already indicates that investigation is unlikely to be worth the user's time.

Examples:

```text
Integral Cream Sauce Base
Major prepared pepper-containing sauce
Pre-seasoned component
Prepared component that cannot practically be adapted
```

---

# Website Workflow Discovery

The Home Chef website does not always use the exact meal title we see in other data.

A recipe URL may not take directly to the exact cart-selection page.

Example behavior observed:

A meal described as:

```text
Low-Carb Lemony Chicken Piccata
```

was actually presented in the user's available menu as:

```text
Quick Chicken Piccata
```

The user found it by visually searching the Express menu.

Therefore:

> Do not depend on exact title matching for ordering/navigation.

Preserve:

* meal ID
* recipe URL
* calendar URL when available
* meal title

The human-facing output must include a clickable Home Chef link whenever one is available.

The link is needed so the user can:

1. inspect the recipe
2. resolve ambiguous ingredients
3. locate the meal
4. add it to the cart

(updated Oct 16: `tools/screen_menu.py` does not print links yet.)

---

# Recent Real-World Validation

The practical rules were tested against an actual Home Chef selection.

Final selected meals for the September 2 delivery were:

```text
Tzatziki Trout
Rotisserie-Style Chicken with Herb Butter
Pork Chop with Pear-Fig Chutney
Quick Chicken Piccata
```

The order also included:

```text
Cheddar & Monterey Grilled Cheese
Caramel Apple Blossoms
```

The four entrée choices demonstrate useful variety:

```text
Fish
Chicken
Pork
Chicken
```

and included both standard meal kits and an Express meal.

The Rotisserie-Style Chicken meal also demonstrated that a broth concentrate can be practically substituted when the household has an appropriate Better Than Bouillon-style replacement, while the seasoning can be recreated from known ingredients.

This is a useful example of why **practical adaptability** matters more than simplistic keyword rejection.

(updated Oct 16: that selection included fish, which is now a guest allergen and an EXCLUDE.)

---

# Tier / Cost Priority

Goal: find the cheapest meals first, and only add Culinary Collection and Premium meals if there aren't enough good choices.

**Current behavior:** the cleaner filters out Premium and Culinary Collection entirely. They were being mixed into the list without being labeled, which defeated the cheapest-first goal.

**Future feature:** an option to add them back as a fallback pool, with the tier clearly shown on each meal.

Preferred ordering priority:

```text
Standard
    ↓
Culinary Collection
    ↓
Premium
```

Important:

```text
Premium ≠ difficult
Culinary Collection ≠ difficult
```

Tier describes purchasing/pricing priority, not cooking effort.

---

# Current Technical Milestone

**(updated Oct 16)** The project is currently at:

```text
structured Home Chef JSON
        ↓
existing parser
        ↓
normalized meal objects
        ↓
PRACTICAL RULE ENGINE  ← implemented for allergens, pepper, Cream Sauce Base
        ↓
candidate classification  ← classify(); REVIEW rules for blends/coconut still open
        ↓
shortlist  ← next
        ↓
human selection
```

Do **not** restart the project.

Do **not** rebuild the HTML scraper.

Do **not** solve Cloudflare.

Do **not** build a dashboard.

Do **not** add unrelated integrations.

---

# Next Development Session

Start with:

```powershell
cd C:\Users\jschw\GitHub\home-chef-safe-menu\repo
.\.venv\Scripts\Activate.ps1
git push
git status
python -m pytest
```

Then pick one open decision (C or A above, or unknown blend → REVIEW) and add **one failing behavior test** for it first.

Original first real cases (updated Oct 16):

```text
Bell Pepper → adaptable                        DONE
Garlic Pepper → adaptable                      DONE
Instruction-only pepper → adaptable            not testable (no instructions field)
Compound Butter → adaptable                    DONE
Cream Sauce Base → don't waste the click       DONE
Pre-seasoned component → don't waste the click partial (pepper terms only)
Unknown seasoning blend → review               OPEN
Salmon → EXCLUDE                               DONE
Walnut Halves → EXCLUDE                        DONE
Peanut Butter → EXCLUDE                        DONE
Garlic Pepper + Walnut Halves → EXCLUDE        DONE
```

Implement only the smallest behavior required by the test.

Run:

```powershell
python -m pytest
python -m tools.screen_menu data\19-oct-2026-clean.json
```

Inspect the actual output before making the next change.

---

# Git / Documentation State

The previous README merge conflict has been resolved.

Do not reopen or recreate that conflict.

`README.md` and the Master Project Notes should not become competing sources of truth.

Use:

```text
README.md
    ↓
project-facing documentation

Master Project Notes
    ↓
authoritative project behavior/architecture/rules

Session Handoff
    ↓
where development resumes next time
```

Do not turn the Session Handoff into a daily journal.

Only add information that will materially help resume work.

---

# Important Stopping Rule

Work in small milestones.

For each meaningful change:

```text
inspect
→ change one thing
→ test
→ inspect output
→ fix specific problem
→ test again
→ commit
→ stop
```

When the current milestone works:

> **STOP.**

Do not invent additional work just because it could eventually be useful.

Working notes (new Oct 16):

- Verify that a pasted file or script actually replaced the old one before debugging output. Twice this session, results came from stale versions of `rules.py` and `screen_menu.py`.
- `git add` the specific paths you changed, then check `git status`. `tools/` was missed once.
- Delete dead code together with its tests. Check with `Select-String` that nothing else imports it first.

---

# Immediate Resume Point

**(updated Oct 16)** The next useful question is:

> **Should paprika-only seasoning blends, unknown blends, and coconut become REVIEW, so the engine matches the practical rules instead of blocking 19 of 26 meals?**

The parser discovery is done, and the first version of the practical rule engine is working and committed.

The next step is to add the REVIEW rules **carefully and test-first**, using the real captured menu data rather than inventing a giant speculative keyword list.
