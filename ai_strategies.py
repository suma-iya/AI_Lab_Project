import random
from typing import Tuple, List, Dict, Optional
from game_state import GameState

class AIStrategies:
    """Implements the three AI strategies for the score-based adversarial game."""
    
    def __init__(self, game_state: GameState):
        self.game_state = game_state
        
    def heuristic_search(self, ai_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Heuristic Search: Evaluate moves based on score potential and bonus collection.
        Returns: (best_move, decision_info)
        """
        available_moves = self.game_state.get_available_moves(ai_position)
        scores = {}
        
        for move in available_moves:
            # Calculate new position after move
            new_pos = self.game_state._calculate_new_position(ai_position[0], ai_position[1], move)
            new_row, new_col = new_pos
            
            # Skip if obstacle at destination
            if self.game_state.grid[new_row, new_col] == 1:
                scores[move] = {
                    'score': -10,  # Very low score for obstacle
                    'base_score': 0,
                    'bonus_potential': 0,
                    'obstacles_ahead': 1,
                    'risk_penalty': 10
                }
                continue
            
            # Base score for valid move
            base_score = 1
            
            # Check for bonus collection potential
            bonus_potential = 0
            for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                # Calculate distance to bonus
                distance = abs(new_row - bonus_row) + abs(new_col - bonus_col)
                if distance <= 2:  # Within 2 moves of bonus
                    bonus_potential += bonus_points * (3 - distance) / 3
            
            # Count obstacles in path ahead
            obstacles_ahead = self.game_state.get_obstacles_ahead(ai_position, move)
            
            # Risk assessment
            risk_penalty = obstacles_ahead * 0.5
            
            # Calculate final score
            score = base_score + bonus_potential - risk_penalty
            
            scores[move] = {
                'score': score,
                'base_score': base_score,
                'bonus_potential': bonus_potential,
                'obstacles_ahead': obstacles_ahead,
                'risk_penalty': risk_penalty
            }
        
        # Choose move with highest score
        if scores:
            best_move = max(scores.keys(), key=lambda m: scores[m]['score'])
        else:
            best_move = 1  # Default to forward move
            
        decision_info = {
            'strategy': 'Heuristic Search',
            'scores': scores,
            'selected_move': best_move,
            'reasoning': f"Chose move {best_move} with score {scores.get(best_move, {}).get('score', 0):.2f}"
        }
        
        return best_move, decision_info
    
    def adversarial_search(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Adversarial Search: Predict player's move and try to block or outcompete them.
        Returns: (best_move, decision_info)
        """
        # Predict player's best move using heuristic approach
        player_moves = self.game_state.get_available_moves(player_position)
        player_scores = {}
        
        for move in player_moves:
            new_pos = self.game_state._calculate_new_position(player_position[0], player_position[1], move)
            new_row, new_col = new_pos
            
            # Skip if obstacle
            if self.game_state.grid[new_row, new_col] == 1:
                player_scores[move] = -10
                continue
            
            # Calculate player's potential score
            base_score = 1
            bonus_potential = 0
            for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                distance = abs(new_row - bonus_row) + abs(new_col - bonus_col)
                if distance <= 2:
                    bonus_potential += bonus_points * (3 - distance) / 3
            
            obstacles_ahead = self.game_state.get_obstacles_ahead(player_position, move)
            risk_penalty = obstacles_ahead * 0.5
            
            player_scores[move] = base_score + bonus_potential - risk_penalty
        
        if player_scores:
            predicted_player_move = max(player_scores.keys(), key=lambda m: player_scores[m])
        else:
            predicted_player_move = 1
            
        # Calculate player's predicted new position
        player_new_pos = self.game_state._calculate_new_position(
            player_position[0], player_position[1], predicted_player_move)
        
        # Check if AI can block player or compete for bonuses
        ai_moves = self.game_state.get_available_moves(ai_position)
        ai_scores = {}
        
        for move in ai_moves:
            new_pos = self.game_state._calculate_new_position(ai_position[0], ai_position[1], move)
            new_row, new_col = new_pos
            
            # Skip if obstacle
            if self.game_state.grid[new_row, new_col] == 1:
                ai_scores[move] = -10
                continue
            
            # Base score
            base_score = 1
            
            # Bonus collection potential
            bonus_potential = 0
            for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                distance = abs(new_row - bonus_row) + abs(new_col - bonus_col)
                if distance <= 2:
                    bonus_potential += bonus_points * (3 - distance) / 3
            
            # Adversarial bonus: try to reach bonuses before player
            adversarial_bonus = 0
            if new_pos == player_new_pos:  # Same position as predicted player
                adversarial_bonus = 2  # Bonus for blocking/competing
            
            # Risk assessment
            obstacles_ahead = self.game_state.get_obstacles_ahead(ai_position, move)
            risk_penalty = obstacles_ahead * 0.5
            
            # Score difference consideration
            score_difference = self.game_state.get_score_difference()
            if score_difference < 0:  # AI is behind, be more aggressive
                aggressive_bonus = 1
            else:
                aggressive_bonus = 0
            
            ai_scores[move] = base_score + bonus_potential + adversarial_bonus + aggressive_bonus - risk_penalty
        
        # Choose best move
        if ai_scores:
            best_move = max(ai_scores.keys(), key=lambda m: ai_scores[m])
        else:
            best_move = 1
        
        # Determine strategy used
        if best_move in ai_scores and ai_scores[best_move] > 2:
            strategy = "Aggressive Bonus Collection"
        elif self.game_state.can_block_opponent("ai", player_new_pos):
            strategy = "Blocking Opponent"
        else:
            strategy = "Score Maximization"
        
        decision_info = {
            'strategy': 'Adversarial Search',
            'sub_strategy': strategy,
            'predicted_player_move': predicted_player_move,
            'player_predicted_position': player_new_pos,
            'ai_scores': ai_scores,
            'selected_move': best_move,
            'reasoning': f"Predicted player move {predicted_player_move}, strategy: {strategy}"
        }
        
        return best_move, decision_info
    
    def fuzzy_logic(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Fuzzy Logic: Dynamic risk assessment based on game phase, scores, and bonus availability.
        Returns: (best_move, decision_info)
        """
        game_phase = self.game_state.get_game_phase()
        is_ai_ahead = self.game_state.is_ai_ahead()
        score_difference = self.game_state.get_score_difference()
        turns_remaining = self.game_state.ai_turns_remaining
        
        # Determine risk level based on game state
        if game_phase == "early" and score_difference < -2:
            risk_level = "high"
            risk_weight = 0.8  # Favor aggressive moves
        elif game_phase == "mid" and abs(score_difference) <= 2:
            risk_level = "medium"
            risk_weight = 0.5  # Balanced approach
        elif game_phase == "late" and score_difference > 2:
            risk_level = "low"
            risk_weight = 0.2  # Conservative approach
        else:
            risk_level = "medium"
            risk_weight = 0.5
        
        # Evaluate moves with fuzzy logic
        available_moves = self.game_state.get_available_moves(ai_position)
        move_evaluations = {}
        
        for move in available_moves:
            new_pos = self.game_state._calculate_new_position(ai_position[0], ai_position[1], move)
            new_row, new_col = new_pos
            
            # Skip if obstacle at destination
            if self.game_state.grid[new_row, new_col] == 1:
                move_evaluations[move] = {
                    'score': -10,
                    'base_score': 0,
                    'bonus_potential': 0,
                    'risk_adjustment': 0,
                    'phase_bonus': 0
                }
                continue
            
            # Base score for valid move
            base_score = 1
            
            # Bonus collection potential
            bonus_potential = 0
            for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                distance = abs(new_row - bonus_row) + abs(new_col - bonus_col)
                if distance <= 2:
                    bonus_potential += bonus_points * (3 - distance) / 3
            
            # Risk assessment
            obstacles_ahead = self.game_state.get_obstacles_ahead(ai_position, move)
            
            # Risk adjustment based on risk level
            if risk_level == "high":
                # High risk: prioritize bonuses over safety
                risk_adjustment = obstacles_ahead * -0.2  # Less penalty for obstacles
                phase_bonus = bonus_potential * 0.5  # Extra bonus for risk
            elif risk_level == "medium":
                # Medium risk: balanced approach
                risk_adjustment = obstacles_ahead * 0.3
                phase_bonus = 0
            else:
                # Low risk: prioritize safety
                risk_adjustment = obstacles_ahead * 0.5  # More penalty for obstacles
                phase_bonus = -obstacles_ahead * 0.2  # Safety bonus
            
            # Turn pressure: if few turns left, be more aggressive
            turn_pressure = 0
            if turns_remaining <= 5:
                turn_pressure = 0.5  # Extra urgency
            
            # Score pressure: if behind, be more aggressive
            score_pressure = 0
            if score_difference < -3:
                score_pressure = 1.0  # High urgency to catch up
            
            final_score = base_score + bonus_potential + risk_adjustment + phase_bonus + turn_pressure + score_pressure
            
            move_evaluations[move] = {
                'score': final_score,
                'base_score': base_score,
                'bonus_potential': bonus_potential,
                'risk_adjustment': risk_adjustment,
                'phase_bonus': phase_bonus,
                'turn_pressure': turn_pressure,
                'score_pressure': score_pressure
            }
        
        # Choose best move based on fuzzy evaluation
        if move_evaluations:
            best_move = max(move_evaluations.keys(), key=lambda m: move_evaluations[m]['score'])
        else:
            best_move = 1
            
        decision_info = {
            'strategy': 'Fuzzy Logic',
            'game_phase': game_phase,
            'risk_level': risk_level,
            'risk_weight': risk_weight,
            'is_ai_ahead': is_ai_ahead,
            'score_difference': score_difference,
            'turns_remaining': turns_remaining,
            'move_evaluations': move_evaluations,
            'selected_move': best_move,
            'reasoning': f"Phase: {game_phase}, Risk: {risk_level}, Score diff: {score_difference}"
        }
        
        return best_move, decision_info
    
class AIAgent:
    """Main AI agent that combines all strategies for the score-based game."""
    
    def __init__(self, game_state: GameState):
        self.strategies = AIStrategies(game_state)
        self.game_state = game_state
        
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
        else:
            # Default to fuzzy logic
            return self.strategies.fuzzy_logic(ai_pos, player_pos)
