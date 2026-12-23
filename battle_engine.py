# Balanced Tactical Battle Engine (36 arrows, 12x12 effectiveness, fixed synergy priority, elemental passives)

import numpy as np

# ----------------------------
# 36 Arrows: [Element] [Tier] naming across 12 elements (3 tiers each)
# ----------------------------
WEAPONS = [
    # Fire
    {"name": "Fire Spark", "Damage": 29, "Element": "Fire"},
    {"name": "Fire Blaze", "Damage": 32, "Element": "Fire"},
    {"name": "Fire Inferno", "Damage": 35, "Element": "Fire"},
    # Ice
    {"name": "Ice Shard", "Damage": 26, "Element": "Ice"},
    {"name": "Ice Frost", "Damage": 28, "Element": "Ice"},
    {"name": "Ice Glacier", "Damage": 31, "Element": "Ice"},
    # Water
    {"name": "Water Mist", "Damage": 25, "Element": "Water"},
    {"name": "Water Wave", "Damage": 27, "Element": "Water"},
    {"name": "Water Tidal", "Damage": 29, "Element": "Water"},
    # Electric
    {"name": "Electric Spark", "Damage": 28, "Element": "Electric"},
    {"name": "Electric Bolt", "Damage": 30, "Element": "Electric"},
    {"name": "Electric Storm", "Damage": 33, "Element": "Electric"},
    # Air
    {"name": "Air Breeze", "Damage": 25, "Element": "Air"},
    {"name": "Air Gale", "Damage": 28, "Element": "Air"},
    {"name": "Air Cyclone", "Damage": 32, "Element": "Air"},
    # Earth
    {"name": "Earth Stone", "Damage": 30, "Element": "Earth"},
    {"name": "Earth Boulder", "Damage": 32, "Element": "Earth"},
    {"name": "Earth Quake", "Damage": 35, "Element": "Earth"},
    # Toxin
    {"name": "Toxin Poison", "Damage": 24, "Element": "Toxin"},
    {"name": "Toxin Acid", "Damage": 26, "Element": "Toxin"},
    {"name": "Toxin Venom", "Damage": 29, "Element": "Toxin"},
    # Dark
    {"name": "Dark Shadow", "Damage": 27, "Element": "Dark"},
    {"name": "Dark Curse", "Damage": 30, "Element": "Dark"},
    {"name": "Dark Blood", "Damage": 33, "Element": "Dark"},
    # Light
    {"name": "Light Holy", "Damage": 27, "Element": "Light"},
    {"name": "Light Radiant", "Damage": 31, "Element": "Light"},
    {"name": "Light Sun", "Damage": 34, "Element": "Light"},
    # Chaos
    {"name": "Chaos Spark", "Damage": 29, "Element": "Chaos"},
    {"name": "Chaos Rift", "Damage": 32, "Element": "Chaos"},
    {"name": "Chaos Plasma", "Damage": 35, "Element": "Chaos"},
    # Spirit
    {"name": "Spirit Wisp", "Damage": 27, "Element": "Spirit"},
    {"name": "Spirit Phantom", "Damage": 30, "Element": "Spirit"},
    {"name": "Spirit Soul", "Damage": 33, "Element": "Spirit"},
    # Metal
    {"name": "Metal Steel", "Damage": 28, "Element": "Metal"},
    {"name": "Metal Iron", "Damage": 31, "Element": "Metal"},
    {"name": "Metal Titan", "Damage": 34, "Element": "Metal"},
]

WEAPON_MAP = {w["name"]: w for w in WEAPONS}
WEAPON_NAMES = [w["name"] for w in WEAPONS]
ELEMENT_POOL = sorted(set(w["Element"] for w in WEAPONS))

# ----------------------------
# Logical 4-Combo Framework (each Combo holds 3 harmonious elements)
# ----------------------------
REALMS = [
    {"name": "Storm", "elements": {"Fire", "Air", "Electric"}, "law": "Flame feeds wind, and wind sparks lightning."},
    {"name": "Frost & Stone", "elements": {"Water", "Ice", "Earth"}, "law": "Water freezes into ice and carves the earth."},
    {"name": "Shadow", "elements": {"Dark", "Toxin", "Chaos"}, "law": "Shadow breeds venom and untamed chaos."},
    {"name": "Light & Steel", "elements": {"Light", "Spirit", "Metal"}, "law": "Sacred light guides spirit-forged steel."},
]

