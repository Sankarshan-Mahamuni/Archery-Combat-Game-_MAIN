"""
model_train_v9_best.py

Train a strong, practical model to PREDICT PLAYER 3-ARROW COMBOS (v9).
- Simulates realistic player decks and choices.
- Picks top-K frequent combos as target classes (reduces noise).
- Trains RandomForest multi-class classifier to predict exact combo.
- Also prints top-3 per-sample "top-k" hit rate and multi-label metrics.

Outputs:
    archery_combo_model_v9_best.joblib
    archery_combo_le_v9_best.joblib
"""

import os
import argparse
import random
import itertools
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import joblib

from battle_engine import WEAPON_MAP, WEAPON_NAMES, combo_power, features_from_deck

DIFFICULTY_PROFILES = {
    "easy": {
        "bot_name": "Scout Veer",
        "top_frac": 1.0,     # all combos in hand (like original)
        "min_pool": 3,
        "power_exp": 1.0,    # linear weighting
        "model_path": "models/archery_model_easy.joblib",
    },
    "medium": {
        "bot_name": "Commander Arjun",
        "top_frac": 0.25,    # top 25% combos in hand
        "min_pool": 4,
        "power_exp": 3.0,    # sharper synergy preference
        "model_path": "models/archery_model_medium.joblib",
    },
    "hard": {
        "bot_name": "Grandmaster Karna",
        "top_frac": 0.05,    # top ~5% (top 3 combos) in hand
        "min_pool": 3,
        "power_exp": 5.0,    # strong preference for best combo
        "model_path": "models/archery_model_hard.joblib",
    },
}

# --------------------------
# 1) Load master arrow list 
# --------------------------
ARROWS = WEAPON_NAMES

random.seed(42)

# --------------------------
# 2) Data loading + dataset generation (prioritize real logs)
# --------------------------

CSV_PATHS = ["human_game_log_v9_enhanced.csv", "human_game_log.csv"]


def load_samples_from_csv(paths, max_samples=12000):
    samples = []
    for path in paths:
        if not os.path.exists(path):
            continue
        try:
            df = pd.read_csv(path)
        except Exception as e:
            print(f"[DATA] Failed to read {path}: {e}")
            continue

        if "Remaining_Pool" not in df.columns or "Player_Picks" not in df.columns:
            print(f"[DATA] Missing required columns in {path} (need Remaining_Pool, Player_Picks)")
            continue

        for _, row in df.iterrows():
            pool_raw = str(row.get("Remaining_Pool", ""))
            pick_raw = str(row.get("Player_Picks", ""))
            pool = [x.strip() for x in pool_raw.split("|") if x.strip()]
            picks = [x.strip() for x in pick_raw.split("|") if x.strip()]

            if len(pool) < 6 or len(pool) > 15 or len(picks) != 3:
                continue
            if not all(a in WEAPON_MAP for a in pool) or not all(a in WEAPON_MAP for a in picks):
                continue

            # label must be sorted combo string
            label = "|".join(sorted(picks))

            # build feature from current remaining pool set
            feat = features_from_deck(pool)
            samples.append((feat, label))

            if len(samples) >= max_samples:
                break
        if len(samples) >= max_samples:
            break

    return samples


def generate_synthetic_samples(profile, num_matches=3000):
    """Simulate full shrinking-deck matches (15 -> 12 -> 9 -> 6) for a difficulty profile."""
    samples = []
    top_frac = profile["top_frac"]
    min_pool = profile["min_pool"]
    power_exp = profile["power_exp"]

    for _ in range(num_matches):
        player_deck = random.sample(ARROWS, 15)
        while len(player_deck) >= 6:
            combos = list(itertools.combinations(player_deck, 3))
            scored = []
            for c in combos:
                imagined_def = random.sample(ARROWS, 3)
                power = combo_power(list(c), imagined_def)
                s = max(0.0001, power * (1.0 + random.uniform(-0.05, 0.12)))
                scored.append((c, s))

            # Reduce combo scope according to difficulty (all -> top 25% -> top 5%/3)
            if top_frac < 1.0:
                scored.sort(key=lambda x: x[1], reverse=True)
                keep_k = max(min_pool, int(len(scored) * top_frac))
                scored = scored[:min(len(scored), keep_k)]

            kept_combos = [c for c, _ in scored]
            arr = np.array([s for _, s in scored], dtype=float) ** power_exp
            probs = arr / arr.sum()
            chosen_idx = np.random.choice(range(len(kept_combos)), p=probs)
            chosen_combo = kept_combos[chosen_idx]

            feat = features_from_deck(player_deck)
            label = "|".join(sorted(chosen_combo))
            samples.append((feat, label))

            for arrow in chosen_combo:
                player_deck.remove(arrow)
    return samples


