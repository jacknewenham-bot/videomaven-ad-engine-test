"""The diversity test from the meta-ad-concepts skill.

A concept counts as new only if it changes at least one of: avatar, desire,
awareness stage, messenger, or core visual. Anything else is a variation.
The batch also needs enough spread across desires, awareness, avatars, and formats.
"""

DIVERSITY_FIELDS = ("avatar", "desire", "awareness", "messenger", "visual")

TARGETS = {"min_concepts": 5, "max_concepts": 10, "desires": 3, "awareness": 2, "avatars": 2, "formats": 3}


def _key(concept: dict) -> tuple:
    return tuple(str(concept.get(f, "")).strip().lower() for f in DIVERSITY_FIELDS)


def check(concepts: list) -> dict:
    variations = []
    seen = {}
    for c in concepts:
        k = _key(c)
        if k in seen:
            variations.append({"id": c.get("id"), "same_as": seen[k]})
        else:
            seen[k] = c.get("id")

    def distinct(field):
        return len({str(c.get(field, "")).strip().lower() for c in concepts if c.get(field)})

    counts = {
        "concepts": len(concepts) - len(variations),
        "desires": distinct("desire"),
        "awareness": distinct("awareness"),
        "avatars": distinct("avatar"),
        "formats": distinct("format"),
    }
    gaps = []
    if counts["concepts"] < TARGETS["min_concepts"]:
        gaps.append(f"Only {counts['concepts']} distinct concepts; aim for {TARGETS['min_concepts']} to {TARGETS['max_concepts']}.")
    if counts["concepts"] > TARGETS["max_concepts"]:
        gaps.append(f"{counts['concepts']} concepts; cut to the strongest {TARGETS['max_concepts']}.")
    for field in ("desires", "awareness", "avatars", "formats"):
        if counts[field] < TARGETS[field]:
            gaps.append(f"Only {counts[field]} {field}; need at least {TARGETS[field]}.")
    return {"counts": counts, "variations": variations, "gaps": gaps, "passes": not variations and not gaps}