ELEMENT_POWER_CARDS = {
    "Fire": {"power": "IGNITE", "mystery": "Burns hotter with every Fire arrow loosed — unless quenched by Water.", "hidden": "Storm Combo • Melts Ice & Metal, yet bows to Water & Earth."},
    "Ice": {"power": "CHILL", "mystery": "Freezes the enemy's rhythm, dulling their combo synergy.", "hidden": "Frost & Stone Combo • Shatters Water, yet cracks under Fire & Metal."},
    "Water": {"power": "FLOW", "mystery": "Douses enemy flame traits and cushions your guard against impact.", "hidden": "Frost & Stone Combo • Extinguishes Fire, yet conducts deadly Electric."},
    "Electric": {"power": "OVERLOAD", "mystery": "Surges with chain lightning when paired with Air, Water, or Chaos.", "hidden": "Storm Combo • Pierces Water & Metal, yet grounds into Earth."},
    "Air": {"power": "SWIFTNESS", "mystery": "Accelerates mixed volleys with razor-sharp gale force.", "hidden": "Storm Combo • Disperses Toxin, yet breaks against solid Earth."},
    "Earth": {"power": "FORTIFY", "mystery": "Hardens your stance like living stone, blunting incoming blows.", "hidden": "Frost & Stone Combo • Grounds Electric & Air, yet erodes to Water."},
    "Toxin": {"power": "CORRODE", "mystery": "Seeps past armor to weaken the enemy's total volley power.", "hidden": "Shadow Combo • Corrupts Light & Spirit, yet burns away in Fire & Air."},
    "Dark": {"power": "LIFESTEAL", "mystery": "Drains vitality from defeated foes, healing you upon victory.", "hidden": "Shadow Combo • Opposes Light, yet resonates with Toxin & Chaos."},
    "Light": {"power": "SANCTIFY", "mystery": "Channels sacred warmth to restore your vitality every volley.", "hidden": "Light & Steel Combo • Banishes Dark & Chaos; clashes with Shadow elements."},
    "Chaos": {"power": "VOLATILE", "mystery": "Unleashes raw, untamed surge — massive power with high risk.", "hidden": "Shadow Combo • Shatters Metal & Electric, yet bends to Light & Spirit."},
    "Spirit": {"power": "PIERCE", "mystery": "Phases through elemental resistances as if armor weren't there.", "hidden": "Light & Steel Combo • Unravels Chaos & Metal, yet fades against Dark & Air."},
    "Metal": {"power": "BASTION", "mystery": "Forges an iron bulwark that turns aside incoming damage.", "hidden": "Light & Steel Combo • Crushes Ice & Toxin, yet melts to Fire & conducts Electric."},
}

ELEMENT_PASSIVES = {k: f"{v['power']}: {v['mystery']}" for k, v in ELEMENT_POWER_CARDS.items()}

# ----------------------------
# Complete 12x12 Elemental Effectiveness Matrix
# Strong (2.0x), Advantage (1.5x), Neutral (1.0x), Disadvantage (0.5x)
# ----------------------------
EFFECTIVENESS = {
    # Fire
    ("Fire", "Ice"): 2.0, ("Fire", "Toxin"): 1.5, ("Fire", "Metal"): 1.5, ("Fire", "Air"): 1.5,
    ("Fire", "Water"): 0.5, ("Fire", "Earth"): 0.5,
    # Ice
    ("Ice", "Water"): 2.0, ("Ice", "Air"): 1.5, ("Ice", "Earth"): 1.5, ("Ice", "Toxin"): 1.5,
    ("Ice", "Fire"): 0.5, ("Ice", "Metal"): 0.5,
    # Water
    ("Water", "Fire"): 2.0, ("Water", "Earth"): 1.5, ("Water", "Toxin"): 1.5, ("Water", "Metal"): 1.5,
    ("Water", "Electric"): 0.5, ("Water", "Ice"): 0.5,
    # Electric
    ("Electric", "Water"): 2.0, ("Electric", "Metal"): 2.0, ("Electric", "Air"): 1.5,
    ("Electric", "Earth"): 0.5, ("Electric", "Chaos"): 0.5,
    # Air
    ("Air", "Toxin"): 2.0, ("Air", "Fire"): 1.5, ("Air", "Spirit"): 1.5,
    ("Air", "Earth"): 0.5, ("Air", "Ice"): 0.5, ("Air", "Electric"): 0.5,
    # Earth
    ("Earth", "Electric"): 2.0, ("Earth", "Air"): 2.0, ("Earth", "Fire"): 1.5, ("Earth", "Toxin"): 1.5,
    ("Earth", "Water"): 0.5, ("Earth", "Ice"): 0.5,
    # Toxin
    ("Toxin", "Water"): 1.5, ("Toxin", "Light"): 1.5, ("Toxin", "Spirit"): 1.5,
    ("Toxin", "Fire"): 0.5, ("Toxin", "Air"): 0.5, ("Toxin", "Metal"): 0.5,
    # Dark
    ("Dark", "Light"): 2.0, ("Dark", "Spirit"): 1.5, ("Dark", "Earth"): 1.5,
    ("Dark", "Fire"): 0.5, ("Dark", "Chaos"): 0.5,
    # Light
    ("Light", "Dark"): 2.0, ("Light", "Chaos"): 2.0, ("Light", "Toxin"): 1.5,
    ("Light", "Metal"): 0.5, ("Light", "Ice"): 0.5,
    # Chaos
    ("Chaos", "Electric"): 1.5, ("Chaos", "Dark"): 1.5, ("Chaos", "Metal"): 1.5, ("Chaos", "Earth"): 1.5,
    ("Chaos", "Light"): 0.5, ("Chaos", "Spirit"): 0.5,
    # Spirit
    ("Spirit", "Chaos"): 2.0, ("Spirit", "Metal"): 1.5, ("Spirit", "Ice"): 1.5,
    ("Spirit", "Dark"): 0.5, ("Spirit", "Air"): 0.5,
    # Metal
    ("Metal", "Ice"): 2.0, ("Metal", "Light"): 1.5, ("Metal", "Toxin"): 1.5,
    ("Metal", "Fire"): 0.5, ("Metal", "Electric"): 0.5, ("Metal", "Chaos"): 0.5,
}


