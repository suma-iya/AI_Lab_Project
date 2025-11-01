import random
import numpy as np
from typing import Tuple, List, Dict, Optional
import copy # For the clone method

class GameState:
    """Manages the score-based, adversarial grid game state."""
    
    def __init__(self, height: int = 20, width: int = 20, max_turns: int = 1000000000):
        self.height = height
        self.width = width
        self.max_turns = max_turns
        
        # Initialize positions (bottom of grid)
        self.player_pos = (height - 1, width // 2 - 1)
        self.ai_pos = (height - 1, width // 2 + 1)
        
        # Generate grid with obstacles and bonus cells
        self.grid = self._generate_grid()
        self.bonus_cells, self.obstacle_cells = self._place_features()
        self.collected_bonuses: List[Tuple[int, int]] = []
        
        # Dynamic obstacles
        self.dynamic_obstacles: List[Tuple[int, int]] = []
        self.dynamic_obstacle_chance = 0.1 # 10% chance per turn
        
        # Score tracking
        self.player_score = 0
        self.ai_score = 0
        self.player_turns_remaining = max_turns
        self.ai_turns_remaining = max_turns
        self.player_moves_taken = 0
        self.ai_moves_taken = 0
        self.player_finished_at_moves: Optional[int] = None
        self.ai_finished_at_moves: Optional[int] = None
        
        # Game state
        self.turn_counter = 0
        self.current_player = "human"
        self.game_over = False
        self.winner = None
        self.finish_row = 0  # Top row
        
        # Ensure start positions are clear
        self.grid[self.player_pos[0], self.player_pos[1]] = 0
        self.grid[self.ai_pos[0], self.ai_pos[1]] = 0
        
    def _generate_grid(self, obstacle_density: float = 0.2) -> np.ndarray:
        """Generates the grid with a clear path near the start/finish."""
        grid = np.zeros((self.height, self.width))
        
        for r in range(1, self.height - 1): # Skip first and last row
            for c in range(self.width):
                # Avoid creating obstacles in the middle start/finish lanes
                if c > self.width * 0.25 and c < self.width * 0.75:
                    if random.random() < obstacle_density * 0.5: # Reduced chance
                        grid[r, c] = 1
                else:
                    if random.random() < obstacle_density:
                        grid[r, c] = 1
        return grid

    def _place_features(self, num_bonuses: int = 15, num_obstacles: int = 10) -> Tuple[List[Tuple[int, int, int]], List[Tuple[int, int]]]:
        """Places bonus cells and obstacles on the grid."""
        bonus_cells = []
        obstacle_cells = []
        
        # Bonuses
        for _ in range(num_bonuses):
            r = random.randint(1, self.height - 2) # Not on start/finish
            c = random.randint(0, self.width - 1)
            if self.grid[r, c] == 0:
                points = random.choice([2, 3, 5])
                bonus_cells.append((r, c, points))
        
        # Obstacles (from grid generation)
        for r in range(self.height):
            for c in range(self.width):
                if self.grid[r, c] == 1:
                    obstacle_cells.append((r, c))
                    
        return bonus_cells, obstacle_cells

    def _is_valid_pos(self, row: int, col: int) -> bool:
        """Check if a position is within the grid boundaries."""
        return 0 <= row < self.height and 0 <= col < self.width

    def _calculate_new_position(self, row: int, col: int, move: int) -> Tuple[int, int]:
        """Calculate new position based on move (0:L, 1:F, 2:R, 3:B)."""
        if move == 0:   # Left
            col -= 1
        elif move == 1: # Forward
            row -= 1
        elif move == 2: # Right
            col += 1
        elif move == 3: # Back
            row += 1
        
        # Clamp to grid boundaries
        row = max(0, min(row, self.height - 1))
        col = max(0, min(col, self.width - 1))
        
        return row, col

    def _move_player(self, position: Tuple[int, int], move: int, player_type: str) -> Tuple[Tuple[int, int], int, str]:
        """
        Calculates the result of a move for a player.
        Returns: (new_position, score_change, outcome)
        """
        row, col = position
        new_row, new_col = self._calculate_new_position(row, col, move)
        
        score_change = 0
        outcome = "move"

        # 1. Check for static obstacles
        if self.grid[new_row, new_col] == 1:
            score_change = -2
            outcome = "obstacle"
            new_row = min(new_row + 2, self.height - 1) # Pushed back
            return (new_row, new_col), score_change, outcome

        # 2. Check for dynamic obstacles
        if (new_row, new_col) in self.dynamic_obstacles:
            score_change = -5
            outcome = "dynamic_obstacle"
            new_row = min(new_row + 3, self.height - 1) # Pushed back hard
            return (new_row, new_col), score_change, outcome
        
        # 3. Check for opponent
        opponent_pos = self.ai_pos if player_type == "human" else self.player_pos
        if (new_row, new_col) == opponent_pos:
            outcome = "blocked_player"
            return position, 0, outcome # Move fails, no score change

        # 4. Check for bonus cells
        for i, (bonus_row, bonus_col, bonus_points) in enumerate(self.bonus_cells):
            if (new_row, new_col) == (bonus_row, bonus_col) and (new_row, new_col) not in self.collected_bonuses:
                score_change = bonus_points
                outcome = f"bonus_{bonus_points}"
                # Jump forward
                new_row = max(0, new_row - bonus_points) 
                
                # Mark as collected *only if* this is a real move
                if player_type: # player_type is "" for simulations
                    self.collected_bonuses.append((bonus_row, bonus_col))
                break # Can only collect one bonus
        
        # 5. Standard move
        if outcome == "move":
            score_change = 1
            
        return (new_row, new_col), score_change, outcome

    def move_player(self, move: int) -> Dict:
        """Move the human player and update state."""
        if self.game_over or self.current_player != "human":
            return {"outcome": "wrong_turn"}
            
        new_pos, score_change, outcome = self._move_player(self.player_pos, move, "human")
        
        self.player_pos = new_pos
        self.player_score += score_change
        self.player_moves_taken += 1
        
        self.check_game_over()
        return {"outcome": outcome, "score_change": score_change}

    def move_ai(self, move: int) -> Dict:
        """Move the AI player and update state."""
        if self.game_over or self.current_player != "ai":
            return {"outcome": "wrong_turn"}
            
        new_pos, score_change, outcome = self._move_player(self.ai_pos, move, "ai")
        
        self.ai_pos = new_pos
        self.ai_score += score_change
        self.ai_moves_taken += 1
        
        self.check_game_over()
        return {"outcome": outcome, "score_change": score_change}

    def check_game_over(self):
        """Check if the game has ended."""
        player_finished = self.player_pos[0] == self.finish_row
        ai_finished = self.ai_pos[0] == self.finish_row
        
        if player_finished and self.player_finished_at_moves is None:
            self.player_finished_at_moves = self.player_moves_taken
        
        if ai_finished and self.ai_finished_at_moves is None:
            self.ai_finished_at_moves = self.ai_moves_taken
            
        # Game ends if BOTH players have finished
        if self.player_finished_at_moves is not None and self.ai_finished_at_moves is not None:
            self.game_over = True
            
            # Determine winner
            if self.player_score > self.ai_score:
                self.winner = "Human"
            elif self.ai_score > self.player_score:
                self.winner = "AI"
            else:
                # Tie-breaker: fewer moves
                if self.player_moves_taken < self.ai_moves_taken:
                    self.winner = "Human"
                elif self.ai_moves_taken < self.player_moves_taken:
                    self.winner = "AI"
                else:
                    self.winner = "Tie"

    def spawn_dynamic_obstacles(self):
        """Randomly spawn a dynamic obstacle."""
        if random.random() < self.dynamic_obstacle_chance:
            # Spawn near the middle of the board, not too close to start/finish
            row = random.randint(self.height // 4, (self.height // 4) * 3)
            col = random.randint(self.width // 4, (self.width // 4) * 3)
            
            if self.grid[row, col] == 0 and (row, col) != self.player_pos and (row, col) != self.ai_pos:
                self.dynamic_obstacles.append((row, col))
                # Limit to 5 dynamic obstacles
                if len(self.dynamic_obstacles) > 5:
                    self.dynamic_obstacles.pop(0)

    def get_available_bonuses(self) -> List[Tuple[int, int, int]]:
        """Get list of bonuses not yet collected."""
        return [b for b in self.bonus_cells if (b[0], b.get('1')) not in self.collected_bonuses]

    def get_obstacles_ahead(self, position: Tuple[int, int], move: int) -> int:
        """Check for obstacles in the path of a given move."""
        row, col = position
        new_row, new_col = self._calculate_new_position(row, col, move)
        
        obstacles = 0
        if not self._is_valid_pos(new_row, new_col):
            return 1 # Wall is an obstacle
            
        if self.grid[new_row, new_col] == 1:
            obstacles += 1
        if (new_row, new_col) in self.dynamic_obstacles:
            obstacles += 1
            
        return obstacles

    def switch_turn(self):
        """Switch to the other player's turn."""
        if self.game_over:
            return
            
        if self.current_player == "human":
            self.current_player = "ai"
        else:
            self.current_player = "human"
            self.turn_counter += 1
            # Spawn obstacles at the start of the human's turn
            self.spawn_dynamic_obstacles()
            
    # --- ADDED FUNCTIONS ---
    
    def get_valid_moves(self, position: Tuple[int, int]) -> List[int]:
        """
        ADDED: Gets valid moves (0:L, 1:F, 2:R, 3:B) from a position.
        This is a simple version; minimax will explore outcomes.
        """
        row, col = position
        moves = []
        for move in [0, 1, 2, 3]:
            new_row, new_col = self._calculate_new_position(row, col, move)
            if (new_row, new_col) != (row, col): # If move is possible
                moves.append(move)
        
        # Ensure at least one move is available, even if it's "Back"
        if not moves:
            return [3] 
        return moves

    def clone(self) -> 'GameState':
        """
        ADDED: Creates a deep copy of the game state for simulation.
        This is CRITICAL for Minimax.
        """
        # Use deepcopy to ensure all mutable objects (lists, numpy arrays) are copied
        return copy.deepcopy(self)