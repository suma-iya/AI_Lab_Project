import pygame
import random
import sys
from enum import Enum
from datetime import datetime
import os
from collections import deque
import heapq

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 900
GRID_COLS = 15
GRID_ROWS = 20
CELL_SIZE = 40
GRID_WIDTH = GRID_COLS * CELL_SIZE
GRID_HEIGHT = GRID_ROWS * CELL_SIZE
SIDEBAR_WIDTH = 250

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (50, 50, 50)
RED = (255, 50, 50)
DARK_RED = (139, 0, 0)
GREEN = (50, 255, 50)
BLUE = (50, 100, 255)
YELLOW = (255, 255, 50)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
CYAN = (0, 255, 255)

class GameLogger:
    def __init__(self):
        self.log_entries = []
        
        # Create logs directory
        if not os.path.exists('game_logs'):
            os.makedirs('game_logs')
        
        # Create log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = f'game_logs/climbing_game_{timestamp}.txt'
        
        with open(self.log_file, 'w') as f:
            f.write(f"=== Wall Climbing Game Log - {datetime.now()} ===\n\n")
    
    def log(self, message, log_type="INFO"):
        """Add a log entry with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        entry = f"[{timestamp}] [{log_type}] {message}"
        self.log_entries.append(entry)
        
        # Write to file
        with open(self.log_file, 'a') as f:
            f.write(entry + '\n')
        
        # Print to console for debugging
        print(entry)

class OptimalAI:
    """Optimal AI using adversarial search with minimax and alpha-beta pruning"""
    
    def __init__(self, game):
        self.game = game
        self.transposition_table = {}
        self.max_depth = 3  # Reduced for better performance with fixed depth
        
    def get_valid_moves(self, pos, is_ai=False):
        """Get valid climbing moves from position"""
        if (is_ai and self.game.ai_finished) or (not is_ai and self.game.player_finished):
            return []
            
        x, y = pos
        moves = []
        
        # Up (primary climbing direction)
        if y > 0 and not self.game.is_obstacle(x, y - 1):
            moves.append((x, y - 1, 'UP', 3))
            
        # Left
        if x > 0 and not self.game.is_obstacle(x - 1, y):
            moves.append((x - 1, y, 'LEFT', 1))
            
        # Right  
        if x < GRID_COLS - 1 and not self.game.is_obstacle(x + 1, y):
            moves.append((x + 1, y, 'RIGHT', 1))
            
        # Diagonal up-left
        if x > 0 and y > 0 and not self.game.is_obstacle(x - 1, y - 1):
            moves.append((x - 1, y - 1, 'UP-LEFT', 2))
            
        # Diagonal up-right
        if x < GRID_COLS - 1 and y > 0 and not self.game.is_obstacle(x + 1, y - 1):
            moves.append((x + 1, y - 1, 'UP-RIGHT', 2))
        
        # Sort by priority for better alpha-beta pruning
        moves.sort(key=lambda m: m[3], reverse=True)
        return moves
    
    def evaluate_position(self, ai_pos, player_pos, ai_score, player_score, 
                         ai_finished, player_finished, bonuses_dict):
        """Evaluate game state - FIXED: More accurate heuristics"""
        
        # Check win conditions
        if ai_finished and ai_score >= self.game.winning_score:
            return 10000 + (ai_score - player_score) * 10
        if player_finished and player_score >= self.game.winning_score:
            return -10000 + (ai_score - player_score) * 10
            
        # Score difference (weighted heavily)
        score_diff = (ai_score - player_score) * 100
        
        # Height advantage (closer to top is better)
        ai_height = GRID_ROWS - ai_pos[1]
        player_height = GRID_ROWS - player_pos[1]
        height_diff = (ai_height - player_height) * 50
        
        # Distance to finish
        ai_dist_to_top = ai_pos[1]
        player_dist_to_top = player_pos[1]
        dist_advantage = (player_dist_to_top - ai_dist_to_top) * 30
        
        # Bonus collection potential - FIXED: Use snapshot of bonuses
        bonus_value = 0
        for (bx, by), value in bonuses_dict.items():
            if by < ai_pos[1]:  # Bonuses above current position
                dist_to_bonus = abs(ai_pos[0] - bx) + abs(ai_pos[1] - by)
                bonus_value += value * 20 / (dist_to_bonus + 1)
        
        # Path quality
        clear_path_bonus = 0
        if ai_pos[1] > 0 and not self.game.is_obstacle(ai_pos[0], ai_pos[1] - 1):
            clear_path_bonus += 20
            
        # Penalty dynamics - FIXED: Align with actual game rules
        penalty_factor = 0
        if ai_finished and not player_finished:
            penalty_factor -= 50  # Pressure on opponent moving after we finish
        elif player_finished and not ai_finished:
            penalty_factor += 50  # We're under pressure
            
        return score_diff + height_diff + dist_advantage + bonus_value + clear_path_bonus + penalty_factor
    
    def make_move_copy(self, ai_pos, player_pos, ai_score, player_score, 
                       ai_finished, player_finished, new_pos, is_ai_moving, bonuses_dict):
        """
        FIXED: Properly simulate a move without modifying game state.
        Returns: (new_ai_pos, new_player_pos, new_ai_score, new_player_score, 
                  new_ai_finished, new_player_finished, new_bonuses)
        """
        new_bonuses = bonuses_dict.copy()
        
        if is_ai_moving:
            new_ai_pos = new_pos
            new_player_pos = player_pos
            # Always give 1 point for movement, including to finish line
            new_ai_score = ai_score + 1
            new_player_score = player_score
            new_ai_finished = ai_finished or new_pos[1] == 0
            new_player_finished = player_finished
            
            # Check bonus collection
            if new_pos in new_bonuses:
                new_ai_score += new_bonuses[new_pos]
                del new_bonuses[new_pos]
            
            # Apply penalty if opponent finished first
            if player_finished and not ai_finished:
                new_ai_score -= 1
        else:
            new_ai_pos = ai_pos
            new_player_pos = new_pos
            new_ai_score = ai_score
            # Always give 1 point for movement, including to finish line
            new_player_score = player_score + 1
            new_ai_finished = ai_finished
            new_player_finished = player_finished or new_pos[1] == 0
            
            # Check bonus collection
            if new_pos in new_bonuses:
                new_player_score += new_bonuses[new_pos]
                del new_bonuses[new_pos]
            
            # Apply penalty if opponent finished first
            if ai_finished and not player_finished:
                new_player_score -= 1
        
        return (new_ai_pos, new_player_pos, new_ai_score, new_player_score, 
                new_ai_finished, new_player_finished, new_bonuses)
    
    def minimax(self, ai_pos, player_pos, ai_score, player_score, 
                ai_finished, player_finished, depth, is_maximizing, 
                alpha, beta, bonuses_dict):
        """
        FIXED: Proper minimax with both players simulated correctly.
        - Correctly simulates player moves in the minimizing phase
        - Properly updates bonus dictionary
        - Correctly tracks finished states for both players
        """
        
        # Terminal conditions
        if depth >= self.max_depth:
            return self.evaluate_position(ai_pos, player_pos, ai_score, player_score, 
                                        ai_finished, player_finished, bonuses_dict)
        
        # If both finished, evaluate
        if ai_finished and player_finished:
            return self.evaluate_position(ai_pos, player_pos, ai_score, player_score, 
                                        ai_finished, player_finished, bonuses_dict)
        
        if is_maximizing:
            # AI's turn (maximizing)
            max_eval = -float('inf')
            moves = self.get_valid_moves(ai_pos, is_ai=True)
            
            if not moves:
                # No valid moves, return current evaluation
                return self.evaluate_position(ai_pos, player_pos, ai_score, player_score, 
                                            ai_finished, player_finished, bonuses_dict)
            
            for new_x, new_y, direction, priority in moves:
                # FIXED: Use make_move_copy to simulate move properly
                (sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                 sim_ai_finished, sim_player_finished, sim_bonuses) = self.make_move_copy(
                    ai_pos, player_pos, ai_score, player_score,
                    ai_finished, player_finished, (new_x, new_y), True, bonuses_dict)
                
                # Recurse to player's turn
                eval_score = self.minimax(sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                                         sim_ai_finished, sim_player_finished, depth + 1, False,
                                         alpha, beta, sim_bonuses)
                
                max_eval = max(max_eval, eval_score)
                alpha = max(alpha, eval_score)
                
                if beta <= alpha:
                    break  # Beta cutoff
            
            return max_eval
        else:
            # Player's turn (minimizing)
            min_eval = float('inf')
            moves = self.get_valid_moves(player_pos, is_ai=False)
            
            if not moves:
                # No valid moves, return current evaluation
                return self.evaluate_position(ai_pos, player_pos, ai_score, player_score, 
                                            ai_finished, player_finished, bonuses_dict)
            
            for new_x, new_y, direction, priority in moves:
                # FIXED: Use make_move_copy to simulate move properly
                (sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                 sim_ai_finished, sim_player_finished, sim_bonuses) = self.make_move_copy(
                    ai_pos, player_pos, ai_score, player_score,
                    ai_finished, player_finished, (new_x, new_y), False, bonuses_dict)
                
                # Recurse to AI's turn
                eval_score = self.minimax(sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                                         sim_ai_finished, sim_player_finished, depth + 1, True,
                                         alpha, beta, sim_bonuses)
                
                min_eval = min(min_eval, eval_score)
                beta = min(beta, eval_score)
                
                if beta <= alpha:
                    break  # Alpha cutoff
            
            return min_eval
    
    def get_best_move(self):
        """Get the optimal move using adversarial minimax - FIXED DEPTH"""
        if self.game.ai_finished:
            return None
        
        ai_pos = self.game.ai_pos
        player_pos = self.game.player_pos
        
        self.game.logger.log(f"AI analyzing position ({ai_pos[0]}, {ai_pos[1]}), Height: {GRID_ROWS - ai_pos[1]}", "AI")
        
        moves = self.get_valid_moves(ai_pos, is_ai=True)
        if not moves:
            self.game.logger.log("AI has no valid moves!", "AI")
            return None
        
        best_move = None
        best_score = -float('inf')
        move_evaluations = []
        
        # Create a snapshot of current bonuses
        bonuses_snapshot = self.game.bonuses.copy()
        
        # Check for immediate winning move
        for new_x, new_y, direction, priority in moves:
            if new_y == 0:  # Reached top
                self.game.logger.log(f"WINNING MOVE FOUND: {direction}!", "AI")
                return (new_x, new_y)
        
        # Evaluate each move with minimax - FIXED: Start from depth=1
        for new_x, new_y, direction, priority in moves:
            # Simulate the move
            (sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
             sim_ai_finished, sim_player_finished, sim_bonuses) = self.make_move_copy(
                ai_pos, player_pos, self.game.ai_score, self.game.player_score,
                self.game.ai_finished, self.game.player_finished, (new_x, new_y), True, bonuses_snapshot)
            
            # FIXED: Start from depth=1 instead of 0
            score = self.minimax(sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                                sim_ai_finished, sim_player_finished, 1, False,  # ← FIXED: depth=1
                                -float('inf'), float('inf'), sim_bonuses)
            
            move_evaluations.append((direction, score))
            
            if score > best_score:
                best_score = score
                best_move = (new_x, new_y)
        
        # Log decision
        move_evaluations.sort(key=lambda x: x[1], reverse=True)
        self.game.logger.log(f"Top moves: {move_evaluations[:3]}", "STRATEGY")
        
        if best_move:
            direction = next((d for x, y, d, p in moves if (x, y) == best_move), "UNKNOWN")
            self.game.logger.log(f"AI chose: {direction} to ({best_move[0]}, {best_move[1]}) [score: {best_score:.1f}]", "AI")
        
        return best_move

class WallClimbingGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Wall Climbing Game - Optimal AI (Fixed Minimax)")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        # Initialize logger
        self.logger = GameLogger()
        self.logger.log("Wall Climbing Game initialized", "INFO")
        
        # Game state
        self.reset_game()
        
        # AI
        self.ai = OptimalAI(self)
        
    def reset_game(self):
        """Reset the game state"""
        # Players start at bottom
        self.player_pos = (GRID_COLS // 2 - 2, GRID_ROWS - 1)
        self.ai_pos = (GRID_COLS // 2 + 2, GRID_ROWS - 1)
        
        self.player_score = 0
        self.ai_score = 0
        self.turn_count = 0
        self.current_turn = 'player'
        self.winning_score = 50
        
        # Track who has finished
        self.player_finished = False
        self.ai_finished = False
        
        # Track number of moves taken
        self.player_moves_taken = 0
        self.ai_moves_taken = 0
        
        # Generate level
        self.obstacles = set()
        self.bonuses = {}
        self.generate_level()
        
        self.logger.log(f"Game reset - Players start at bottom, climb to top!", "INFO")
        
    def generate_level(self):
        """Generate climbing obstacles and bonuses"""
        self.obstacles.clear()
        self.bonuses.clear()
        
        # Create climbing wall with obstacles
        for y in range(2, GRID_ROWS - 2):
            num_obstacles = random.randint(2, 4)
            for _ in range(num_obstacles):
                x = random.randint(0, GRID_COLS - 1)
                # Don't block the center climbing paths
                if abs(x - GRID_COLS // 2) > 1:
                    self.obstacles.add((x, y))
        
        # Add bonuses (higher bonuses near top)
        for y in range(1, GRID_ROWS - 1):
            if random.random() < 0.3:
                x = random.randint(0, GRID_COLS - 1)
                if (x, y) not in self.obstacles:
                    value = 5 if y < 5 else (3 if y < 10 else 2)
                    self.bonuses[(x, y)] = value
        
        self.logger.log(f"Level generated: {len(self.obstacles)} obstacles, {len(self.bonuses)} bonuses", "INFO")
    
    def is_obstacle(self, x, y):
        """Check if position has an obstacle"""
        return (x, y) in self.obstacles
    
    def is_valid_move(self, pos):
        """Check if a climbing move is valid"""
        x, y = pos
        if x < 0 or x >= GRID_COLS or y < 0 or y >= GRID_ROWS:
            return False
        if (x, y) in self.obstacles:
            return False
        return True
    
    def handle_move(self, new_pos, is_ai=False):
        """Handle a climbing move with penalty system"""
        if is_ai:
            if self.ai_finished:
                return
            
            self.ai_moves_taken += 1
            old_pos = self.ai_pos
            self.ai_pos = new_pos
            
            # Check if reached top
            if new_pos[1] == 0:
                if not self.ai_finished:
                    self.ai_finished = True
                    # Give 1 point for reaching finish line (like any other move)
                    self.ai_score += 1
                    self.logger.log(f"AI REACHED THE TOP! +1 point! Total: {self.ai_score}", "WIN")
            else:
                # Apply penalty if player finished and AI hasn't
                if self.player_finished and not self.ai_finished:
                    self.ai_score -= 1
                    self.logger.log(f"AI penalized! -1 point (Player reached top first)", "PENALTY")
                else:
                    self.ai_score += 1
                    
            self.logger.log(f"AI climbed from ({old_pos[0]},{old_pos[1]}) to ({new_pos[0]},{new_pos[1]})", "CLIMB")
        else:
            if self.player_finished:
                return
            
            self.player_moves_taken += 1
            old_pos = self.player_pos
            self.player_pos = new_pos
            
            # Check if reached top
            if new_pos[1] == 0:
                if not self.player_finished:
                    self.player_finished = True
                    # Give 1 point for reaching finish line (like any other move)
                    self.player_score += 1
                    self.logger.log(f"PLAYER REACHED THE TOP! +1 point! Total: {self.player_score}", "WIN")
            else:
                # Apply penalty if AI finished and player hasn't
                if self.ai_finished and not self.player_finished:
                    self.player_score -= 1
                    self.logger.log(f"Player penalized! -1 point (AI reached top first)", "PENALTY")
                else:
                    self.player_score += 1
                    
            self.logger.log(f"Player climbed from ({old_pos[0]},{old_pos[1]}) to ({new_pos[0]},{new_pos[1]})", "CLIMB")
        
        # Check bonus collection (only if not finished)
        if not (is_ai and self.ai_finished) and not (not is_ai and self.player_finished):
            if new_pos in self.bonuses:
                value = self.bonuses[new_pos]
                if is_ai:
                    self.ai_score += value
                else:
                    self.player_score += value
                del self.bonuses[new_pos]
                current = "AI" if is_ai else "Player"
                self.logger.log(f"{current} collected {value} point bonus! Total: {self.ai_score if is_ai else self.player_score}", "BONUS")
    
    def check_winner(self):
        """Check if someone won"""
        # Win by reaching top with enough points
        if self.ai_finished and self.ai_score >= self.winning_score:
            self.logger.log(f"AI WINS! Reached top with {self.ai_score} points vs Player's {self.player_score}", "WIN")
            return 'ai'
        elif self.player_finished and self.player_score >= self.winning_score:
            self.logger.log(f"PLAYER WINS! Reached top with {self.player_score} points vs AI's {self.ai_score}", "WIN")
            return 'player'
        
        # Check if both finished
        if self.ai_finished and self.player_finished:
            if self.ai_score > self.player_score:
                self.logger.log(f"AI WINS! Both finished. Scores: AI {self.ai_score} vs Player {self.player_score}", "WIN")
                return 'ai'
            elif self.player_score > self.ai_score:
                self.logger.log(f"PLAYER WINS! Both finished. Scores: Player {self.player_score} vs AI {self.ai_score}", "WIN")
                return 'player'
            else:
                self.logger.log(f"TIE GAME! Both finished with {self.player_score} points", "WIN")
                return 'tie'
        
        # If at least one finished and both have equal moves, end game
        at_least_one_finished = self.ai_finished or self.player_finished
        if at_least_one_finished and (self.player_moves_taken == self.ai_moves_taken):
            if self.ai_score > self.player_score:
                self.logger.log(f"AI WINS! Equal moves. Scores: AI {self.ai_score} vs Player {self.player_score}", "WIN")
                return 'ai'
            elif self.player_score > self.ai_score:
                self.logger.log(f"PLAYER WINS! Equal moves. Scores: Player {self.player_score} vs AI {self.ai_score}", "WIN")
                return 'player'
            else:
                self.logger.log(f"TIE GAME! Equal moves with {self.player_score} points", "WIN")
                return 'tie'
        
        return None
    
    def next_turn(self):
        """Switch turns"""
        if self.current_turn == 'player':
            self.current_turn = 'ai'
        else:
            self.current_turn = 'player'
            self.turn_count += 1
    
    def draw_grid(self):
        """Draw the climbing wall"""
        grid_surface = pygame.Surface((GRID_WIDTH, GRID_HEIGHT))
        grid_surface.fill(WHITE)
        
        # Draw finish line at top
        pygame.draw.rect(grid_surface, GREEN, (0, 0, GRID_WIDTH, CELL_SIZE))
        text = self.small_font.render("FINISH LINE", True, BLACK)
        text_rect = text.get_rect(center=(GRID_WIDTH // 2, CELL_SIZE // 2))
        grid_surface.blit(text, text_rect)
        
        # Draw grid
        for x in range(GRID_COLS):
            for y in range(GRID_ROWS):
                rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                
                # Draw obstacles
                if (x, y) in self.obstacles:
                    pygame.draw.rect(grid_surface, RED, rect)
                    pygame.draw.rect(grid_surface, DARK_RED, rect, 2)
                else:
                    pygame.draw.rect(grid_surface, BLACK, rect, 1)
                
                # Draw bonuses
                if (x, y) in self.bonuses:
                    value = self.bonuses[(x, y)]
                    color = ORANGE if value >= 3 else YELLOW
                    pygame.draw.circle(grid_surface, color, 
                                     (x * CELL_SIZE + CELL_SIZE // 2, y * CELL_SIZE + CELL_SIZE // 2), 
                                     CELL_SIZE // 3)
                    text = self.small_font.render(f"+{value}", True, BLACK)
                    text_rect = text.get_rect(center=(x * CELL_SIZE + CELL_SIZE // 2, y * CELL_SIZE + CELL_SIZE // 2))
                    grid_surface.blit(text, text_rect)
        
        # Draw players
        # Player (Blue)
        px, py = self.player_pos
        pygame.draw.circle(grid_surface, BLUE, 
                         (px * CELL_SIZE + CELL_SIZE // 2, py * CELL_SIZE + CELL_SIZE // 2), 
                         CELL_SIZE // 3)
        text = self.small_font.render("P", True, WHITE)
        text_rect = text.get_rect(center=(px * CELL_SIZE + CELL_SIZE // 2, py * CELL_SIZE + CELL_SIZE // 2))
        grid_surface.blit(text, text_rect)
        
        # AI (Purple)
        ax, ay = self.ai_pos
        pygame.draw.circle(grid_surface, PURPLE, 
                         (ax * CELL_SIZE + CELL_SIZE // 2, ay * CELL_SIZE + CELL_SIZE // 2), 
                         CELL_SIZE // 3)
        text = self.small_font.render("AI", True, WHITE)
        text_rect = text.get_rect(center=(ax * CELL_SIZE + CELL_SIZE // 2, ay * CELL_SIZE + CELL_SIZE // 2))
        grid_surface.blit(text, text_rect)
        
        # Position grid on screen
        grid_x = SIDEBAR_WIDTH + (WINDOW_WIDTH - SIDEBAR_WIDTH - GRID_WIDTH) // 2
        grid_y = (WINDOW_HEIGHT - GRID_HEIGHT) // 2
        self.screen.blit(grid_surface, (grid_x, grid_y))
    
    def draw_sidebar(self):
        """Draw game stats"""
        pygame.draw.rect(self.screen, DARK_GRAY, (0, 0, SIDEBAR_WIDTH, WINDOW_HEIGHT))
        pygame.draw.rect(self.screen, WHITE, (0, 0, SIDEBAR_WIDTH, WINDOW_HEIGHT), 2)
        
        y_offset = 20
        
        # Title
        title = self.font.render("WALL CLIMBING", True, WHITE)
        self.screen.blit(title, (20, y_offset))
        y_offset += 50
        
        # Turn info
        text = self.small_font.render(f"Turn: {self.turn_count}", True, YELLOW)
        self.screen.blit(text, (20, y_offset))
        y_offset += 30
        
        # Heights
        player_height = GRID_ROWS - self.player_pos[1]
        ai_height = GRID_ROWS - self.ai_pos[1]
        
        text = self.small_font.render(f"Your Height: {player_height}/{GRID_ROWS}", True, CYAN)
        self.screen.blit(text, (20, y_offset))
        y_offset += 30
        
        text = self.small_font.render(f"AI Height: {ai_height}/{GRID_ROWS}", True, CYAN)
        self.screen.blit(text, (20, y_offset))
        y_offset += 40
        
        # Scores
        player_color = GREEN if self.player_score > self.ai_score else WHITE
        ai_color = GREEN if self.ai_score > self.player_score else WHITE
        
        text = self.small_font.render(f"Your Score: {self.player_score}", True, player_color)
        self.screen.blit(text, (20, y_offset))
        y_offset += 30
        
        text = self.small_font.render(f"AI Score: {self.ai_score}", True, ai_color)
        self.screen.blit(text, (20, y_offset))
        y_offset += 30
        
        # Move counts
        text = self.small_font.render(f"Your Moves: {self.player_moves_taken}", True, LIGHT_GRAY)
        self.screen.blit(text, (20, y_offset))
        y_offset += 25
        
        text = self.small_font.render(f"AI Moves: {self.ai_moves_taken}", True, LIGHT_GRAY)
        self.screen.blit(text, (20, y_offset))
        y_offset += 30
        
        # Finished status
        if self.player_finished:
            text = self.small_font.render("YOU FINISHED!", True, GREEN)
            self.screen.blit(text, (20, y_offset))
            y_offset += 25
            
        if self.ai_finished:
            text = self.small_font.render("AI FINISHED!", True, PURPLE)
            self.screen.blit(text, (20, y_offset))
            y_offset += 25
            
        # Penalty warning
        if (self.player_finished and not self.ai_finished) or (self.ai_finished and not self.player_finished):
            text = self.small_font.render("PENALTY ACTIVE!", True, RED)
            self.screen.blit(text, (20, y_offset))
            y_offset += 30
        
        # Winning condition
        text = self.small_font.render(f"Win: Top + {self.winning_score} pts", True, YELLOW)
        self.screen.blit(text, (20, y_offset))
        y_offset += 40
        
        # Current turn
        if self.current_turn == 'player':
            turn_text = "YOUR TURN"
            turn_color = BLUE
        else:
            turn_text = "AI TURN"
            turn_color = PURPLE
        
        text = self.font.render(turn_text, True, turn_color)
        self.screen.blit(text, (20, y_offset))
        y_offset += 60
        
        # AI Strategy
        text = self.small_font.render("AI: Minimax (Fixed Depth)", True, ORANGE)
        self.screen.blit(text, (20, y_offset))
        y_offset += 40
        
        # Controls
        y_offset = WINDOW_HEIGHT - 250
        text = self.small_font.render("CONTROLS:", True, WHITE)
        self.screen.blit(text, (20, y_offset))
        y_offset += 30
        
        controls = [
            "↑ : Climb Up",
            "← : Move Left", 
            "→ : Move Right",
            "SHIFT+← : Up-Left",
            "SHIFT+→ : Up-Right",
            "SPACE : Skip Turn",
            "R : Reset Game",
            "ESC : Quit"
        ]
        
        for control in controls:
            text = self.small_font.render(control, True, LIGHT_GRAY)
            self.screen.blit(text, (20, y_offset))
            y_offset += 25
    
    def run(self):
        """Main game loop"""
        running = True
        game_over = False
        winner = None
        ai_move_delay = 1000  # Increased for deeper search
        last_ai_move = 0
        
        while running:
            current_time = pygame.time.get_ticks()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    
                    if event.key == pygame.K_r:
                        self.reset_game()
                        self.ai = OptimalAI(self)
                        game_over = False
                        winner = None
                    
                    if not game_over and self.current_turn == 'player' and not self.player_finished:
                        moved = False
                        new_pos = None
                        px, py = self.player_pos
                        
                        # Get shift key state
                        shift_pressed = pygame.key.get_mods() & pygame.KMOD_SHIFT
                        
                        # Climbing controls
                        if event.key == pygame.K_UP and py > 0:
                            new_pos = (px, py - 1)
                        elif event.key == pygame.K_LEFT:
                            if shift_pressed and px > 0 and py > 0:
                                new_pos = (px - 1, py - 1)
                            elif px > 0:
                                new_pos = (px - 1, py)
                        elif event.key == pygame.K_RIGHT:
                            if shift_pressed and px < GRID_COLS - 1 and py > 0:
                                new_pos = (px + 1, py - 1)
                            elif px < GRID_COLS - 1:
                                new_pos = (px + 1, py)
                        elif event.key == pygame.K_SPACE:
                            self.logger.log("Player skipped turn", "CLIMB")
                            moved = True
                        
                        if new_pos and self.is_valid_move(new_pos):
                            self.handle_move(new_pos)
                            moved = True
                        elif new_pos:
                            if new_pos in self.obstacles:
                                self.logger.log(f"Player hit obstacle at ({new_pos[0]}, {new_pos[1]})", "OBSTACLE")
                        
                        if moved:
                            winner = self.check_winner()
                            if winner:
                                game_over = True
                            else:
                                self.next_turn()
            
            # AI turn
            if not game_over and self.current_turn == 'ai' and not self.ai_finished and current_time - last_ai_move > ai_move_delay:
                best_move = self.ai.get_best_move()
                
                if best_move:
                    self.handle_move(best_move, is_ai=True)
                else:
                    self.logger.log("AI skipped turn (no valid moves)", "AI")
                
                winner = self.check_winner()
                if winner:
                    game_over = True
                else:
                    self.next_turn()
                
                last_ai_move = current_time
            
            # Draw everything
            self.screen.fill(BLACK)
            self.draw_grid()
            self.draw_sidebar()
            
            # Draw game over screen
            if game_over:
                overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
                overlay.set_alpha(200)
                overlay.fill(BLACK)
                self.screen.blit(overlay, (0, 0))
                
                if winner == 'player':
                    text = self.font.render("YOU WIN!", True, GREEN)
                elif winner == 'ai':
                    text = self.font.render("AI WINS!", True, RED)
                else:
                    text = self.font.render("TIE GAME!", True, YELLOW)
                
                text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 50))
                self.screen.blit(text, text_rect)
                
                text = self.small_font.render(f"Final Score - You: {self.player_score} | AI: {self.ai_score}", True, WHITE)
                text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
                self.screen.blit(text, text_rect)
                
                text = self.small_font.render("Press R to play again or ESC to quit", True, WHITE)
                text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 50))
                self.screen.blit(text, text_rect)
            
            pygame.display.flip()
            self.clock.tick(60)
        
        # Save final log
        self.logger.log("=== Game Session Ended ===", "INFO")
        self.logger.log(f"Final Scores - Player: {self.player_score}, AI: {self.ai_score}", "INFO")
        print(f"\nGame log saved to: {self.logger.log_file}")
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = WallClimbingGame()
    game.run()