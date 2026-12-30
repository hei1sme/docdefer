"""Which layout families belong to which part. Drawn once, before any model was run."""

import random

FAMILIES = [
    "vat_classic",
    "letterhead",
    "receipt",
    "bilingual_grid",
    "side_panel",
    "utility",
    "hotel",
    "restaurant",
    "landscape",
    "freelance",
    "pharmacy",
    "transport",
]
SEED = 20261230


def draw():
    order = sorted(FAMILIES)
    random.Random(SEED).shuffle(order)
    return {"dev": sorted(order[:3]), "calib": sorted(order[3:7]), "test": sorted(order[7:])}


SPLIT = draw()
PART_OF = {f: part for part, fams in SPLIT.items() for f in fams}

if __name__ == "__main__":
    print(SPLIT)
