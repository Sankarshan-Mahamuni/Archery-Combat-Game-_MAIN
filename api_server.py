"""FastAPI backend serving the ML Archery Combat Arena & dark-fantasy Web UI."""
import gc
import os
import random
import time
from typing import List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ai_agent import AIAgent, BOT_PROFILES
from battle_engine import (
    EFFECTIVENESS,
    ELEMENT_PASSIVES,
    ELEMENT_POOL,
    ELEMENT_POWER_CARDS,
    OPPOSITE_PAIRS,
    REALMS,
    SYNERGY_CHAINS,
    WEAPON_MAP,
    WEAPON_NAMES,
    WEAPONS,
    resolve_round,
)

app = FastAPI(title="Archery Combat Strategy Arena")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Keep only 1 active AIAgent in RAM at a time so Render's 512 MB free tier stays safe
_AGENTS: dict[str, AIAgent] = {}


def get_agent(difficulty: str) -> AIAgent:
    diff = difficulty.lower() if difficulty.lower() in BOT_PROFILES else "medium"
    if diff not in _AGENTS:
        _AGENTS.clear()
        gc.collect()
        _AGENTS[diff] = AIAgent(difficulty=diff)
    return _AGENTS[diff]


class NewMatchRequest(BaseModel):
    difficulty: str = "medium"


class PlayRoundRequest(BaseModel):
    difficulty: str = "medium"
    player_deck: List[str]
    ai_deck: List[str]
    player_choice: List[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/config")
def get_config():
    eff_list = [
        {"attacker": a, "defender": d, "multiplier": m}
        for (a, d), m in EFFECTIVENESS.items()
    ]
    return {
        "weapons": WEAPONS,
        "elements": ELEMENT_POOL,
        "passives": ELEMENT_PASSIVES,
        "power_cards": ELEMENT_POWER_CARDS,
        "realms": [{"name": r["name"], "elements": sorted(list(r["elements"])), "law": r["law"]} for r in REALMS],
        "effectiveness": eff_list,
        "synergy_chains": [sorted(list(c)) for c in SYNERGY_CHAINS],
        "opposite_pairs": [sorted(list(p)) for p in OPPOSITE_PAIRS],
        "bots": {
            k: {"difficulty": k, "name": v["name"]}
            for k, v in BOT_PROFILES.items()
        },
    }


@app.post("/api/new-match")
def new_match(req: NewMatchRequest):
    agent = get_agent(req.difficulty)
    p_cards = WEAPON_NAMES.copy()
    random.shuffle(p_cards)
    a_cards = WEAPON_NAMES.copy()
    random.shuffle(a_cards)
    return {
        "match_id": int(time.time()),
        "difficulty": agent.difficulty,
        "bot_name": agent.bot_name,
        "player_deck": p_cards[:15],
        "ai_deck": a_cards[:15],
        "player_hp": 200,
        "ai_hp": 200,
        "round": 1,
        "max_rounds": 5,
    }


@app.post("/api/play-round")
def play_round(req: PlayRoundRequest):
    if len(req.player_choice) != 3:
        raise HTTPException(status_code=400, detail="Must select exactly 3 arrows.")
    for c in req.player_choice:
        if c not in WEAPON_MAP or c not in req.player_deck:
            raise HTTPException(status_code=400, detail=f"Invalid arrow choice: {c}")

    agent = get_agent(req.difficulty)
    predicted_probs = agent.predict_player_probs(req.player_deck)
    ai_choice = agent.pick_ai_combo(req.ai_deck, req.player_deck, player_probs=predicted_probs)
    details = resolve_round(req.player_choice, ai_choice, debug=True)

    # Top-3 predicted arrows for optional post-round insight
    ranked = sorted(
        zip(req.player_deck, predicted_probs.tolist()),
        key=lambda x: x[1],
        reverse=True,
    )
    details["ai_predicted_top3"] = [
        {"name": name, "prob": round(prob * 100, 1)} for name, prob in ranked[:3]
    ]
    details["bot_name"] = agent.bot_name
    return details


if os.path.isdir("assets"):
    app.mount("/assets", StaticFiles(directory="assets"), name="assets")

if os.path.isdir("web"):
    app.mount("/static", StaticFiles(directory="web"), name="static")


@app.get("/")
def serve_index():
    index_path = os.path.join("web", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Web UI not found"}