def train_for_difficulty(difficulty, csv_samples):
    profile = DIFFICULTY_PROFILES[difficulty]
    print(f"\n{'='*60}")
    print(f"TRAINING DIFFICULTY: {difficulty.upper()} ({profile['bot_name']})")
    print(f"Scope: top_frac={profile['top_frac']}, power_exp={profile['power_exp']}")
    print(f"{'='*60}")

    samples = list(csv_samples)
    if len(samples) < 3000:
        print(f"[DATA] Generating synthetic shrinking-deck matches for '{difficulty}'...")
        samples.extend(generate_synthetic_samples(profile, num_matches=3000))

    feature_dicts = [s[0] for s in samples]
    labels = [s[1] for s in samples]
    X_df = pd.DataFrame(feature_dicts)

    y_matrix = np.zeros((len(labels), len(ARROWS)), dtype=int)
    arrow_to_idx = {name: i for i, name in enumerate(ARROWS)}
    for row_i, lbl in enumerate(labels):
        for arrow in lbl.split("|"):
            if arrow in arrow_to_idx:
                y_matrix[row_i, arrow_to_idx[arrow]] = 1

    X_train, X_test, y_train, y_test = train_test_split(
        X_df, y_matrix, test_size=0.20, random_state=42
    )

    clf = RandomForestClassifier(
        n_estimators=90,
        max_depth=12,
        min_samples_split=6,
        min_samples_leaf=4,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1
    )
    clf.fit(X_train, y_train)

    proba_list = clf.predict_proba(X_test)
    proba_matrix = np.column_stack([
        p[:, 1] if p.shape[1] > 1 else np.zeros(len(X_test))
        for p in proba_list
    ])

    def in_hand_recall(X_test_df, y_true_mat, proba_mat, k=3):
        hits = 0
        total_picks = 0
        for i in range(len(X_test_df)):
            row_feat = X_test_df.iloc[i]
            in_hand_idx = [j for j, a in enumerate(ARROWS) if row_feat.get(f"has__{a}", 0.0) > 0.5]
            if not in_hand_idx:
                continue
            in_hand_idx.sort(key=lambda j: proba_mat[i, j], reverse=True)
            topk = set(in_hand_idx[:k])
            true_picks = set(np.where(y_true_mat[i] == 1)[0])
            hits += len(topk & true_picks)
            total_picks += len(true_picks)
        return hits / max(1, total_picks)

    top3_recall = in_hand_recall(X_test, y_test, proba_matrix, k=3)
    top5_recall = in_hand_recall(X_test, y_test, proba_matrix, k=5)
    print(f"[{difficulty.upper()}] In-hand Top-3 recall: {top3_recall*100:.2f}% | Top-5 recall: {top5_recall*100:.2f}%")

    os.makedirs("models", exist_ok=True)
    joblib.dump(clf, profile["model_path"], compress=5)
    if difficulty == "medium":
        joblib.dump(clf, "archery_combo_model.joblib", compress=5)
    joblib.dump(np.array(ARROWS), "archery_combo_classes.joblib")
    joblib.dump(list(X_df.columns), "archery_feature_columns.joblib")
    joblib.dump(WEAPON_MAP, "archery_weapon_map.joblib")
    print(f"[{difficulty.upper()}] Saved -> {profile['model_path']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Easy, Medium, and Hard Archery AI models.")
    parser.add_argument("--difficulty", choices=["easy", "medium", "hard", "all"], default="all")
    args = parser.parse_args()

    csv_samples = load_samples_from_csv(CSV_PATHS, max_samples=12000)
    print(f"[DATA] Loaded {len(csv_samples)} valid CSV samples.")

    targets = ["easy", "medium", "hard"] if args.difficulty == "all" else [args.difficulty]
    for diff in targets:
        train_for_difficulty(diff, csv_samples)


