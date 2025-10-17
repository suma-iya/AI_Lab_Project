import random
import numpy as np
from typing import Tuple, List, Dict, Optional
from game_state import GameState

class AIStrategies:
    """Implements the three AI strategies for the score-based adversarial game."""
    
    def __init__(self, game_state: GameState):
        self.game_state = game_state
        self.max_depth = 4  # Limit depth to prevent infinite recursion
        self.cost_grid = None  # Will store calculated costs for each cell
    
    def evaluate_path_to_finish(self, start_position: Tuple[int, int], max_steps: int = 5) -> Dict:
        """
        Evaluate different paths to finish line considering bonus collection vs direct path.
        Returns evaluation of different path strategies.
        """
        current_row, current_col = start_position
        distance_to_finish = current_row - self.game_state.finish_row
        
        if distance_to_finish <= 0:
            return {
                'direct_path_steps': 0,
                'bonus_path_steps': 0,
                'recommended_strategy': 'direct',
                'reasoning': 'Already at finish line'
            }
        
        # Evaluate direct path (straight up)
        direct_path_steps = distance_to_finish
        direct_path_obstacles = 0
        for step in range(1, min(distance_to_finish + 1, max_steps + 1)):
            check_row = max(0, current_row - step)
            if self.game_state.grid[check_row, current_col] == 1:
                direct_path_obstacles += 1
        
        # Evaluate bonus collection path
        bonus_path_steps = distance_to_finish
        bonus_path_obstacles = 0
        bonus_value = 0
        
        # Find nearest valuable bonus
        nearest_bonus = None
        min_bonus_distance = float('inf')
        
        for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
            # Calculate Manhattan distance to bonus
            bonus_distance = abs(current_row - bonus_row) + abs(current_col - bonus_col)
            if bonus_distance < min_bonus_distance and bonus_row <= current_row:  # Only consider bonuses ahead or at same level
                min_bonus_distance = bonus_distance
                nearest_bonus = (bonus_row, bonus_col, bonus_points)
        
        if nearest_bonus:
            bonus_row, bonus_col, bonus_points = nearest_bonus
            # Calculate steps to reach bonus + steps from bonus to finish
            steps_to_bonus = abs(current_row - bonus_row) + abs(current_col - bonus_col)
            steps_from_bonus_to_finish = bonus_row - self.game_state.finish_row
            
            # Check if bonus jump would help
            if bonus_points > 0:
                # Bonus jump moves us forward by bonus_points
                effective_finish_distance = max(0, steps_from_bonus_to_finish - bonus_points)
                bonus_path_steps = steps_to_bonus + effective_finish_distance
                bonus_value = bonus_points
                
                # Check for obstacles in bonus path
                for step in range(1, min(steps_to_bonus + 1, max_steps + 1)):
                    # Simplified obstacle check - would need more complex pathfinding
                    if step <= abs(current_row - bonus_row):
                        check_row = max(0, current_row - step)
                        if self.game_state.grid[check_row, current_col] == 1:
                            bonus_path_obstacles += 1
        
        # Determine recommended strategy
        if direct_path_obstacles == 0 and direct_path_steps <= bonus_path_steps:
            recommended_strategy = 'direct'
            reasoning = f"Direct path is clear and faster ({direct_path_steps} vs {bonus_path_steps} steps)"
        elif bonus_path_steps < direct_path_steps and bonus_value > 0:
            recommended_strategy = 'bonus'
            reasoning = f"Bonus path is faster ({bonus_path_steps} vs {direct_path_steps} steps) and provides {bonus_value} points"
        elif direct_path_obstacles > bonus_path_obstacles:
            recommended_strategy = 'bonus'
            reasoning = f"Bonus path has fewer obstacles ({bonus_path_obstacles} vs {direct_path_obstacles})"
        else:
            recommended_strategy = 'direct'
            reasoning = f"Direct path preferred despite obstacles"
        
        return {
            'direct_path_steps': direct_path_steps,
            'bonus_path_steps': bonus_path_steps,
            'direct_obstacles': direct_path_obstacles,
            'bonus_obstacles': bonus_path_obstacles,
            'bonus_value': bonus_value,
            'recommended_strategy': recommended_strategy,
            'reasoning': reasoning
        }
    
    def evaluate_game_state(self, ai_pos: Tuple[int, int], player_pos: Tuple[int, int], 
                           ai_score: int, player_score: int, depth: int) -> int:
        """
        Heuristic evaluation function for game states.
        Returns a score representing the advantage of the AI player.
        """
        # Base score difference
        score_diff = ai_score - player_score
        
        # Distance to finish line (closer is better for AI)
        ai_distance_to_finish = ai_pos[0] - self.game_state.finish_row
        player_distance_to_finish = player_pos[0] - self.game_state.finish_row
        
        # Bonus for being closer to finish line
        distance_bonus = (player_distance_to_finish - ai_distance_to_finish) * 2
        
        # Bonus for having finished
        finish_bonus = 0
        if ai_distance_to_finish <= 0:
            finish_bonus = 100  # Large bonus for finishing
        if player_distance_to_finish <= 0:
            finish_bonus -= 100  # Large penalty if player finished
        
        # Bonus collection potential
        bonus_potential = 0
        for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
            ai_distance = abs(ai_pos[0] - bonus_row) + abs(ai_pos[1] - bonus_col)
            player_distance = abs(player_pos[0] - bonus_row) + abs(player_pos[1] - bonus_col)
            
            # AI gets bonus if closer to bonus
            if ai_distance < player_distance:
                bonus_potential += bonus_points * 0.5
            elif player_distance < ai_distance:
                bonus_potential -= bonus_points * 0.3
        
        # Obstacle avoidance bonus
        obstacle_penalty = 0
        ai_obstacles_ahead = 0
        for move in [0, 1, 2]:  # Check left, forward, right
            ai_obstacles_ahead += self.game_state.get_obstacles_ahead(ai_pos, move)
        
        player_obstacles_ahead = 0
        for move in [0, 1, 2]:
            player_obstacles_ahead += self.game_state.get_obstacles_ahead(player_pos, move)
        
        obstacle_penalty = (ai_obstacles_ahead - player_obstacles_ahead) * 0.5
        
        # Depth penalty (prefer shorter games)
        depth_penalty = depth * 0.1
        
        total_score = score_diff + distance_bonus + finish_bonus + bonus_potential - obstacle_penalty - depth_penalty
        
        return int(total_score)
    
    def minimax(self, ai_pos: Tuple[int, int], player_pos: Tuple[int, int], 
                ai_score: int, player_score: int, depth: int, is_maximizing: bool, 
                alpha: float = float('-inf'), beta: float = float('inf')) -> int:
        """
        Minimax algorithm with alpha-beta pruning.
        Returns the best score for the current player.
        """
        # Terminal conditions
        if depth >= self.max_depth:
            return self.evaluate_game_state(ai_pos, player_pos, ai_score, player_score, depth)
        
        # Check if game is over
        ai_finished = ai_pos[0] <= self.game_state.finish_row
        player_finished = player_pos[0] <= self.game_state.finish_row
        
        if ai_finished and player_finished:
            # Both finished, return final score difference
            return ai_score - player_score
        elif ai_finished:
            # AI finished first, return high score
            return 1000 + (ai_score - player_score)
        elif player_finished:
            # Player finished first, return low score
            return -1000 + (ai_score - player_score)
        
        if is_maximizing:
            # AI's turn (maximizing player)
            max_eval = float('-inf')
            ai_moves = self.game_state.get_available_moves(ai_pos)
            
            for move in ai_moves:
                new_pos = self.game_state._calculate_new_position(ai_pos[0], ai_pos[1], move)
                new_row, new_col = new_pos
                
                # Skip if obstacle
                if self.game_state.grid[new_row, new_col] == 1:
                    continue
                
                # Calculate new score
                new_ai_score = ai_score + 1
                penalty = self.game_state.apply_penalty_for_moving_towards_finish("ai", move)
                new_ai_score += penalty
                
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
                    new_pos = (jump_row, new_col)
                
                # Recursive call for player's turn
                eval_score = self.minimax(new_pos, player_pos, new_ai_score, player_score, 
                                        depth + 1, False, alpha, beta)
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                
                # Alpha-beta pruning
                if beta <= alpha:
                    break
            
            return max_eval if max_eval != float('-inf') else self.evaluate_game_state(ai_pos, player_pos, ai_score, player_score, depth)
        
        else:
            # Player's turn (minimizing player)
            min_eval = float('inf')
            player_moves = self.game_state.get_available_moves(player_pos)
            
            for move in player_moves:
                new_pos = self.game_state._calculate_new_position(player_pos[0], player_pos[1], move)
                new_row, new_col = new_pos
                
                # Skip if obstacle
                if self.game_state.grid[new_row, new_col] == 1:
                    continue
                
                # Calculate new score
                new_player_score = player_score + 1
                penalty = self.game_state.apply_penalty_for_moving_towards_finish("player", move)
                new_player_score += penalty
                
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
                    new_pos = (jump_row, new_col)
                
                # Recursive call for AI's turn
                eval_score = self.minimax(ai_pos, new_pos, ai_score, new_player_score, 
                                        depth + 1, True, alpha, beta)
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                
                # Alpha-beta pruning
                if beta <= alpha:
                    break
            
            return min_eval if min_eval != float('inf') else self.evaluate_game_state(ai_pos, player_pos, ai_score, player_score, depth)
    
    def find_best_move_minimax(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Find the best move using minimax algorithm.
        Returns: (best_move, decision_info)
        """
        ai_moves = self.game_state.get_available_moves(ai_position)
        best_move = 1  # Default to forward
        best_score = float('-inf')
        move_scores = {}
        
        for move in ai_moves:
            new_pos = self.game_state._calculate_new_position(ai_position[0], ai_position[1], move)
            new_row, new_col = new_pos
            
            # Skip if obstacle
            if self.game_state.grid[new_row, new_col] == 1:
                move_scores[move] = float('-inf')
                continue
            
            # Calculate new score for this move
            new_ai_score = self.game_state.ai_score + 1
            penalty = self.game_state.apply_penalty_for_moving_towards_finish("ai", move)
            new_ai_score += penalty
            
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
                new_pos = (jump_row, new_col)
            
            # Use minimax to evaluate this move
            score = self.minimax(new_pos, player_position, new_ai_score, self.game_state.player_score, 
                               0, False)  # False because next turn is player's
            
            move_scores[move] = score
            
            if score > best_score:
                best_score = score
                best_move = move
        
        # Calculate maximum possible score
        max_possible_score = max(move_scores.values()) if move_scores else 0
        
        decision_info = {
            'strategy': 'Minimax Adversarial Search',
            'best_score': best_score,
            'max_possible_score': max_possible_score,
            'move_scores': move_scores,
            'selected_move': best_move,
            'reasoning': f"Minimax evaluation: best score {best_score:.2f}, max possible {max_possible_score:.2f}"
        }
        
        return best_move, decision_info
    
    def calculate_cell_costs(self) -> np.ndarray:
        """
        Calculate cost for each cell in the grid based on obstacles, bonuses, and distance to finish.
        Lower cost means better cell for movement.
        """
        
        height, width = self.game_state.height, self.game_state.width
        cost_grid = np.zeros((height, width), dtype=float)
        
        for row in range(height):
            for col in range(width):
                # Base cost for each cell
                base_cost = 1.0
                
                # Obstacle penalty (very high cost)
                if self.game_state.grid[row, col] == 1:
                    cost_grid[row, col] = 1000.0  # Very high cost for obstacles
                    continue
                
                # Distance to finish line (closer is better)
                distance_to_finish = row - self.game_state.finish_row
                distance_cost = distance_to_finish * 0.5
                
                # Bonus cell reward (negative cost = good)
                bonus_reward = 0.0
                for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                    if (row, col) == (bonus_row, bonus_col):
                        bonus_reward = -bonus_points * 2.0  # Negative cost for bonuses
                        break
                
                # Obstacle density around this cell
                obstacle_density = 0.0
                for dr in [-1, 0, 1]:
                    for dc in [-1, 0, 1]:
                        if dr == 0 and dc == 0:
                            continue
                        check_row, check_col = row + dr, col + dc
                        if (0 <= check_row < height and 0 <= check_col < width and 
                            self.game_state.grid[check_row, check_col] == 1):
                            obstacle_density += 0.5
                
                # Dead end detection - check if cell has limited escape routes
                escape_routes = 0
                for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:  # Up, down, left, right
                    check_row, check_col = row + dr, col + dc
                    if (0 <= check_row < height and 0 <= check_col < width and 
                        self.game_state.grid[check_row, check_col] != 1):
                        escape_routes += 1
                
                # Penalty for cells with few escape routes (potential dead ends)
                dead_end_penalty = 0.0
                if escape_routes <= 1:
                    dead_end_penalty = 5.0  # High penalty for dead ends
                elif escape_routes == 2:
                    dead_end_penalty = 1.0  # Medium penalty for limited options
                
                # Calculate final cost
                cost_grid[row, col] = base_cost + distance_cost + bonus_reward + obstacle_density + dead_end_penalty
        
        return cost_grid
    
    def find_all_paths_to_finish(self, start_pos: Tuple[int, int], max_depth: int = 10) -> List[Dict]:
        """
        Find all possible paths from start position to finish line.
        Returns list of path dictionaries with cost and path information.
        """
        height, width = self.game_state.height, self.game_state.width
        start_row, start_col = start_pos
        
        # Calculate costs if not already done
        if self.cost_grid is None:
            self.cost_grid = self.calculate_cell_costs()
        
        def get_neighbors(pos):
            row, col = pos
            neighbors = []
            for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:  # Up, down, left, right
                new_row, new_col = row + dr, col + dc
                if (0 <= new_row < height and 0 <= new_col < width and 
                    self.game_state.grid[new_row, new_col] != 1):
                    neighbors.append((new_row, new_col))
            return neighbors
        
        def calculate_path_value(path):
            """Calculate the total value of a path (higher is better)"""
            if not path:
                return 0
            
            total_value = 0
            for pos in path:
                row, col = pos
                if self.cost_grid is not None:
                    # Convert cost to value (negative cost = positive value)
                    cell_value = -self.cost_grid[row, col]
                else:
                    cell_value = 1.0
                
                # Bonus for reaching finish line
                if row <= self.game_state.finish_row:
                    cell_value += 10.0
                
                # Bonus for collecting bonuses
                for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                    if (row, col) == (bonus_row, bonus_col):
                        cell_value += bonus_points * 3.0
                        break
                
                total_value += cell_value
            
            return total_value
        
        # BFS to find all paths
        all_paths = []
        queue = [(start_pos, [start_pos], 0)]  # (position, path, depth)
        visited = set()
        
        while queue:
            current_pos, path, depth = queue.pop(0)
            
            # Skip if too deep or already visited this position in this path
            if depth > max_depth or current_pos in visited:
                continue
            
            current_row, current_col = current_pos
            
            # Check if reached finish line
            if current_row <= self.game_state.finish_row:
                path_value = calculate_path_value(path)
                all_paths.append({
                    'path': path,
                    'value': path_value,
                    'length': len(path),
                    'finish_position': current_pos
                })
                continue
            
            # Add to visited for this path
            visited.add(current_pos)
            
            # Explore neighbors
            for neighbor in get_neighbors(current_pos):
                if neighbor not in path:  # Avoid cycles
                    new_path = path + [neighbor]
                    queue.append((neighbor, new_path, depth + 1))
        
        return all_paths
    
    def find_optimal_path_to_finish(self, start_pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """
        Find the optimal path from start position to finish line by considering all possible paths.
        Returns the path with maximum value.
        """
        all_paths = self.find_all_paths_to_finish(start_pos)
        
        if not all_paths:
            # If no paths found, return direct path
            direct_path = []
            current_row, current_col = start_pos
            while current_row > self.game_state.finish_row:
                direct_path.append((current_row, current_col))
                current_row -= 1
            direct_path.append((self.game_state.finish_row, current_col))
            return direct_path
        
        # Find path with maximum value
        best_path = max(all_paths, key=lambda p: p['value'])
        return best_path['path']
    
    def get_next_move_from_path(self, current_pos: Tuple[int, int], path: List[Tuple[int, int]]) -> int:
        """
        Get the next move (0=left, 1=forward, 2=right, 3=back) based on the optimal path.
        """
        if len(path) < 2:
            return 1  # Default to forward
        
        current_row, current_col = current_pos
        next_row, next_col = path[1] if len(path) > 1 else path[0]
        
        # Determine move direction
        if next_row < current_row:  # Moving up (forward)
            return 1
        elif next_row > current_row:  # Moving down (back)
            return 3
        elif next_col < current_col:  # Moving left
            return 0
        elif next_col > current_col:  # Moving right
            return 2
        else:
            return 1  # Default to forward
    
    def minimax_with_pathfinding(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Minimax algorithm that considers all possible paths to finish line using pathfinding.
        Returns: (best_move, decision_info)
        """
        # Find all possible paths to finish line
        all_paths = self.find_all_paths_to_finish(ai_position)
        
        # Calculate optimal path to finish line
        optimal_path = self.find_optimal_path_to_finish(ai_position)
        
        # Get next move from optimal path
        next_move = self.get_next_move_from_path(ai_position, optimal_path)
        
        # Calculate costs for all possible moves
        ai_moves = self.game_state.get_available_moves(ai_position)
        move_evaluations = {}
        
        for move in ai_moves:
            new_pos = self.game_state._calculate_new_position(ai_position[0], ai_position[1], move)
            new_row, new_col = new_pos
            
            # Skip if obstacle
            if self.game_state.grid[new_row, new_col] == 1:
                move_evaluations[move] = {
                    'score': float('-inf'),
                    'path_cost': float('inf'),
                    'distance_to_finish': float('inf'),
                    'bonus_potential': 0,
                    'is_optimal_path': False,
                    'path_value': 0,
                    'available_paths': 0
                }
                continue
            
            # Calculate path cost
            if self.cost_grid is not None:
                path_cost = self.cost_grid[new_row, new_col]
            else:
                path_cost = 1.0
            
            # Distance to finish
            distance_to_finish = new_row - self.game_state.finish_row
            
            # Bonus potential
            bonus_potential = 0
            for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                if (new_row, new_col) == (bonus_row, bonus_col):
                    bonus_potential = bonus_points
                    break
            
            # Check if this move is part of optimal path
            is_optimal_path = (new_row, new_col) in optimal_path
            
            # Calculate paths from this new position
            paths_from_new_pos = self.find_all_paths_to_finish(new_pos)
            max_path_value = max([p['value'] for p in paths_from_new_pos]) if paths_from_new_pos else 0
            available_paths_count = len(paths_from_new_pos)
            
            # Calculate score with path value consideration
            score = -path_cost - distance_to_finish * 0.5 + bonus_potential * 2.0
            if is_optimal_path:
                score += 5.0  # Bonus for following optimal path
            
            # Add path value bonus (higher value paths are better)
            score += max_path_value * 0.1
            
            # Penalty for positions with no available paths (dead ends)
            if available_paths_count == 0:
                score -= 10.0
            
            move_evaluations[move] = {
                'score': score,
                'path_cost': path_cost,
                'distance_to_finish': distance_to_finish,
                'bonus_potential': bonus_potential,
                'is_optimal_path': is_optimal_path,
                'path_value': max_path_value,
                'available_paths': available_paths_count
            }
        
        # Choose best move (prioritize moves with higher path values and avoid dead ends)
        if move_evaluations:
            # Filter out moves with no available paths (dead ends)
            valid_moves = {k: v for k, v in move_evaluations.items() if v['available_paths'] > 0}
            
            if valid_moves:
                best_move = max(valid_moves.keys(), key=lambda m: valid_moves[m]['score'])
            else:
                # If all moves lead to dead ends, choose the one with highest score anyway
                best_move = max(move_evaluations.keys(), key=lambda m: move_evaluations[m]['score'])
        else:
            best_move = next_move
        
        # Calculate maximum possible score using minimax
        max_possible_score = self.minimax(ai_position, player_position, 
                                        self.game_state.ai_score, self.game_state.player_score, 
                                        0, True)
        
        decision_info = {
            'strategy': 'Minimax with Pathfinding',
            'optimal_path': optimal_path,
            'all_paths_count': len(all_paths),
            'next_move_from_path': next_move,
            'selected_move': best_move,
            'move_evaluations': move_evaluations,
            'max_possible_score': max_possible_score,
            'reasoning': f"Found {len(all_paths)} paths, optimal path has {len(optimal_path)} steps, avoiding dead ends"
        }
        
        return best_move, decision_info
        
    def heuristic_search(self, ai_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Heuristic Search: Line-following robot behavior prioritizing forward movement to finish line.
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
                    'risk_penalty': 10,
                    'penalty_cost': 0,
                    'finish_line_priority': 0
                }
                continue
            
            # Base score for valid move
            base_score = 1
            
            # Line-following robot behavior: prioritize forward movement
            finish_line_priority = 0
            current_distance_to_finish = ai_position[0] - self.game_state.finish_row
            new_distance_to_finish = new_row - self.game_state.finish_row
            
            # Get recommended path to finish line
            recommended_move = self.game_state.get_shortest_path_to_finish(ai_position)
            
            if move == 1:  # Forward move
                # High priority for forward moves (line-following behavior)
                finish_line_priority = 3.0
                # Extra bonus if this gets us closer to finish line
                if new_distance_to_finish < current_distance_to_finish:
                    finish_line_priority += 2.0
                # Extra bonus if this is the recommended path
                if move == recommended_move:
                    finish_line_priority += 1.0
            elif move == 0 or move == 2:  # Left or Right moves
                # Lower priority for side moves unless they help avoid obstacles
                finish_line_priority = 0.5
                # Bonus if this is the recommended path to avoid obstacles
                if move == recommended_move:
                    finish_line_priority += 1.5
            else:  # Back move
                # Strong penalty for back moves (opposite of line-following)
                finish_line_priority = -2.0
                # But if opponent has finished and we're moving away from finish, it's acceptable
                if self.game_state.has_player_finished("player"):
                    finish_line_priority = -0.5  # Less penalty for avoiding penalty zone
                # Only acceptable if it's the recommended path (last resort)
                if move == recommended_move:
                    finish_line_priority = -0.5
            
            # Check for penalty if opponent has finished
            penalty_cost = self.game_state.apply_penalty_for_moving_towards_finish("ai", move)
            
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
            
            # Calculate final score with line-following priority
            score = base_score + bonus_potential - risk_penalty + penalty_cost + finish_line_priority
            
            scores[move] = {
                'score': score,
                'base_score': base_score,
                'bonus_potential': bonus_potential,
                'obstacles_ahead': obstacles_ahead,
                'risk_penalty': risk_penalty,
                'penalty_cost': penalty_cost,
                'finish_line_priority': finish_line_priority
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
        Adversarial Search: Evaluate multiple paths to find fastest route to finish line, considering bonus collection vs direct path.
        Returns: (best_move, decision_info)
        """
        # First, evaluate the best path to finish line
        path_evaluation = self.evaluate_path_to_finish(ai_position)
        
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
        
        # Evaluate AI moves with path-based scoring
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
            
            # Path-based scoring based on evaluation
            path_score = 0
            if path_evaluation['recommended_strategy'] == 'direct':
                # Prioritize forward moves for direct path
                if move == 1:  # Forward
                    path_score = 4.0
                elif move == 0 or move == 2:  # Side moves
                    path_score = 0.5
                else:  # Back move
                    path_score = -1.0
            else:  # bonus strategy
                # Look for moves that help reach nearest bonus
                nearest_bonus = None
                min_bonus_distance = float('inf')
                
                for bonus_row, bonus_col, bonus_points in self.game_state.get_available_bonuses():
                    bonus_distance = abs(ai_position[0] - bonus_row) + abs(ai_position[1] - bonus_col)
                    if bonus_distance < min_bonus_distance and bonus_row <= ai_position[0]:
                        min_bonus_distance = bonus_distance
                        nearest_bonus = (bonus_row, bonus_col, bonus_points)
                
                if nearest_bonus:
                    bonus_row, bonus_col, bonus_points = nearest_bonus
                    # Calculate if this move gets us closer to bonus
                    current_distance_to_bonus = abs(ai_position[0] - bonus_row) + abs(ai_position[1] - bonus_col)
                    new_distance_to_bonus = abs(new_row - bonus_row) + abs(new_col - bonus_col)
                    
                    if new_distance_to_bonus < current_distance_to_bonus:
                        path_score = 3.0  # High score for moving toward bonus
                    elif move == 1:  # Forward move still good
                        path_score = 2.0
                    else:
                        path_score = 0.5
                else:
                    # No bonus found, use direct path logic
                    if move == 1:
                        path_score = 3.0
                    else:
                        path_score = 0.5
            
            # Check for penalty if opponent has finished
            penalty_cost = self.game_state.apply_penalty_for_moving_towards_finish("ai", move)
            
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
            
            ai_scores[move] = base_score + bonus_potential + adversarial_bonus + aggressive_bonus - risk_penalty + penalty_cost + path_score
        
        # Choose best move
        if ai_scores:
            best_move = max(ai_scores.keys(), key=lambda m: ai_scores[m])
        else:
            best_move = 1
        
        # Determine strategy used
        if best_move in ai_scores and ai_scores[best_move] > 2:
            if path_evaluation['recommended_strategy'] == 'bonus':
                strategy = "Bonus Collection Path"
            else:
                strategy = "Direct Path to Finish"
        elif self.game_state.can_block_opponent("ai", player_new_pos):
            strategy = "Blocking Opponent"
        else:
            strategy = "Path Optimization"
        
        decision_info = {
            'strategy': 'Adversarial Search',
            'sub_strategy': strategy,
            'path_evaluation': path_evaluation,
            'predicted_player_move': predicted_player_move,
            'player_predicted_position': player_new_pos,
            'ai_scores': ai_scores,
            'selected_move': best_move,
            'reasoning': f"Path: {path_evaluation['recommended_strategy']} - {path_evaluation['reasoning']}"
        }
        
        return best_move, decision_info
    
    def fuzzy_logic(self, ai_position: Tuple[int, int], player_position: Tuple[int, int]) -> Tuple[int, Dict]:
        """
        Fuzzy Logic: Line-following robot with dynamic risk assessment - prioritize finish line with smart obstacle avoidance.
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
                    'phase_bonus': 0,
                    'penalty_cost': 0
                }
                continue
            
            # Base score for valid move
            base_score = 1
            
            # Line-following robot behavior: prioritize forward movement
            finish_line_priority = 0
            current_distance_to_finish = ai_position[0] - self.game_state.finish_row
            new_distance_to_finish = new_row - self.game_state.finish_row
            
            if move == 1:  # Forward move
                # High priority for forward moves (line-following behavior)
                finish_line_priority = 3.0
                # Extra bonus if this gets us closer to finish line
                if new_distance_to_finish < current_distance_to_finish:
                    finish_line_priority += 2.0
            elif move == 0 or move == 2:  # Left or Right moves
                # Lower priority for side moves unless they help avoid obstacles
                finish_line_priority = 0.5
            else:  # Back move
                # Strong penalty for back moves (opposite of line-following)
                finish_line_priority = -2.0
                # But if opponent has finished and we're moving away from finish, it's acceptable
                if self.game_state.has_player_finished("player"):
                    finish_line_priority = -0.5  # Less penalty for avoiding penalty zone
            
            # Check for penalty if opponent has finished
            penalty_cost = self.game_state.apply_penalty_for_moving_towards_finish("ai", move)
            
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
            
            final_score = base_score + bonus_potential + risk_adjustment + phase_bonus + turn_pressure + score_pressure + penalty_cost + finish_line_priority
            
            move_evaluations[move] = {
                'score': final_score,
                'base_score': base_score,
                'bonus_potential': bonus_potential,
                'risk_adjustment': risk_adjustment,
                'phase_bonus': phase_bonus,
                'turn_pressure': turn_pressure,
                'score_pressure': score_pressure,
                'penalty_cost': penalty_cost,
                'finish_line_priority': finish_line_priority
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
        elif strategy == "minimax":
            return self.strategies.find_best_move_minimax(ai_pos, player_pos)
        elif strategy == "pathfinding":
            return self.strategies.minimax_with_pathfinding(ai_pos, player_pos)
        else:
            # Default to fuzzy logic
            return self.strategies.fuzzy_logic(ai_pos, player_pos)
