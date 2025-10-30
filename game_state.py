import random
import numpy as np
from typing import Tuple, List, Dict, Optional

class GameState:
    """Manages the score-based, adversarial grid game state."""
    
    def __init__(self, height: int = 20, width: int = 20, max_turns: int = 1000000000):
        self.height = height
        self.width = width
        self.max_turns = max_turns
        
        # Initialize positions (bottom of grid)
        self.player_pos = (height - 1, width // 2 - 1)  # Left of center
        self.ai_pos = (height - 1, width // 2 + 1)      # Right of center
        
        # Generate grid with obstacles and bonus cells
        self.grid = self._generate_grid()
        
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
        self.current_player = "human"  # "human" or "ai"
        self.game_over = False
        self.winner = None
        self.finish_row = 0  # Top row
        
        # Bonus cells tracking
        self.bonus_cells = self._generate_bonus_cells()
        self.collected_bonuses = set()  # Track which bonuses have been collected
        
        # Dynamic obstacles
        self.dynamic_obstacles = []
        self.obstacle_spawn_turns = [5, 10, 15, 20]  # Turns when new obstacles appear
        
    def _generate_grid(self) -> np.ndarray:
        """Generate the game grid with obstacles."""
        grid = np.zeros((self.height, self.width), dtype=int)
        
        # Add some initial obstacles (1 = obstacle, 0 = clear)
        obstacle_density = 0.2
        for row in range(self.height):
            for col in range(self.width):
                if random.random() < obstacle_density:
                    grid[row, col] = 1
                    
        # Ensure starting positions are clear
        grid[self.player_pos] = 0
        grid[self.ai_pos] = 0
        
        return grid
    
    def _generate_bonus_cells(self) -> List[Tuple[int, int, int]]:
        """Generate bonus cells with their point values."""
        bonus_cells = []
        num_bonuses = min(8, self.height * self.width // 4)
        
        for _ in range(num_bonuses):
            while True:
                row = random.randint(0, self.height - 1)
                col = random.randint(0, self.width - 1)
                # Don't place bonuses on starting positions or obstacles
                if (row, col) not in [self.player_pos, self.ai_pos] and self.grid[row, col] == 0:
                    point_value = random.choice([2, 3, 5])  # Different bonus values
                    bonus_cells.append((row, col, point_value))
                    break
        
        return bonus_cells
    
    def get_available_moves(self, position: Tuple[int, int]) -> List[int]:
        """Get available moves for a position (0=left, 1=forward, 2=right, 3=back)."""
        row, col = position
        moves = []
        
        # Left move
        if col > 0:
            moves.append(0)
        # Forward move (up one row)
        if row > 0:
            moves.append(1)
        # Right move
        if col < self.width - 1:
            moves.append(2)
        # Back move (down one row)
        if row < self.height - 1:
            moves.append(3)
            
        return moves
    
    def move_player(self, move: int) -> Dict:
        """Move player and return move result information."""
        if self.game_over or self.current_player != "human":
            return {"success": False, "reason": "Not player's turn or game over"}
            
        # Infinite moves: ignore turn depletion
            
        row, col = self.player_pos
        new_pos = self._calculate_new_position(row, col, move)
        new_row, new_col = new_pos
        
        # Consume turn and count move
        # Do not decrement turns for infinite moves
        self.player_moves_taken += 1

        # Check for obstacles at the destination
        if self.grid[new_row, new_col] == 1:
            # Hit obstacle: -2 points and push back 2 rows (downwards), cannot go below bottom
            self.player_score -= 2
            pushed_row = min(self.height - 1, new_row + 2)
            self.player_pos = (pushed_row, new_col)
            # Check finish (unlikely when pushed back) and game end
            self._check_finish("player")
            self._check_game_end()
            return {
                "success": True,
                "hit_obstacle": True,
                "score_change": -2,
                "new_position": self.player_pos,
                "new_score": self.player_score
            }
            
        # Valid move: +1 point
        self.player_score += 1
        self.player_pos = new_pos
        
        # Apply penalty if opponent has finished and we're moving towards finish
        penalty = self.apply_penalty_for_moving_towards_finish("player", move)
        self.player_score += penalty
        
        # Check for bonus collection
        bonus_points = self._check_bonus_collection(new_pos, "player")
        if bonus_points > 0:
            self.player_score += bonus_points
            # Bonus jump: move forward (up) by bonus value, clamped to finish row
            pr, pc = self.player_pos
            jump_row = max(self.finish_row, pr - bonus_points)
            self.player_pos = (jump_row, pc)
        
        # Check for game end conditions
        self._check_finish("player")
        self._check_game_end()
        
        return {
            "success": True,
            "hit_obstacle": False,
            "score_change": 1 + bonus_points + penalty,
            "new_position": new_pos,
            "new_score": self.player_score,
            "bonus_collected": bonus_points,
            "penalty_applied": penalty
        }
    
    def move_ai(self, move: int) -> Dict:
        """Move AI and return move result information."""
        if self.game_over or self.current_player != "ai":
            return {"success": False, "reason": "Not AI's turn or game over"}
            
        # Infinite moves: ignore turn depletion
            
        row, col = self.ai_pos
        new_pos = self._calculate_new_position(row, col, move)
        new_row, new_col = new_pos
        
        # Consume turn and count move
        # Do not decrement turns for infinite moves
        self.ai_moves_taken += 1

        # Check for obstacles at the destination
        if self.grid[new_row, new_col] == 1:
            # Hit obstacle: -2 points and push back 2 rows (downwards)
            self.ai_score -= 2
            pushed_row = min(self.height - 1, new_row + 2)
            self.ai_pos = (pushed_row, new_col)
            self._check_finish("ai")
            self._check_game_end()
            return {
                "success": True,
                "hit_obstacle": True,
                "score_change": -2,
                "new_position": self.ai_pos,
                "new_score": self.ai_score
            }
            
        # Valid move: +1 point
        self.ai_score += 1
        self.ai_pos = new_pos
        
        # Apply penalty if opponent has finished and we're moving towards finish
        penalty = self.apply_penalty_for_moving_towards_finish("ai", move)
        self.ai_score += penalty
        
        # Check for bonus collection
        bonus_points = self._check_bonus_collection(new_pos, "ai")
        if bonus_points > 0:
            self.ai_score += bonus_points
            # Bonus jump forward by bonus value
            ar, ac = self.ai_pos
            jump_row = max(self.finish_row, ar - bonus_points)
            self.ai_pos = (jump_row, ac)
        
        # Check for game end conditions
        self._check_finish("ai")
        self._check_game_end()
        
        return {
            "success": True,
            "hit_obstacle": False,
            "score_change": 1 + bonus_points + penalty,
            "new_position": new_pos,
            "new_score": self.ai_score,
            "bonus_collected": bonus_points,
            "penalty_applied": penalty
        }
    
    def _calculate_new_position(self, row: int, col: int, move: int) -> Tuple[int, int]:
        """Calculate new position based on move."""
        if move == 0:  # Left
            new_col = max(0, col - 1)
            new_row = row
        elif move == 1:  # Forward
            new_col = col
            new_row = max(0, row - 1)
        elif move == 2:  # Right
            new_col = min(self.width - 1, col + 1)
            new_row = row
        else:  # Back (move == 3)
            new_col = col
            new_row = min(self.height - 1, row + 1)
        
        return (new_row, new_col)
    
    def _check_bonus_collection(self, position: Tuple[int, int], player: str) -> int:
        """Check if player collected a bonus and return points."""
        row, col = position
        for i, (bonus_row, bonus_col, points) in enumerate(self.bonus_cells):
            if (row, col) == (bonus_row, bonus_col) and i not in self.collected_bonuses:
                self.collected_bonuses.add(i)
                return points
        return 0
    
    def _check_game_end(self):
        """Check if game should end and determine winner with tie-breaker."""
        both_out_of_turns = False  # Infinite moves disable turn-based ending
        player_finished = self.player_finished_at_moves is not None
        ai_finished = self.ai_finished_at_moves is not None
        both_finished = player_finished and ai_finished

        # End immediately if both have finished (original rule)
        if both_out_of_turns or both_finished:
            self.game_over = True
            self.winner = self._compute_winner()
            return

        # New rule: if at least one player has finished, end after the current round completes
        # A round is complete when both players have taken the same number of moves
        at_least_one_finished = player_finished or ai_finished
        if at_least_one_finished and (self.player_moves_taken == self.ai_moves_taken):
            self.game_over = True
            self.winner = self._compute_winner()

    def _check_finish(self, who: str):
        """Record finish if a player reaches the finish row."""
        if who == "player":
            if self.player_finished_at_moves is None and self.player_pos[0] == self.finish_row:
                self.player_finished_at_moves = self.player_moves_taken
        else:
            if self.ai_finished_at_moves is None and self.ai_pos[0] == self.finish_row:
                self.ai_finished_at_moves = self.ai_moves_taken
    
    def has_player_finished(self, who: str) -> bool:
        """Check if a player has reached the finishing line."""
        if who == "player":
            return self.player_finished_at_moves is not None
        else:
            return self.ai_finished_at_moves is not None
    
    def apply_penalty_for_moving_towards_finish(self, who: str, move: int) -> int:
        """Apply penalty points for moving towards finish when opponent has finished."""
        if who == "player":
            if not self.has_player_finished("ai"):
                return 0
            # AI has finished, player loses points for moving towards finish
            if move == 1:  # Forward move towards finish
                return -1  # Lose 1 point for each step towards finish
        else:
            if not self.has_player_finished("player"):
                return 0
            # Player has finished, AI loses points for moving towards finish
            if move == 1:  # Forward move towards finish
                return -1  # Lose 1 point for each step towards finish
        # No penalty for left, right, or back moves
        return 0

    def _compute_winner(self) -> str:
        """Compute winner by highest score; tie-break by fewest moves to finish."""
        if self.player_score > self.ai_score:
            return "Human"
        if self.ai_score > self.player_score:
            return "AI"

        # Tie on score -> tie-breaker by moves to finish line
        def moves_to_finish(moves_taken: Optional[int]) -> int:
            if moves_taken is None:
                return 10**9  # Not finished is worse than any finished count
            return moves_taken

        p_moves = moves_to_finish(self.player_finished_at_moves)
        a_moves = moves_to_finish(self.ai_finished_at_moves)

        if p_moves < a_moves:
            return "Human"
        if a_moves < p_moves:
            return "AI"
        return "Tie"
    
    def spawn_dynamic_obstacles(self):
        """Spawn new obstacles during gameplay."""
        if self.turn_counter in self.obstacle_spawn_turns:
            # Add 2-3 new obstacles
            num_obstacles = random.randint(2, 3)
            for _ in range(num_obstacles):
                while True:
                    row = random.randint(0, self.height - 1)
                    col = random.randint(0, self.width - 1)
                    # Don't place on players or existing obstacles
                    if (row, col) not in [self.player_pos, self.ai_pos] and self.grid[row, col] == 0:
                        self.grid[row, col] = 1
                        self.dynamic_obstacles.append((row, col))
                        break
    
    def can_block_opponent(self, player: str, opponent_pos: Tuple[int, int]) -> bool:
        """Check if player can block opponent's movement path."""
        if player == "human":
            my_pos = self.player_pos
        else:
            my_pos = self.ai_pos
            
        # Check if I can move to a position that blocks opponent's path
        for move in self.get_available_moves(my_pos):
            new_pos = self._calculate_new_position(my_pos[0], my_pos[1], move)
            # If I can move to opponent's position or block their path
            if new_pos == opponent_pos or self._is_blocking_path(new_pos, opponent_pos):
                return True
        return False
    
    def _is_blocking_path(self, my_pos: Tuple[int, int], opponent_pos: Tuple[int, int]) -> bool:
        """Check if my position blocks opponent's movement options."""
        # Simple blocking: if I'm adjacent to opponent, I limit their movement
        row_diff = abs(my_pos[0] - opponent_pos[0])
        col_diff = abs(my_pos[1] - opponent_pos[1])
        return row_diff <= 1 and col_diff <= 1
    
    def get_obstacles_ahead(self, position: Tuple[int, int], move: int) -> int:
        """Count obstacles in the path for the next 3 positions."""
        row, col = position
        new_pos = self._calculate_new_position(row, col, move)
        new_row, new_col = new_pos
        
        obstacles = 0
        # Check the next 3 positions in the move direction
        for i in range(1, 4):
            if move == 1:  # Forward
                check_row = max(0, new_row - i)
                check_col = new_col
            elif move == 0:  # Left
                check_row = new_row
                check_col = max(0, new_col - i)
            elif move == 2:  # Right
                check_row = new_row
                check_col = min(self.width - 1, new_col + i)
            else:  # Back (move == 3)
                check_row = min(self.height - 1, new_row + i)
                check_col = new_col
            
            if self.grid[check_row, check_col] == 1:
                obstacles += 1
                
        return obstacles
    
    def get_game_phase(self) -> str:
        """Determine current game phase based on turn counter."""
        phase_ratio = self.turn_counter / self.max_turns
        
        if phase_ratio < 0.33:
            return "early"
        elif phase_ratio < 0.66:
            return "mid"
        else:
            return "late"
    
    def is_ai_ahead(self) -> bool:
        """Check if AI has higher score than player."""
        return self.ai_score > self.player_score
    
    def get_score_difference(self) -> int:
        """Get score difference (positive means AI ahead)."""
        return self.ai_score - self.player_score
    
    def get_available_bonuses(self) -> List[Tuple[int, int, int]]:
        """Get list of uncollected bonus cells."""
        available = []
        for i, (row, col, points) in enumerate(self.bonus_cells):
            if i not in self.collected_bonuses:
                available.append((row, col, points))
        return available
    
    def get_shortest_path_to_finish(self, position: Tuple[int, int]) -> int:
        """Get the shortest path direction to finish line, considering obstacles."""
        row, col = position
        if row <= self.finish_row:
            return 1  # Already at or past finish line, move forward
        
        # Check if forward move is blocked
        forward_pos = self._calculate_new_position(row, col, 1)
        if self.grid[forward_pos[0], forward_pos[1]] == 1:
            # Forward is blocked, check left and right for alternative paths
            left_pos = self._calculate_new_position(row, col, 0)
            right_pos = self._calculate_new_position(row, col, 2)
            
            # Prefer the side that gets us closer to finish line
            if self.grid[left_pos[0], left_pos[1]] == 0 and self.grid[right_pos[0], right_pos[1]] == 1:
                return 0  # Left is clear
            elif self.grid[right_pos[0], right_pos[1]] == 0 and self.grid[left_pos[0], left_pos[1]] == 1:
                return 2  # Right is clear
            elif self.grid[left_pos[0], left_pos[1]] == 0 and self.grid[right_pos[0], right_pos[1]] == 0:
                # Both sides clear, choose randomly or based on some heuristic
                return 0 if col < self.width // 2 else 2
            else:
                # All directions blocked, try to move away from obstacles
                return 3  # Back move as last resort
        
        return 1  # Forward is clear
    
    def switch_turn(self):
        """Switch to the other player's turn."""
        if self.current_player == "human":
            self.current_player = "ai"
        else:
            self.current_player = "human"
            self.turn_counter += 1
            self.spawn_dynamic_obstacles()
