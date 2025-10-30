import random
import numpy as np
from typing import Tuple, List, Dict, Optional
from game_state import GameState

class AIStrategies:
    """Improved AI strategies with optimal adversarial search."""
    
    def __init__(self, game_state: GameState):
        self.game_state = game_state
        self.max_depth = 8  # Increased depth for better lookahead
        self.cost_grid = None
        self.transposition_table = {}  # Cache for game states
    
    def evaluate_game_state(self, ai_pos: Tuple[int, int], player_pos: Tuple[int, int], 
                           ai_score: int, player_score: int, depth: int) -> float:
        """
        Improved heuristic evaluation function for game states.
        Returns a score representing the advantage of the AI player.
        """
        # Base score difference (most important factor)
        score_diff = (ai_score - player_score) * 100
        
        # Distance to finish line (closer is better for AI)
        ai_distance = max(0, ai_pos[0] - self.game_state.finish_row)
        player_distance = max(0, player_pos[0] - self.game_state.finish_row)
        
        # Heavily weight being closer to finish
        distance_advantage = (player_distance - ai_distance) * 50
        
        # Finishing bonus
        finish_bonus = 0
        if ai_distance == 0:
            finish_bonus = 1000  # Huge bonus for finishing
        if player_distance == 0:
            finish_bonus -= 1000  # Huge penalty if player finished
        
        # Bonus collection potential with distance weighting
        bonus_value = 0
        for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
            ai_dist = abs(ai_pos[0] - bonus_row) + abs(ai_pos[1] - bonus_col)
            player_dist = abs(player_pos[0] - bonus_row) + abs(player_pos[1] - bonus_col)
            
            # Only consider bonuses that are reachable (ahead of current position)
            if bonus_row <= ai_pos[0]:
                # Value bonus more if AI is closer
                if ai_dist < player_dist:
                    # Discount by distance
                    bonus_value += (bonus_points * 20) / (ai_dist + 1)
                elif ai_dist > player_dist:
                    bonus_value -= (bonus_points * 10) / (player_dist + 1)
        
        # Obstacle penalty - count obstacles in immediate path
        obstacle_penalty = 0
        
        # Check AI's forward path
        ai_forward_pos = self.game_state._calculate_new_position(ai_pos[0], ai_pos[1], 1)
        if self.game_state.grid[ai_forward_pos[0], ai_forward_pos[1]] == 1:
            obstacle_penalty -= 30  # Penalty for blocked forward path
        
        # Check player's forward path
        player_forward_pos = self.game_state._calculate_new_position(player_pos[0], player_pos[1], 1)
        if self.game_state.grid[player_forward_pos[0], player_forward_pos[1]] == 1:
            obstacle_penalty += 15  # Bonus if player is blocked
        
        # Mobility advantage - more available moves is better
        ai_moves = len(self.game_state.get_available_moves(ai_pos))
        player_moves = len(self.game_state.get_available_moves(player_pos))
        mobility_bonus = (ai_moves - player_moves) * 5
        
        # Depth penalty (prefer shorter paths to victory)
        depth_penalty = depth * 2
        
        # Positional advantage - prefer center columns
        center_col = self.game_state.width // 2
        ai_center_dist = abs(ai_pos[1] - center_col)
        player_center_dist = abs(player_pos[1] - center_col)
        center_bonus = (player_center_dist - ai_center_dist) * 3
        
        total_score = (score_diff + distance_advantage + finish_bonus + 
                      bonus_value + obstacle_penalty + mobility_bonus + 
                      center_bonus - depth_penalty)
        
        return total_score
    
    def get_state_hash(self, ai_pos: Tuple[int, int], player_pos: Tuple[int, int], 
                      ai_score: int, player_score: int) -> int:
        """Create a hash for the game state for transposition table."""
        return hash((ai_pos, player_pos, ai_score, player_score))
    
    def minimax(self, ai_pos: Tuple[int, int], player_pos: Tuple[int, int], 
                ai_score: int, player_score: int, depth: int, is_maximizing: bool, 
                alpha: float = float('-inf'), beta: float = float('inf')) -> float:
        """
        Improved Minimax algorithm with alpha-beta pruning and transposition table.
        Returns the best score for the current player.
        """
        # Check transposition table
        state_hash = self.get_state_hash(ai_pos, player_pos, ai_score, player_score)
        if state_hash in self.transposition_table:
            cached_depth, cached_score = self.transposition_table[state_hash]
            if cached_depth >= depth:
                return cached_score
        
        # Terminal conditions
        if depth >= self.max_depth:
            eval_score = self.evaluate_game_state(ai_pos, player_pos, ai_score, player_score, depth)
            self.transposition_table[state_hash] = (depth, eval_score)
            return eval_score
        
        # Check if game is over
        ai_finished = ai_pos[0] <= self.game_state.finish_row
        player_finished = player_pos[0] <= self.game_state.finish_row
        
        if ai_finished and player_finished:
            # Both finished, return final score difference with huge weight
            final_score = (ai_score - player_score) * 1000
            self.transposition_table[state_hash] = (depth, final_score)
            return final_score
        elif ai_finished:
            # AI finished first, return very high score
            score = 5000 + (ai_score - player_score) * 100
            self.transposition_table[state_hash] = (depth, score)
            return score
        elif player_finished:
            # Player finished first, return very low score
            score = -5000 + (ai_score - player_score) * 100
            self.transposition_table[state_hash] = (depth, score)
            return score
        
        if is_maximizing:
            # AI's turn (maximizing player)
            max_eval = float('-inf')
            ai_moves = self.game_state.get_available_moves(ai_pos)
            
            # Sort moves to improve pruning (forward moves first)
            ai_moves_sorted = sorted(ai_moves, key=lambda m: 0 if m == 1 else 1)
            
            for move in ai_moves_sorted:
                new_pos = self.game_state._calculate_new_position(ai_pos[0], ai_pos[1], move)
                new_row, new_col = new_pos
                
                # Skip if out of bounds
                if new_row < 0 or new_row >= self.game_state.height:
                    continue
                
                # Calculate new score with obstacle handling
                new_ai_score = ai_score
                actual_pos = new_pos
                
                if self.game_state.grid[new_row, new_col] == 1:
                    # Hit obstacle: -2 points and push back 2 rows
                    new_ai_score -= 2
                    pushed_row = min(self.game_state.height - 1, new_row + 2)
                    actual_pos = (pushed_row, new_col)
                else:
                    # Valid move: +1 point
                    new_ai_score += 1
                    
                    # Apply penalty if player has finished
                    if player_finished and move == 1:
                        new_ai_score -= 1
                    
                    # Check for bonus collection
                    bonus_points = 0
                    for bonus_row, bonus_col, points in self.game_state.get_available_bonuses():
                        if (new_row, new_col) == (bonus_row, bonus_col):
                            bonus_points = points
                            break
                    
                    if bonus_points > 0:
                        new_ai_score += bonus_points
                        # Bonus jump
                        jump_row = max(self.game_state.finish_row, new_row - bonus_points)
                        actual_pos = (jump_row, new_col)
                
                # Recursive call for player's turn
                eval_score = self.minimax(actual_pos, player_pos, new_ai_score, player_score, 
                                        depth + 1, False, alpha, beta)
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                
                # Alpha-beta pruning
                if beta <= alpha:
                    break
            
            self.transposition_table[state_hash] = (depth, max_eval)
            return max_eval if max_eval != float('-inf') else self.evaluate_game_state(ai_pos, player_pos, ai_score, player_score, depth)
        
        else:
            # Player's turn (minimizing player)
            min_eval = float('inf')
            player_moves = self.game_state.get_available_moves(player_pos)
            
            # Sort moves to improve pruning
            player_moves_sorted = sorted(player_moves, key=lambda m: 0 if m == 1 else 1)
            
            for move in player_moves_sorted:
                new_pos = self.game_state._calculate_new_position(player_pos[0], player_pos[1], move)
                new_row, new_col = new_pos
                
                # Skip if out of bounds
                if new_row < 0 or new_row >= self.game_state.height:
                    continue
                
                # Calculate new score with obstacle handling
                new_player_score = player_score
                actual_pos = new_pos
                
                if self.game_state.grid[new_row, new_col] == 1:
                    # Hit obstacle
                    new_player_score -= 2
                    pushed_row = min(self.game_state.height - 1, new_row + 2)
                    actual_pos = (pushed_row, new_col)
                else:
                    # Valid move
                    new_player_score += 1
                    
                    # Apply penalty if AI has finished
                    if ai_finished and move == 1:
                        new_player_score -= 1
                    
                    # Check for bonus collection
                    bonus_points = 0
                    for bonus_row, bonus_col, points in self.game_state.get_available_bonuses():
                        if (new_row, new_col) == (bonus_row, bonus_col):
                            bonus_points = points
                            break
                    
                    if bonus_points > 0:
                        new_player_score += bonus_points
                        # Bonus jump
                        jump_row = max(self.game_state.finish_row, new_row - bonus_points)
                        actual_pos = (jump_row, new_col)
                
                # Recursive call for AI's turn
                eval_score = self.minimax(ai_pos, actual_pos, ai_score, new_player_score, 
                                        depth + 1, True, alpha, beta)
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                
                # Alpha-beta pruning
                if beta <= alpha:
                    break
            
            self.transposition_table[state_hash] = (depth, min_eval)
            return min_eval if min_eval != float('inf') else self.evaluate_game_state(ai_pos, player_pos, ai_score, player_score, depth)
    
    def find_best_move_minimax(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Find the best move using improved minimax algorithm.
        Returns: (best_move, decision_info)
        """
        # Clear transposition table for new search
        self.transposition_table.clear()
        
        ai_moves = self.game_state.get_available_moves(ai_position)
        best_move = 1  # Default to forward
        best_score = float('-inf')
        move_scores = {}
        
        # Sort moves to try forward first
        ai_moves_sorted = sorted(ai_moves, key=lambda m: 0 if m == 1 else 1)
        
        for move in ai_moves_sorted:
            new_pos = self.game_state._calculate_new_position(ai_position[0], ai_position[1], move)
            new_row, new_col = new_pos
            
            # Calculate new score for this move
            new_ai_score = self.game_state.ai_score
            actual_pos = new_pos
            
            if self.game_state.grid[new_row, new_col] == 1:
                # Obstacle: -2 points
                new_ai_score -= 2
                pushed_row = min(self.game_state.height - 1, new_row + 2)
                actual_pos = (pushed_row, new_col)
                # Usually want to avoid obstacles
                move_scores[move] = float('-inf')
                continue
            else:
                # Valid move: +1 point
                new_ai_score += 1
                
                # Apply penalty if player has finished
                if self.game_state.has_player_finished("player") and move == 1:
                    new_ai_score -= 1
                
                # Check for bonus collection
                bonus_points = 0
                for bonus_row, bonus_col, points in self.game_state.get_available_bonuses():
                    if (new_row, new_col) == (bonus_row, bonus_col):
                        bonus_points = points
                        break
                
                if bonus_points > 0:
                    new_ai_score += bonus_points
                    # Bonus jump
                    jump_row = max(self.game_state.finish_row, new_row - bonus_points)
                    actual_pos = (jump_row, new_col)
            
            # Use minimax to evaluate this move
            score = self.minimax(actual_pos, player_position, new_ai_score, 
                               self.game_state.player_score, 0, False)
            
            move_scores[move] = score
            
            if score > best_score:
                best_score = score
                best_move = move
        
        # If all moves lead to obstacles, choose the least bad one
        if best_score == float('-inf') and move_scores:
            best_move = max(move_scores.keys(), key=lambda m: move_scores[m])
            best_score = move_scores[best_move]
        
        decision_info = {
            'strategy': 'Minimax Adversarial Search (Optimal)',
            'best_score': best_score,
            'move_scores': move_scores,
            'selected_move': best_move,
            'depth_searched': self.max_depth,
            'states_evaluated': len(self.transposition_table),
            'reasoning': f"Minimax depth {self.max_depth}: best score {best_score:.1f}, evaluated {len(self.transposition_table)} states"
        }
        
        return best_move, decision_info
    
    def adversarial_search(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        True Adversarial Search using minimax with opponent modeling.
        This now properly uses minimax to find optimal moves.
        Returns: (best_move, decision_info)
        """
        # Use minimax for optimal adversarial play
        return self.find_best_move_minimax(ai_position, player_position)
    
    def heuristic_search(self, ai_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Fast heuristic search without opponent modeling.
        Good for quick decisions when full minimax is too slow.
        Returns: (best_move, decision_info)
        """
        available_moves = self.game_state.get_available_moves(ai_position)
        scores = {}
        
        for move in available_moves:
            new_pos = self.game_state._calculate_new_position(ai_position[0], ai_position[1], move)
            new_row, new_col = new_pos
            
            # Skip if obstacle at destination
            if self.game_state.grid[new_row, new_col] == 1:
                scores[move] = -100
                continue
            
            # Start with base score
            score = 10
            
            # Prioritize forward movement heavily
            if move == 1:  # Forward
                score += 50
                # Extra bonus if moving closer to finish
                if new_row < ai_position[0]:
                    score += 30
            elif move == 0 or move == 2:  # Side moves
                score += 5
            else:  # Backward
                score -= 30
            
            # Distance to finish line bonus
            distance_to_finish = new_row - self.game_state.finish_row
            score -= distance_to_finish * 5
            
            # Bonus collection potential
            for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                if (new_row, new_col) == (bonus_row, bonus_col):
                    score += bonus_points * 50  # Huge bonus for collecting
                else:
                    distance = abs(new_row - bonus_row) + abs(new_col - bonus_col)
                    if distance <= 3:
                        score += (bonus_points * 10) / (distance + 1)
            
            # Penalty if opponent has finished and we're moving forward
            if self.game_state.has_player_finished("player") and move == 1:
                score -= 15
            
            # Obstacle penalty
            obstacles_ahead = self.game_state.get_obstacles_ahead(ai_position, move)
            score -= obstacles_ahead * 15
            
            scores[move] = score
        
        if scores:
            best_move = max(scores.keys(), key=lambda m: scores[m])
        else:
            best_move = 1
            
        decision_info = {
            'strategy': 'Heuristic Search (Fast)',
            'scores': scores,
            'selected_move': best_move,
            'reasoning': f"Heuristic chose move {best_move} with score {scores.get(best_move, 0):.1f}"
        }
        
        return best_move, decision_info
    
    def fuzzy_logic(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Fuzzy Logic with dynamic risk assessment.
        Uses simplified minimax for critical positions.
        Returns: (best_move, decision_info)
        """
        # Determine game situation
        score_diff = self.game_state.ai_score - self.game_state.player_score
        ai_distance = ai_position[0] - self.game_state.finish_row
        player_distance = player_position[0] - self.game_state.finish_row
        
        # If close to winning or losing, use full minimax
        if abs(score_diff) > 5 or ai_distance <= 3 or player_distance <= 3:
            # Use reduced depth minimax for speed
            old_depth = self.max_depth
            self.max_depth = 6
            result = self.find_best_move_minimax(ai_position, player_position)
            self.max_depth = old_depth
            result[1]['strategy'] = 'Fuzzy Logic (Minimax Mode)'
            return result
        else:
            # Use heuristic for normal play
            result = self.heuristic_search(ai_position)
            result[1]['strategy'] = 'Fuzzy Logic (Heuristic Mode)'
            return result


class AIAgent:
    """Main AI agent that combines all strategies."""
    
    def __init__(self, game_state: GameState):
        self.strategies = AIStrategies(game_state)
        self.game_state = game_state
        
    def make_move(self, strategy: str = "adversarial") -> Tuple[int, Dict]:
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
        elif strategy in ["minimax", "pathfinding"]:
            # Both use minimax now
            return self.strategies.find_best_move_minimax(ai_pos, player_pos)
        else:
            # Default to adversarial (optimal play)
            return self.strategies.adversarial_search(ai_pos, player_pos)
