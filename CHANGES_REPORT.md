# Archery Combat Game — Step 1–4 Changes Report

This report explains the **logic** behind every change made so far and links directly to the exact lines in VS Code.

---

## Core Concept: Why One CSV Works for Shrinking Decks (`15 → 12 → 9 → 6`)

Even though each round has a different number of cards left in the player's hand (`15`, `12`, `9`, then `6`), we store every round in **one single CSV** (`human_game_log.csv`) because:

1. **Every row is one decision:** `Remaining_Pool` (input) $\rightarrow$ `Player_Picks` (output label).
2. **Fixed-width feature engineering:** `features_from_deck(deck)` converts *any* hand size into the exact same **49 numbers**:
   - `30` binary flags (`has__Fire Arrow`, etc. — `1.0` if in hand, `0.0` if not)
   - `12` element counts (`elemcount__Fire`, etc.)
   - `1` explicit `deck_size` (`15`, `12`, `9`, or `6`)
   - `6` summary stats (`avg`, `min`, `max`, `std`, `median` damage + `element_diversity`)

Because every row becomes a 49-column vector, the Random Forest learns how your picks change as your deck shrinks.

---

## 1. Fix Match Logging (`archery_pygame.py`)

- **Before:** `save_human_log(...)` was passed `match_pool` (all 30 arrows every round) *after* removing the player's 3 chosen arrows. Every row in `human_game_log.csv` looked like a 30-arrow deck.
- **After:** We snapshot `remaining_before_pick = player_deck.copy()` right before removing the 3 played arrows, and pass `remaining_before_pick` to `save_human_log(...)`. Now Round 1 logs 15 arrows, Round 2 logs 12, Round 3 logs 9, and Round 4 logs 6.
- **Jump to code:** [`archery_pygame.py` (lines 763–775)](file:///E:/Archery-Combat-Game-_MAIN/archery_pygame.py#L763-L775)

---

## 2. Centralize Feature Extraction (`battle_engine.py`)

- **Before:** `features_from_deck` was copy-pasted separately inside `model_train.py` and `ai_agent.py`, and did not include `deck_size`.
- **After:** Moved `features_from_deck(deck)` into `battle_engine.py` as a single shared function and added `feat["deck_size"] = float(len(deck))`. Both training and live AI inference now use the exact same 49-feature pipeline.
- **Jump to code:** [`battle_engine.py` (lines 275–303)](file:///E:/Archery-Combat-Game-_MAIN/battle_engine.py#L275-L303)

---

## 3. Simulate Shrinking-Deck Matches (`model_train.py`)

- **Before:**
  - `load_samples_from_csv` accepted old buggy 30-arrow rows.
  - Synthetic generation always sampled `DECK_SIZE = 15`, so the model never trained on 12-, 9-, or 6-card hands.
  - `archery_combo_model.joblib` was saved uncompressed.
- **After:**
  - Filters out invalid CSV rows (`len(pool) < 6 or len(pool) > 15`) at [`model_train.py` (lines 64–65)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L64-L65).
  - Imports `features_from_deck` from `battle_engine.py` at [`model_train.py` (line 27)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L27).
  - Simulates **3,000 full 4-round matches** (`15 → 12 → 9 → 6` = 12,000 samples) at [`model_train.py` (lines 89–113)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L89-L113).
  - Saves `archery_combo_model.joblib` with `compress=3` at [`model_train.py` (line 215)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L215).

---

## 4. Clean Up AI Agent (`ai_agent.py`)

- **Before:** Contained a duplicate `features_from_deck`, a duplicate `FEAT_PATH`, and an unused `battle_engine(name)` helper.
- **After:** Imports `features_from_deck` directly from `battle_engine.py` and removes the dead/duplicate code.
- **Jump to code:** [`ai_agent.py` (lines 1–13)](file:///E:/Archery-Combat-Game-_MAIN/ai_agent.py#L1-L13)

---

## What Retraining Showed & Next Step

- **Result:** The model trained on 12,000 shrinking-deck samples and `AIAgent` verified cleanly across deck sizes `15`, `12`, `9`, and `6`.
- **Key Finding:** Because there are **3,798 unique 3-arrow combos**, keeping only the top 600 and collapsing the rest into `"OTHER"` puts ~70% of samples into `"OTHER"` (`70.04%` accuracy, `0.00` macro F1).
- **Resolved in Step 5–6 below.**

---

## 5. Switch Training to 30-Target Multi-Label (`model_train.py`)

- **Before:** Mapped combos to 600 classes + `"OTHER"` (`TOP_K = 600`), causing the model to predict `"OTHER"` ~70% of the time.
- **After:**
  - Builds a `(12000, 30)` binary target matrix `y_matrix` (`1` = arrow picked, `0` = not picked) with one column per arrow in `WEAPON_NAMES`.
  - Trains a 200-tree `RandomForestClassifier` directly on `(X_train, y_train)` without any `"OTHER"` bucket.
  - Evaluates **in-hand Top-3 recall** (`29.78%`) and **Top-5 recall** (`50.86%`), filtering predictions to only arrows actually in the player's hand.
  - Saves `archery_combo_classes.joblib` as the 30-arrow target order (`np.array(ARROWS)`).
- **Jump to code:** [`model_train.py` (lines 115–218)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L115-L218)

---

## 6. Decode 30-Target Probabilities in AI Agent (`ai_agent.py`)

- **Before:** Expected a single-label combo probability array and split combo strings (`"A|B|C"`) to sum per-arrow weights.
- **After:** Handles `predict_proba` returning a list of 30 `[P(0), P(1)]` arrays, extracts `P(1)` for each arrow in `player_deck_segment`, normalizes to `1.0`, and keeps a legacy single-label fallback.
- **Jump to code:** [`ai_agent.py` (lines 55–98)](file:///E:/Archery-Combat-Game-_MAIN/ai_agent.py#L55-L98)

---

## 7. Three-Tier Difficulty Training (`model_train.py`)

- **Before:** Trained a single model on all combos in hand with linear weighting (`power_exp=1.0`).
- **After:** Added `DIFFICULTY_PROFILES` and `--difficulty easy|medium|hard|all` to train three distinct models:
  - **Easy — `Scout Veer`** (`top_frac=1.0`, `power_exp=1.0`) $\rightarrow$ `models/archery_model_easy.joblib` (**30.00%** Top-3 / **51.11%** Top-5 recall)
  - **Medium — `Commander Arjun`** (`top_frac=0.25`, `power_exp=3.0`) $\rightarrow$ `models/archery_model_medium.joblib` (**45.88%** Top-3 / **67.07%** Top-5 recall)
  - **Hard — `Grandmaster Karna`** (`top_frac=0.05`, `power_exp=5.0`) $\rightarrow$ `models/archery_model_hard.joblib` (**52.40%** Top-3 / **74.46%** Top-5 recall)
- **Jump to code:** [`model_train.py` (lines 13–36)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L13-L36), [`model_train.py` (lines 95–218)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L95-L218)

---

## 8. Bot Personas & Difficulty-Scaled Search (`ai_agent.py`)

- **Before:** `AIAgent` loaded a single fixed model and always picked the #1 highest-scoring counter combo.
- **After:** Added `BOT_PROFILES` and `AIAgent(difficulty="medium")` / `set_difficulty(difficulty)`:
  - Loads the matching `models/archery_model_<diff>.joblib` and exposes `self.bot_name` (`Scout Veer`, `Commander Arjun`, `Grandmaster Karna`).
  - Scales `pick_ai_combo` selection band:
    - **Easy (`Scout Veer`):** picks from ranks `20%–70%` of candidate combos (`sample_limit=60`) so he doesn't abuse max synergies.
    - **Medium (`Commander Arjun`):** picks from top `2%–15%` (`sample_limit=120`).
    - **Hard (`Grandmaster Karna`):** always picks the `#1` optimal counter (`sample_limit=200`).
- **Jump to code:** [`ai_agent.py` (lines 10–60)](file:///E:/Archery-Combat-Game-_MAIN/ai_agent.py#L10-L60), [`ai_agent.py` (lines 211–233)](file:///E:/Archery-Combat-Game-_MAIN/ai_agent.py#L211-L233)

---

## 9. Complete UI & Animation Redesign (`archery_pygame.py`)

- **No Pre-Pick Strategy Spoilers:** Removed pre-commit synergy/effectiveness hints so players strategize using their own knowledge; full Base/Synergy/Effectiveness breakdown appears only *after* the clash in `round_resolved`.
- **Atmospheric Arena & Procedural Art:**
  - Pre-rendered twilight gradient + tactical grid backdrop (`build_backdrop`).
  - Custom procedural emblems for all 12 elements (`draw_element_icon`).
  - Left & Right Champion Archer sprites (`draw_archer`) with bow-draw animation, difficulty aura rings, and hit-flash.
- **High-Craft Volley & Clash FX:**
  - Parabolic arrow volleys (`ArrowAnimation`) with continuous elemental particle trails.
  - Center clash `Shockwave` rings, screen shake (`shake_timer`), segmented HP bars with smooth `HPAnimation`, and floating damage popups.
- **Polished Card & Quiver Layout:**
  - Top bar with Round counter, Bot Selector (`Easy: Veer`, `Med: Arjun`, `Hard: Karna`), and `RESET`.
  - Hover card lift (`-4px`), elemental top stripes, center 3-slot Quiver Lock-In, and visible AI Quiver highlighting the 3 played cards after each round.
- **Jump to code:** [`archery_pygame.py` (lines 89–230)](file:///E:/Archery-Combat-Game-_MAIN/archery_pygame.py#L89-L230), [`archery_pygame.py` (lines 380–525)](file:///E:/Archery-Combat-Game-_MAIN/archery_pygame.py#L380-L525)

---

## 10. Multi-Tab Navigation: `ARENA` | `ARMORY` | `PROFILE` (`archery_pygame.py`)

- **Top-Bar Tabs:** Added `ARENA`, `ARMORY`, and `PROFILE` tabs (`TAB_BTNS`) so you can switch between combat, weapon encyclopedia, and player stats without leaving the game.
- **Animated `ARMORY` Tab (`draw_armory_tab`):**
  - Displays all 30 weapons in a 6×5 gallery with element filter pills (`ALL` + 12 elements).
  - Features a classic animated showcase panel (pulsing elemental aura, orbiting sparks, glowing arrow shaft, Base Power tier, 2.0x/1.5x/0.5x matchups, Clash pairs, and Synergy Chains).
- **Persistent `PROFILE` Tab (`draw_profile_tab` + `player_profile.json`):**
  - Automatically saves wins, losses, draws, win rate %, best round power, favorite element, per-bot records (`Scout Veer`, `Commander Arjun`, `Grandmaster Karna`), and the last 10 matches.
- **Jump to code:** [`archery_pygame.py` (lines 89–101)](file:///E:/Archery-Combat-Game-_MAIN/archery_pygame.py#L89-L101), [`archery_pygame.py` (lines 697–862)](file:///E:/Archery-Combat-Game-_MAIN/archery_pygame.py#L697-L862)

---

## 11. Mysterious Ambient BGM (`audio_gen.py` & `archery_pygame.py`)

- Added [`audio_gen.py`](file:///E:/Archery-Combat-Game-_MAIN/audio_gen.py) to synthesize a seamless 16-second dark-fantasy D-minor ambient loop (`assets/mysterious_bgm.wav`) using `numpy` and `wave`.
- Wired `pygame.mixer.music` to loop on startup with a clickable `BGM: ON/OFF` toggle button in the top bar.
- **Jump to code:** [`archery_pygame.py` (lines 1–24)](file:///E:/Archery-Combat-Game-_MAIN/archery_pygame.py#L1-L24)

---

## 12. Hosted Web Version & Google Cloud Run Setup

- **[`api_server.py`](file:///E:/Archery-Combat-Game-_MAIN/api_server.py):** FastAPI backend serving `/api/config`, `/api/new-match`, `/api/play-round` (using `battle_engine.py` + `ai_agent.py` + `models/archery_model_*.joblib`), `/assets/mysterious_bgm.wav`, and the Web UI at `/`.
- **Dark-Fantasy Web UI:** [`web/index.html`](file:///E:/Archery-Combat-Game-_MAIN/web/index.html), [`web/styles.css`](file:///E:/Archery-Combat-Game-_MAIN/web/styles.css), and [`web/app.js`](file:///E:/Archery-Combat-Game-_MAIN/web/app.js) — gold-beveled fantasy frames, custom generated artwork (`web/assets/arena_bg.jpg`, `web/assets/hero_portrait.jpg`, `web/assets/codex_vault.jpg`), glowing SVG arrow illustrations, ambient ember FX, Combo Scaling Curve chart, Ancient Origin lore, persistent `localStorage` profile/XP/achievements, and mysterious BGM toggle.
- **Cloud Run Packaging:** [`Dockerfile`](file:///E:/Archery-Combat-Game-_MAIN/Dockerfile), [`.dockerignore`](file:///E:/Archery-Combat-Game-_MAIN/.dockerignore), and [`requirements-web.txt`](file:///E:/Archery-Combat-Game-_MAIN/requirements-web.txt).

---

## 13. Strategic Combat Overhaul: 36 Arrows, Fixed Synergies & Passives (`battle_engine.py`)

- **36 Symmetrical Weapons (3 per Element):** Added 6 new arrows (`Chaos Arrow`, `Rift Arrow`, `Phantom Arrow`, `Soul Arrow`, `Steel Arrow`, `Titan Arrow`) so all 12 elements have 3 tiers and can form mono-element combos (`24–35` balanced base damage).
- **Fixed Synergy Priority (`synergy_multiplier`):** Checked `OPPOSITE_PAIRS` **Clash (`0.65x`)** *before* partial chains so opposing elements (`Fire+Water`, `Fire+Ice`, `Light+Dark`, `Earth+Air`, `Spirit+Metal`, `Toxin+Light`, `Chaos+Light`) cannot hide behind partial chains. Rebalanced Chains (`1.85x`) > Mono (`1.75x`) > Partial (`1.45x`) > Focus (`1.35x`) > Diversity (`1.15x`).
- **Complete 12×12 `EFFECTIVENESS` Matrix:** Filled in missing attacking matchups for `Ice`, `Light`, `Dark`, `Metal`, `Spirit`, and gave `Chaos` real counters (`Light`, `Spirit`).
- **12 Elemental Passives (`ELEMENT_PASSIVES`):** Every element brings a tactical effect — e.g. `Ice` *Chill* (`-0.14x` enemy synergy), `Toxin` *Corrode* (`-8%` enemy power), `Light` *Sanctify* (`+5 HP`), `Dark` *Lifesteal* (`25%` heal on win), `Metal` *Bastion* (`-14%` incoming DMG), `Spirit` *Pierce* (ignores `<1.0x` resistance).
- **Retrained ML Models & Updated UIs:** Retrained `easy`, `medium`, and `hard` Random Forest models (55 features, 36 targets) and updated [`api_server.py`](file:///E:/Archery-Combat-Game-_MAIN/api_server.py), [`web/app.js`](file:///E:/Archery-Combat-Game-_MAIN/web/app.js), and [`archery_pygame.py`](file:///E:/Archery-Combat-Game-_MAIN/archery_pygame.py) to display all 36 arrows, passives, and healing.
- **Jump to code:** [`battle_engine.py` (lines 1–278)](file:///E:/Archery-Combat-Game-_MAIN/battle_engine.py#L1-L278)

---

## 14. Visual "Rules & Powers" Section (`web/` & `archery_pygame.py`)

- Renamed **ARROW CODEX** $\rightarrow$ **RULES & POWERS** (`POWERS` in Pygame top bar).
- Added a beginner-friendly, interactive **How Combat Works** guide at the top of the tab:
  - 3-step visual summary (`Pick 3 Arrows` $\rightarrow$ `Total Power Formula` $\rightarrow$ `Net Damage`).
  - 6 clickable **Combo Tier Cards** (`1.85×` Chain down to `0.65×` Clash) with an animated live example calculator bar.
  - Color-coded badges for all **10 Synergy Chains** and **7 Clash Pairs**.
- **Jump to code:** [`web/index.html` (lines 205–265)](file:///E:/Archery-Combat-Game-_MAIN/web/index.html#L205-L265), [`web/app.js` (lines 452–506)](file:///E:/Archery-Combat-Game-_MAIN/web/app.js#L452-L506)

---

## 15. 4-Realm Logical Framework & Mysterious Power Cards

- **Replaced Spoon-Feeding with 4 Logical Realms (`battle_engine.py`):**
  - Grouped the 12 elements into 4 intuitive Realms (`REALMS`): **Tempest** (`Fire, Air, Electric`), **Terra & Tide** (`Water, Ice, Earth`), **Abyss** (`Dark, Toxin, Chaos`), and **Sanctum** (`Light, Spirit, Metal`).
  - Synergy follows natural laws: unite 3 elements of 1 Realm (`1.85×`), stack 3 identical (`1.75×`), or avoid natural opposites (`Flame↔Tide/Frost`, `Stone↔Sky`, `Light↔Abyss`, `0.65×`).
- **Big, Clear, Mysterious Power & Hidden Effect UI (`web/` & `archery_pygame.py`):**
  - Removed the cramped small-text rows & noisy scaling line chart.
  - Replaced with `ELEMENT_POWER_CARDS` (`MYSTIC POWER` + `HIDDEN EFFECT & REALM LORE` + clean `STRONG VS` / `WEAK VS` elemental badges).
- **Jump to code:** [`battle_engine.py` (lines 63–160)](file:///E:/Archery-Combat-Game-_MAIN/battle_engine.py#L63-L160)

---

## 16. Display Optimization & Cinematic BGM (`web/styles.css` & `audio_gen.py`)

- **Compressed Battle Arena Viewport:** Tightened arena height (`188px`), archer sprites (`102px`), and card grid padding so the full Arena + both 15-card quivers fit on a single screen without scrolling.
- **Wider Mystic Power Panel:** Adjusted `.codex-layout` to `280px 1fr 500px` so the central showcase is compact and the right `MYSTIC POWER & HIDDEN EFFECT` card has large, clear typography.
- **Upgraded Mysterious BGM (`audio_gen.py`):** Rebuilt `assets/mysterious_bgm.wav` as a 24-second seamless dark-fantasy loop with low cello/string drone, war-drum pulse, and D-Phrygian harp-flute motif.

---

## 17. Cloud-Run-Ready Model Optimization (`model_train.py` & `.gitignore`)

- Tuned `RandomForestClassifier` (`n_estimators=90`, `max_depth=12`, `min_samples_leaf=4`, `compress=5`), shrinking `models/*.joblib` from `~122 MB` down to `~40 MB` each (under GitHub's `100 MB` limit) while improving generalization:
  - **Easy (`Scout Veer`):** `30.03%` Top-3 | `50.15%` Top-5 (`42.27 MB`)
  - **Medium (`Commander Arjun`):** `40.02%` Top-3 | `61.50%` Top-5 (`40.66 MB`)
  - **Hard (`Grandmaster Karna`):** `45.46%` Top-3 | `67.71%` Top-5 (`39.72 MB`)
- Added `archery_combo_model.joblib` and `player_profile.json` to [`.gitignore`](file:///E:/Archery-Combat-Game-_MAIN/.gitignore).

---

## 18. Typography & Readability Polish (`web/index.html` & `web/styles.css`)

- Removed literal markdown backticks in Step 1 of `HOW COMBAT WORKS` and simplified step copy.
- Increased font sizes and contrast across `RULES & POWERS` (14–16px body/realm descriptions, 15px step headers, 14px arrow codex list items) and Battle Arena cards (`12.5px` titles, `11.5px` DMG, `11px` element pills).

---

## 19. Fully Responsive Desktop, Tablet & Mobile Layout (`web/styles.css`)

- Added fluid `@media` breakpoints (`1180px`, `960px`, `640px`), `overflow-x: hidden`, and `minmax(0, 1fr)` / `min-width: 0` grid constraints so all cards and panels adapt with zero horizontal overflow:
  - **Mobile Arena (`≤ 640px`):** Side-by-side archers on row 1, full-width 3-slot lock-in bar on row 2, stacked Player/AI quivers in a 3-column touch-friendly card grid, and full-width HP bars.
  - **Tablet & Mobile Tabs:** Stacked top-bar controls, 1-column Profile & Rules grids, compact scrollable Arrow list, and responsive Game Over modal.
- **Jump to code:** [`web/styles.css` (lines 340–410)](file:///E:/Archery-Combat-Game-_MAIN/web/styles.css#L340-L410)

---

## 20. Render 512 MB RAM Optimization (`api_server.py`)

- Updated `get_agent(difficulty)` in [`api_server.py`](file:///E:/Archery-Combat-Game-_MAIN/api_server.py#L34-L42) to keep only **1 active `AIAgent`** in memory at a time (evicting the previous bot + calling `gc.collect()` on difficulty switch) so the full Random Forest `.joblib` models run safely inside Render's 512 MB free tier.

---

## 21. Logical `[Element] [Tier]` Arrow Names & 4 Combos (`battle_engine.py` & UI)

- Renamed all 36 arrows to `[Element] [Tier]` (e.g. `Earth Stone`, `Earth Boulder`, `Earth Quake`; `Fire Spark`, `Fire Blaze`, `Fire Inferno`) so every card instantly communicates its Element and Strength Tier.
- Replaced "Realm" with **Combo** (**Storm**, **Frost & Stone**, **Shadow**, **Light & Steel**) and simplified "Matchup / Trait" to **Element Bonus** and **Special Power**.
- Retrained all 3 Random Forest models (`Scout Veer`, `Commander Arjun`, `Grandmaster Karna`) on the updated 36 arrow names.
