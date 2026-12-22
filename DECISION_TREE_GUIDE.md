# How Decision Trees & Random Forests Work in Your Archery Game

This guide walks through **Entropy**, **Information Gain**, and **Probability Prediction** from scratch using your actual 30-arrow game and real numbers from `archery_combo_model.joblib`.

---

## 1. Our 30-Arrow Dataset (12,000 Shrinking-Deck Rounds)

In [`model_train.py`](file:///E:/Archery-Combat-Game-_MAIN/model_train.py), we simulate **3,000 full matches** (`15 → 12 → 9 → 6` arrows = **12,000 rounds**).
- **Input `X`:** 49 numbers describing the player's current hand (`has__<arrow>`, `elemcount__<element>`, `deck_size`, damage stats).
- **Output `y`:** 30 binary (`0/1`) columns — `1` if the player picked that arrow in that round, `0` if not.

Top-10 most frequently picked arrows in the 12,000-round dataset:

| Rank | Arrow | Element | Base Damage | Times Picked (`y = 1`) | Times Not Picked (`y = 0`) |
| :---: | :--- | :--- | :---: | :---: | :---: |
| 1 | Stone Arrow | Earth | 31 | 1,298 / 12,000 | 10,702 / 12,000 |
| 2 | Lava Arrow | Fire | 34 | 1,257 / 12,000 | 10,743 / 12,000 |
| 3 | Gravity Arrow | Earth | 33 | 1,254 / 12,000 | 10,746 / 12,000 |
| 4 | Quake Arrow | Earth | 35 | 1,254 / 12,000 | 10,746 / 12,000 |
| 5 | Solar Arrow | Fire | 36 | 1,248 / 12,000 | 10,752 / 12,000 |
| 6 | Spirit Arrow | Spirit | 30 | 1,246 / 12,000 | 10,754 / 12,000 |
| 7 | Plasma Arrow | Chaos | 36 | 1,242 / 12,000 | 10,758 / 12,000 |
| 8 | Blood Arrow | Dark | 34 | 1,230 / 12,000 | 10,770 / 12,000 |
| 9 | Cyclone Arrow | Air | 33 | 1,223 / 12,000 | 10,777 / 12,000 |
| 10 | Fire Arrow | Fire | 30 | 1,217 / 12,000 | 10,783 / 12,000 |

*(Note: Every arrow has ~1,100–1,300 `1`s instead of 1–3 examples like the old 4,060-class setup!)*

---

## 2. How a Decision Tree Chooses Questions: Entropy & Information Gain

Imagine we want to predict **`Fire Arrow` (`1` = picked, `0` = not picked)** from this mini-table of **8 rounds**:

| Round | `has__Fire Arrow` | `elemcount__Fire >= 2` | `deck_size <= 9` | **Picked `Fire Arrow`? (`y`)** |
| :---: | :---: | :---: | :---: | :---: |
| 1 | 1 (Yes) | 1 (Yes) | 1 (Yes) | **1** |
| 2 | 1 (Yes) | 1 (Yes) | 0 (No) | **1** |
| 3 | 1 (Yes) | 1 (Yes) | 1 (Yes) | **1** |
| 4 | 1 (Yes) | 0 (No) | 1 (Yes) | **1** |
| 5 | 1 (Yes) | 0 (No) | 0 (No) | **0** |
| 6 | 0 (No) | 0 (No) | 1 (Yes) | **0** |
| 7 | 0 (No) | 0 (No) | 0 (No) | **0** |
| 8 | 0 (No) | 0 (No) | 1 (Yes) | **0** |

### Step A: Measure "Messiness" (Entropy)
**Entropy** $H(S)$ measures how mixed/uncertain a group is (from `0.0` = 100% pure, to `1.0` = 50/50 split):

$$H(S) = -p_1 \log_2(p_1) - p_0 \log_2(p_0)$$

In our 8 rounds, there are **4 `1`s** and **4 `0`s** ($p_1 = 0.5$, $p_0 = 0.5$):

$$H(\text{Parent}) = -0.5 \log_2(0.5) - 0.5 \log_2(0.5) = \mathbf{1.00}$$

That's maximum messiness (`1.00`) — we don't know yet if `Fire Arrow` will be picked!

### Step B: Test a Split & Compute Information Gain
**Information Gain (IG)** = how much *messiness* disappears after asking a Yes/No question:

$$\text{IG} = H(\text{Parent}) - \left( \frac{|S_{\text{Yes}}|}{|S|} H(S_{\text{Yes}}) + \frac{|S_{\text{No}}|}{|S|} H(S_{\text{No}}) \right)$$

Let's compare two candidate questions:

1. **Question 1: `has__Fire Arrow == 1`?**
   - **Yes branch (5 rounds):** `[1, 1, 1, 1, 0]` $\rightarrow$ $4/5 = 0.80$, $1/5 = 0.20$ $\rightarrow$ $H = 0.722$
   - **No branch (3 rounds):** `[0, 0, 0]` $\rightarrow$ 100% pure! $\rightarrow$ $H = 0.000$
   - Weighted child entropy: $\frac{5}{8}(0.722) + \frac{3}{8}(0.000) = 0.451$
   - **Information Gain:** $1.000 - 0.451 = \mathbf{0.549}$

2. **Question 2: `deck_size <= 9`?**
   - **Yes branch (5 rounds):** `[1, 1, 1, 0, 0]` $\rightarrow$ $3/5 = 0.60$, $2/5 = 0.40$ $\rightarrow$ $H = 0.971$
   - **No branch (3 rounds):** `[1, 0, 0]` $\rightarrow$ $1/3 = 0.33$, $2/3 = 0.67$ $\rightarrow$ $H = 0.918$
   - Weighted child entropy: $\frac{5}{8}(0.971) + \frac{3}{8}(0.918) = 0.951$
   - **Information Gain:** $1.000 - 0.951 = \mathbf{0.049}$

**Winner:** `0.549 > 0.049`! The tree puts `has__Fire Arrow == 1` at the top, and repeats this process down the branches until it reaches **leaf boxes** (either pure or at `max_depth = 18`).

*(Note: scikit-learn's `RandomForestClassifier` uses **Gini Impurity** by default, which behaves almost identically to Entropy and is slightly faster to compute.)*

---

## 3. Real Trace on Your Trained Model

Let's pass a simulated 6-card Round 4 hand into your actual trained `archery_combo_model.joblib`:
```python
hand = ["Fire Arrow", "Lava Arrow", "Wind Arrow", "Ice Arrow", "Stone Arrow", "Aqua Arrow"]
```

### Inside Tree #0 (`clf.estimators_[0]`)
Your hand walks down **14 real splits** inside Tree #0:
```text
has__Plasma Arrow <= 0.5  (No Plasma Arrow in hand -> left)
  -> has__Solar Arrow <= 0.5  (No -> left)
    -> has__Storm Arrow <= 0.5  (No -> left)
      -> ...
        -> min_deck_damage <= 21.0  (min is 22.0 -> right)
          -> has__Ice Arrow <= 0.5  (Yes, Ice Arrow is in hand -> right)
            -> max_deck_damage <= 34.5  (max is 34.0 -> left)
              -> ...
                -> elemcount__Earth <= 0.5  (Stone Arrow = 1 Earth -> right)
                  -> LEAF BOX (3 matching training rounds!)
```

Inside that leaf box, Tree #0 counts how often each of the 30 arrows was `1` vs `0` in those 3 rounds.

### Averaging All 200 Trees (`clf.predict_proba`)
All 200 trees do the same thing and average their leaf fractions. For our 6-card hand, your trained model outputs:

| Arrow in Hand | Element | Raw Forest `P(picked = 1)` | Normalized Share (sums to `1.00`) |
| :--- | :--- | :---: | :---: |
| **Stone Arrow** | Earth | `0.294` | `19.8%` |
| **Wind Arrow** | Air | `0.268` | `18.1%` |
| **Ice Arrow** | Ice | `0.266` | `17.9%` |
| **Fire Arrow** | Fire | `0.264` | `17.8%` |
| **Aqua Arrow** | Water | `0.200` | `13.5%` |
| **Lava Arrow** | Fire | `0.189` | `12.8%` |

Then [`AIAgent.pick_ai_combo`](file:///E:/Archery-Combat-Game-_MAIN/ai_agent.py#L148) uses those normalized percentages to sample ~180 likely 3-arrow player combos and picks the AI's best counter!

---

## 4. Crucial Concept: `probs = arr / arr.sum()` (Before vs. After Training)

### What `arr / arr.sum()` Does
It **normalizes** any list of positive numbers into percentages that add up to **`1.0` (100%)**, which `np.random.choice(..., p=probs)` requires.

Example: `arr = [200, 100, 100]` $\rightarrow$ `arr.sum() = 400` $\rightarrow$ `arr / arr.sum() = [0.50, 0.25, 0.25]`.

### Two Different Places It Appears in This Project

| Where | What `arr` Is | Role in Pipeline | Link |
| :--- | :--- | :--- | :--- |
| **Place A (Before Training)** | Power scores of all 455 combos in a simulated hand | Picks which combo the simulated player chose $\rightarrow$ **creates the `y` (`0/1`) training labels** | [`model_train.py` (line 104)](file:///E:/Archery-Combat-Game-_MAIN/model_train.py#L104) |
| **Place B (During Game)** | Raw `P(picked = 1)` scores from the 200-tree Random Forest for arrows in hand | Rescales Random Forest outputs (e.g. sum `1.481` $\rightarrow$ `1.00`) so `pick_ai_combo` can sample likely player hands | [`ai_agent.py` (line 75)](file:///E:/Archery-Combat-Game-_MAIN/ai_agent.py#L75) |

### Why Top-3 Recall Was `29.78%` on Synthetic Data
In Place A (`model_train.py`), dividing linearly across **all 455 combos** gives the #1 synergy combo ~`200` tickets while ~400 average/weak combos get ~`100` tickets each (~`40,000` tickets total). So the simulated player picks near-random combos most of the time, capping predictability around `~30%`.

**How to boost it:**
1. **Sharpen the simulated player** (pick from the **top 3–5 combos** or weight by `arr ** 4`) so synthetic data reflects real tactical play.
2. **Log real human matches** into [`human_game_log.csv`](file:///E:/Archery-Combat-Game-_MAIN/human_game_log.csv) so the Random Forest learns your actual habits.

---

## 5. Accuracy vs. Recall (How We Evaluate the 30-Arrow Model)

### Why Plain **Accuracy** Lies Here
In every round, out of **30 arrows**, the player picks **3 arrows (`1`)** and leaves **27 arrows (`0`)** unpicked.
- A **broken model** that guesses `0` for all 30 arrows gets **27/30 = 90% Accuracy**, even though it predicted **zero** of the player's actual picks.
- Because `0`s outnumber `1`s 9-to-1, Accuracy is misleading.

### What **In-Hand Top-3 Recall** Measures Instead
Recall ignores the 27 `0`s and asks only:
> *"Out of the **3 arrows the player actually picked**, how many individual arrows did the model's Top-3 guesses catch?"*

- **Numerator (`hits`):** Count of **individual arrows** caught (not complete 3-arrow combos):
  - Catch 3 of 3 $\rightarrow$ `+3` | Catch 2 of 3 $\rightarrow$ `+2` | Catch 1 of 3 $\rightarrow$ `+1` | Catch 0 $\rightarrow$ `+0`
- **Denominator (`total_picks`):** Total arrows actually picked (`3` per round, **not** `15` hand size).
  - Across the **2,400** test rounds (20% of 12,000): `2,400 × 3 = 7,200` total picked arrows.
- **Example:** In a 15-arrow hand, if the model's Top-3 guesses match **2** of the player's **3** actual picks, that round scores **2 / 3 (66.7%)**.

### Our Three Bot Tiers (Proven by Recall)
| Difficulty | Bot Name | Combo Scope | In-Hand Top-3 Recall | In-Hand Top-5 Recall |
| :--- | :--- | :--- | :---: | :---: |
| **Easy** | **Scout Veer** | All combos (`100%`, `power^1`) | `30.00%` | `51.11%` |
| **Medium** | **Commander Arjun** | Top `25%` (`power^3`) | `45.88%` | `67.07%` |
| **Hard** | **Grandmaster Karna** | Top `5%` / top 3 (`power^5`) | `52.40%` (`~3,773 / 7,200`) | `74.46%` |
