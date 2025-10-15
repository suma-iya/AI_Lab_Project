from typing import Dict, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from uuid import uuid4

from game_state import GameState
from ai_strategies import AIAgent


class CreateGameRequest(BaseModel):
    height: int = Field(20, ge=5, le=200)
    width: int = Field(5, ge=3, le=50)
    obstacle_density: float = Field(0.3, ge=0.0, le=0.9)


class MoveRequest(BaseModel):
    game_id: str
    move: int = Field(..., ge=0, le=2)


class StrategyRequest(BaseModel):
    game_id: str
    strategy: str = Field(..., pattern="^(heuristic|adversarial|fuzzy)$")


class GameIdRequest(BaseModel):
    game_id: str


def serialize_state(game_state: GameState) -> Dict:
    return {
        "height": game_state.height,
        "width": game_state.width,
        "grid": game_state.grid.tolist(),
        "player_pos": list(game_state.player_pos),
        "ai_pos": list(game_state.ai_pos),
        "turn_counter": game_state.turn_counter,
        "player_score": game_state.player_score,
        "ai_score": game_state.ai_score,
        "player_turns_remaining": game_state.player_turns_remaining,
        "ai_turns_remaining": game_state.ai_turns_remaining,
        "current_player": game_state.current_player,
        "bonus_cells": game_state.bonus_cells,
        "collected_bonuses": list(game_state.collected_bonuses),
        "dynamic_obstacles": game_state.dynamic_obstacles,
        "game_over": game_state.game_over,
        "winner": game_state.winner,
    }


app = FastAPI(title="Score-Based Adversarial Grid Game API", version="2.0.0")


# In-memory session store: game_id -> { state, agent, strategy }
GAMES: Dict[str, Dict] = {}


@app.post("/create_game")
def create_game(req: CreateGameRequest) -> Dict:
    game_state = GameState(height=req.height, width=req.width, obstacle_density=req.obstacle_density)
    agent = AIAgent(game_state)
    game_id = str(uuid4())
    GAMES[game_id] = {"state": game_state, "agent": agent, "strategy": "fuzzy"}
    return {"game_id": game_id, "state": serialize_state(game_state), "strategy": "fuzzy"}


def get_game(game_id: str) -> Dict:
    game = GAMES.get(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@app.get("/state/{game_id}")
def get_state(game_id: str) -> Dict:
    game = get_game(game_id)
    return {"state": serialize_state(game["state"]), "strategy": game["strategy"]}


@app.post("/player_move")
def player_move(req: MoveRequest) -> Dict:
    game = get_game(req.game_id)
    state: GameState = game["state"]
    result = state.move_player(req.move)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["reason"])
    state.switch_turn()
    return {"state": serialize_state(state), "move_result": result}


@app.post("/ai_move")
def ai_move(req: GameIdRequest) -> Dict:
    game = get_game(req.game_id)
    state: GameState = game["state"]
    agent: AIAgent = game["agent"]
    strategy: str = game["strategy"]
    move, info = agent.make_move(strategy)
    result = state.move_ai(move)
    state.switch_turn()
    return {"state": serialize_state(state), "ai_decision": info, "ai_move": move, "move_result": result}


@app.post("/set_strategy")
def set_strategy(req: StrategyRequest) -> Dict:
    game = get_game(req.game_id)
    game["strategy"] = req.strategy
    return {"strategy": req.strategy}


@app.post("/restart")
def restart(req: GameIdRequest) -> Dict:
    game = get_game(req.game_id)
    old_state: GameState = game["state"]
    # Recreate state with same parameters
    new_state = GameState(height=old_state.height, width=old_state.width, obstacle_density=old_state.obstacle_density)
    new_agent = AIAgent(new_state)
    game["state"] = new_state
    game["agent"] = new_agent
    return {"state": serialize_state(new_state), "strategy": game["strategy"]}


@app.delete("/delete/{game_id}")
def delete(game_id: str) -> Dict:
    if game_id in GAMES:
        del GAMES[game_id]
        return {"deleted": True}
    raise HTTPException(status_code=404, detail="Game not found")


# Convenience root
@app.get("/")
def root() -> Dict:
    return {"service": "Score-Based Adversarial Grid Game API", "version": "2.0.0", "endpoints": [
        "/create_game", "/state/{game_id}", "/player_move", "/ai_move", "/set_strategy", "/restart", "/delete/{game_id}"
    ]}