def get_effectiveness(att_elem, def_elem):
    return EFFECTIVENESS.get((att_elem, def_elem), 1.0)


# ----------------------------
# Logical Harmony & Natural Opposition (derived from the 4 Realms)
# ----------------------------
SYNERGY_CHAINS = [r["elements"] for r in REALMS]

OPPOSITE_PAIRS = [
    {"Fire", "Water"},   # Heat vs Tide
    {"Fire", "Ice"},     # Heat vs Frost
    {"Earth", "Air"},    # Stone vs Sky
    {"Light", "Dark"},   # Order vs Shadow
    {"Light", "Toxin"},  # Purity vs Blight
    {"Light", "Chaos"},  # Order vs Chaos
]


def synergy_multiplier(combo_names):
    elems = [WEAPON_MAP[n]["Element"] for n in combo_names]
    unique = set(elems)

    # 1. Mono-element (reliable 1.75x, counterable by 2.0x elemental weakness)
    if len(unique) == 1:
        return 1.75

    # 2. Check elemental clashes FIRST so opposing pairs can't hide behind partial chains!
    for pair in OPPOSITE_PAIRS:
        if pair.issubset(unique):
            return 0.65

    # 3. Perfect 3-element synergy chain (highest reward for tactical memory!)
    for chain in SYNERGY_CHAINS:
        if chain.issubset(unique):
            return 1.85

    # 4. Partial synergy (2 of 3 from a chain, with no clash)
    for chain in SYNERGY_CHAINS:
        if len(chain.intersection(unique)) == 2:
            return 1.45

    # 5. Focus combo (2 same + 1 non-clashing different)
    for e in unique:
        if elems.count(e) == 2:
            return 1.35

    # 6. Tri-element diversity (no chain, no clash)
    if len(unique) == 3:
        return 1.15

    return 1.0


def combo_base_damage(combo_names):
    return sum(WEAPON_MAP[n]["Damage"] for n in combo_names)


def element_effectiveness(attack_combo, defense_combo):
    atk_elems = [WEAPON_MAP[n]["Element"] for n in attack_combo]
    def_elems = [WEAPON_MAP[n]["Element"] for n in defense_combo]
    has_spirit = "Spirit" in atk_elems
    total = 0.0
    count = 0
    for a in atk_elems:
        for d in def_elems:
            mult = get_effectiveness(a, d)
            if has_spirit and mult < 1.0:
                mult = 1.0  # Spirit Pierce ignores resistance
            total += mult
            count += 1
    return (total / count) if count > 0 else 1.0


def combo_power(combo_names, vs_defense_combo):
    atk_elems = [WEAPON_MAP[n]["Element"] for n in combo_names]
    def_elems = [WEAPON_MAP[n]["Element"] for n in vs_defense_combo]

    base = combo_base_damage(combo_names)
    syn = synergy_multiplier(combo_names)

    # Ice Chill reduces attacker's synergy multiplier (down to 0.55x floor)
    ice_count = def_elems.count("Ice")
    if ice_count > 0:
        syn = max(0.55, syn - 0.14 * ice_count)

    elem_eff = element_effectiveness(combo_names, vs_defense_combo)

    # Attacker elemental traits
    trait_mult = 1.0
    if "Fire" in atk_elems and "Water" not in def_elems:
        trait_mult += 0.06 * atk_elems.count("Fire")
    if "Chaos" in atk_elems:
        trait_mult += 0.09 * atk_elems.count("Chaos")
    if "Air" in atk_elems and len(set(atk_elems)) >= 2:
        trait_mult += 0.06 * atk_elems.count("Air")
    if "Electric" in atk_elems and any(e in atk_elems for e in ("Air", "Water", "Chaos")):
        trait_mult += 0.08

    # Defender Toxin Corrode & Water Flow
    toxin_def = def_elems.count("Toxin")
    water_def = def_elems.count("Water")
    debuff_mult = max(0.65, 1.0 - 0.08 * toxin_def - 0.04 * water_def)

    return base * syn * elem_eff * trait_mult * debuff_mult


