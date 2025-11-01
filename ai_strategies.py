import random
import numpy as np
from typing import Tuple, List, Dict, Optional
from game_state import GameState
import copy # Make sure copy is imported

class AIStrategies:
    """FIXED AI strategies that work with the provided game_state.py"""
    
    def __init__(self, game_state: GameState):
        self.game_state = game_state
        self.max_depth = 4  # Kept at 4 for speed.
        self.transposition_table = {}

    def evaluate_game_state(self, game_state: GameState) -> float:
        """
        Heuristic evaluation function for game states.
        Returns a score representing the advantage of the AI player.
        """
        if game_state.game_over:
            if game_state.winner == "AI":
                return np.inf
            elif game_state.winner == "Human":
                return -np.inf
            else:
                return 0

        # Base score difference (most important factor)
        score_diff = (game_state.ai_score - game_state.player_score) * 100
        
        ai_pos = game_state.ai_pos
        player_pos = game_state.player_pos
        
        ai_distance = max(0, ai_pos[0] - game_state.finish_row)
        player_distance = max(0, player_pos[0] - game_state.finish_row)
        
        # Heavily weight being closer to finish
        distance_advantage = (player_distance - ai_distance) * 50
        
        # Finishing bonus
        finish_bonus = 0
        if ai_distance == 0:
            finish_bonus = 10000
        if player_distance == 0:
            finish_bonus = -10000
        
        # Bonus proximity
        bonus_score = 0
        ai_r, ai_c = ai_pos
        # Use try-except as a failsafe
        try:
            for r, c, points in game_state.get_available_bonuses():
                dist = abs(ai_r - r) + abs(ai_c - c)
                if dist < 3:
                    bonus_score += points * (5 - dist)
        except (AttributeError, TypeError):
             # Failsafe if get_available_bonuses is missing or returns bad data
            pass
        
        return score_diff + distance_advantage + finish_bonus + bonus_score

    def find_best_move_minimax(self) -> Tuple[int, Dict]:
        """
        Wrapper for the minimax algorithm.
        """
        print(f"MINIMAX: Starting search with depth {self.max_depth}")
        self.transposition_table = {} # Clear cache
        
        # Start minimax. self.game_state is already a deep copy
        # provided by the UI thread.
        best_eval, best_move = self.minimax(
            depth=self.max_depth,
            is_maximizing=True,
            game_state=self.game_state, 
            alpha=-np.inf,
            beta=np.inf
        )
        
        if best_move is None:
            best_move = 1 # Default to 'forward' if no move found
            
        print(f"MINIMAX: Search complete. Best move: {best_move}, Eval: {best_eval}")
        
        return best_move, {
            "strategy": "Minimax",
            "best_eval": best_eval,
            "selected_move": best_move
        }

    def minimax(self, depth: int, is_maximizing: bool, game_state: GameState, alpha: float, beta: float) -> Tuple[float, Optional[int]]:
        """
        FIXED: This minimax function uses clone() and move_ai/move_player
        instead of the non-existent simulate_move().
        """
        
        if depth == 0 or game_state.game_over:
            return self.evaluate_game_state(game_state), None

        # --- Transposition Table (Cache) ---
        state_key = (
            depth, is_maximizing, game_state.ai_pos, game_state.player_pos, 
            game_state.ai_score, game_state.player_score, 
            tuple(game_state.collected_bonuses)
        )
        if state_key in self.transposition_table:
            return self.transposition_table[state_key]

        if is_maximizing: # AI's turn
            max_eval = -np.inf
            best_move = None
            
            possible_moves = game_state.get_valid_moves(game_state.ai_pos)
            if not possible_moves:
                return self.evaluate_game_state(game_state), None

            # Try to move forward first
            for move in sorted(possible_moves, key=lambda m: m == 1, reverse=True):
                # Use clone() to simulate
                new_game_state = game_state.clone()
                # Use the real move function on the clone
                new_game_state.move_ai(move)
                new_game_state.switch_turn() # IMPORTANT: switch to player's turn

                eval, _ = self.minimax(depth - 1, False, new_game_state, alpha, beta)
                
                if eval > max_eval:
                    max_eval = eval
                    best_move = move
                
                alpha = max(alpha, eval)
                if beta <= alpha:
                    break # Beta cut-off
            
            self.transposition_table[state_key] = (max_eval, best_move)
            return max_eval, best_move

        else: # Player's turn (Minimizing)
            min_eval = np.inf
            best_move = None
            
            possible_moves = game_state.get_valid_moves(game_state.player_pos)
            if not possible_moves:
                return self.evaluate_game_state(game_state), None

            for move in sorted(possible_moves, key=lambda m: m == 1, reverse=True):
                new_game_state = game_state.clone()
                # Use the real move function on the clone
                new_game_state.move_player(move)
                new_game_state.switch_turn() # IMPORTANT: switch to AI's turn
                
                eval, _ = self.minimax(depth - 1, True, new_game_state, alpha, beta)
                
                if eval < min_eval:
                    min_eval = eval
                    best_move = move
                
                beta = min(beta, eval)
                if beta <= alpha:
                    break # Alpha cut-off
            
            self.transposition_table[state_key] = (min_eval, best_move)
            return min_eval, best_move

    # --- Heuristic and Fuzzy (simpler, less likely to fail) ---
    
    def heuristic_search(self, ai_pos: Tuple[int, int]) -> Tuple[int, Dict]:
        """Simple heuristic: move forward, grab bonuses, avoid obstacles."""
        moves = [0, 1, 2, 3] # L, F, R, B
        best_score = -np.inf
        best_move = 1 # Default forward
        
        evaluations = {}

        for move in moves:
            # Use the internal _move_player for simulation
            # The player_type="" is a signal NOT to update global state (like collected_bonuses)
            new_pos, score_change, outcome = self.game_state._move_player(ai_pos, move, "")
            
            score = score_change * 10 # Base score for outcome
            
            if "obstacle" in outcome:
                score -= 100 # Heavily avoid
            
            # Prefer moves that go forward
            if new_pos[0] < ai_pos[0]:
                score += 50
            # Avoid moves that go backward
            elif new_pos[0] > ai_pos[0]:
                score -= 50
            
            evaluations[move] = score
            if score > best_score:
                best_score = score
                best_move = move
        
        return best_move, {"strategy": "Heuristic", "evaluations": evaluations}

    def fuzzy_logic(self, ai_pos: Tuple[int, int], player_pos: Tuple[int, int]) -> Tuple[int, Dict]:
        """Run minimax if close, otherwise run heuristic."""
        distance = abs(ai_pos[0] - player_pos[0]) + abs(ai_pos[1] - player_pos[1])
        
        # If players are close or AI is near finish, use minimax
        if distance < 5 or ai_pos[0] < self.game_state.height // 2: 
            print("FUZZY: Players are close, switching to Minimax.")
            return self.find_best_move_minimax()
        else:
            print("FUZZY: Players are far, using simple Heuristic.")
            return self.heuristic_search(ai_pos)

    def adversarial_search(self, ai_pos: Tuple[int, int], player_pos: Tuple[int, int]) -> Tuple[int, Dict]:
        """Adversarial is just Minimax."""
        return self.find_best_move_minimax()


class AIAgent:
    """Main AI agent that combines all strategies."""
    
    def __init__(self, game_state: GameState):
        self.game_state = game_state # This will be a *copy* when in the thread
        self.strategies = AIStrategies(self.game_state)
        
    def make_move(self, strategy: str = "fuzzy") -> Tuple[int, Dict]:
        """
        Make an AI move using the specified strategy.
        Returns: (move, decision_info)
        """
        ai_pos = self.game_state.ai_pos
        player_pos = self.game_state.player_pos
        
        if strategy == "heuristic":
            return self.strategies.heuristic_search(ai_pos)
        elif strategy == "adversarial":
            return self.strategies.adversarial_search(ai_pos, player_pos)
        elif strategy == "fuzzy":
            return self.strategies.fuzzy_logic(ai_pos, player_pos)
        elif strategy == "minimax":
            return self.strategies.find_best_move_minimax()
        elif strategy == "pathfinding": # Pathfinding is now just minimax
            return self.strategies.find_best_move_minimax()
        else:
            print(f"Unknown strategy: {strategy}, defaulting to fuzzy.")
            return self.strategies.fuzzy_logic(ai_pos, player_pos)