def resolve_round(player_combo, ai_combo, debug=False):
    """
    Resolve a 3v3 arrow clash with synergy, effectiveness, elemental passives, and healing.
    """
    player_power = combo_power(player_combo, vs_defense_combo=ai_combo)
    ai_power = combo_power(ai_combo, vs_defense_combo=player_combo)

    p_elems = [WEAPON_MAP[n]["Element"] for n in player_combo]
    a_elems = [WEAPON_MAP[n]["Element"] for n in ai_combo]

    net = abs(player_power - ai_power)

    # Armor reduction from Earth Fortify & Metal Bastion
    if player_power > ai_power:
        winner = "Player"
        armor_mit = min(0.45, 0.10 * a_elems.count("Earth") + 0.14 * a_elems.count("Metal"))
        damage_to_ai = net * (1.0 - armor_mit)
        damage_to_player = 0.0
    elif ai_power > player_power:
        winner = "AI"
        armor_mit = min(0.45, 0.10 * p_elems.count("Earth") + 0.14 * p_elems.count("Metal"))
        damage_to_player = net * (1.0 - armor_mit)
        damage_to_ai = 0.0
    else:
        winner = "Tie"
        damage_to_ai = damage_to_player = 0.0

    # Healing passives: Light Sanctify (+5 per Light arrow) & Dark Lifesteal (25% of damage dealt)
    player_heal = 5 * p_elems.count("Light") + (int(round(0.25 * damage_to_ai)) if ("Dark" in p_elems and winner == "Player") else 0)
    ai_heal = 5 * a_elems.count("Light") + (int(round(0.25 * damage_to_player)) if ("Dark" in a_elems and winner == "AI") else 0)

    details = {
        "player_combo": player_combo,
        "ai_combo": ai_combo,
        "player_power": player_power,
        "ai_power": ai_power,
        "net_damage": max(damage_to_ai, damage_to_player),
        "winner": winner,
        "damage_to_ai": damage_to_ai,
        "damage_to_player": damage_to_player,
        "player_heal": player_heal,
        "ai_heal": ai_heal,
    }
    if debug:
        details.update({
            "player_base": combo_base_damage(player_combo),
            "ai_base": combo_base_damage(ai_combo),
            "player_syn": synergy_multiplier(player_combo),
            "ai_syn": synergy_multiplier(ai_combo),
            "player_elem_eff": element_effectiveness(player_combo, ai_combo),
            "ai_elem_eff": element_effectiveness(ai_combo, player_combo),
        })
    return details


def features_from_deck(deck):
    """Extract a fixed-length feature dict from any remaining deck size (15, 12, 9, 6, etc.)."""
    feat = {f"has__{a}": 1.0 if a in deck else 0.0 for a in WEAPON_NAMES}
    feat.update({
        f"elemcount__{e}": float(sum(1 for a in deck if WEAPON_MAP[a]["Element"] == e))
        for e in ELEMENT_POOL
    })

    feat["deck_size"] = float(len(deck))
    damages = [WEAPON_MAP[a]["Damage"] for a in deck]
    if damages:
        feat["avg_deck_damage"] = float(np.mean(damages))
        feat["min_deck_damage"] = float(np.min(damages))
        feat["max_deck_damage"] = float(np.max(damages))
        feat["std_deck_damage"] = float(np.std(damages, ddof=0))
        feat["median_deck_damage"] = float(np.median(damages))
        feat["element_diversity"] = float(len(set(WEAPON_MAP[a]["Element"] for a in deck)))
    else:
        feat["avg_deck_damage"] = 0.0
        feat["min_deck_damage"] = 0.0
        feat["max_deck_damage"] = 0.0
        feat["std_deck_damage"] = 0.0
        feat["median_deck_damage"] = 0.0
        feat["element_diversity"] = 0.0

    return feat


if __name__ == "__main__":
    p = ["Fire Spark", "Electric Storm", "Air Cyclone"]
    a = ["Water Wave", "Ice Shard", "Earth Stone"]
    print(resolve_round(p, a, debug=True))
