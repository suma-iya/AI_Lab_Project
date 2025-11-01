import pygame
import random
import sys
from enum import Enum
from datetime import datetime
import os
from collections import deque
import heapq
import math

# Game modes
class GameMode(Enum):
    HUMAN_VS_AI = "Human vs AI"
    AI_VS_AI = "AI vs AI"

# Try to import numpy for sound generation
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    print("Warning: numpy not available. Sound generation will be limited.")

# Initialize Pygame
pygame.init()
pygame.mixer.init()  # For sound effects

# Constants
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900
GRID_COLS = 15
GRID_ROWS = 20
CELL_SIZE = 45
GRID_WIDTH = GRID_COLS * CELL_SIZE
GRID_HEIGHT = GRID_ROWS * CELL_SIZE
SIDEBAR_WIDTH = 300
HEADER_HEIGHT = 80

# Modern Color Scheme - Brick Wall Design
DARK_BG = (18, 18, 30)
CARD_BG = (30, 30, 45)
ACCENT_BLUE = (65, 105, 225)
ACCENT_PURPLE = (138, 43, 226)
ACCENT_GREEN = (50, 205, 50)
ACCENT_RED = (220, 20, 60)
ACCENT_ORANGE = (255, 140, 0)
NEON_CYAN = (0, 255, 255)
NEON_PINK = (255, 20, 147)
TEXT_WHITE = (240, 240, 255)
TEXT_LIGHT = (200, 200, 220)

# Brick Wall Colors
GRID_BG = (10, 10, 15)  # Dark background for empty space
GRID_LINES = (40, 40, 50)  # Subtle grid lines
BRICK_BASE = (165, 42, 42)  # Rich brick red
BRICK_LIGHT = (200, 60, 60)  # Lighter brick for highlights
BRICK_DARK = (120, 30, 30)  # Darker brick for shadows
MORTAR = (80, 80, 85)  # Mortar color between bricks
EMPTY_SPACE = (8, 8, 12)  # Very dark for obstacles/empty space

# UI Gradients
PLAYER_GRADIENT = [(65, 105, 225), (30, 144, 255)]  # Blue gradient
AI_GRADIENT = [(138, 43, 226), (186, 85, 211)]     # Purple gradient
AI2_GRADIENT = [(255, 140, 0), (255, 69, 0)]       # Orange gradient for AI 2
OBSTACLE_GRADIENT = [(8, 8, 12), (5, 5, 8)]  # Very dark for empty space (no bricks)
BONUS_GRADIENT = [(255, 215, 0), (255, 140, 0)]    # Gold to orange

class SoundManager:
    """Manages all game sounds and music"""
    
    def __init__(self):
        self.sounds = {}
        self.music_volume = 0.5
        self.sfx_volume = 0.7
        self.numpy_available = NUMPY_AVAILABLE
        self.load_sounds()
        
    def load_sounds(self):
        """Load all sound effects and create placeholder sounds if files don't exist"""
        try:
            # Try to load actual sound files if they exist
            sound_files = {
                'move': 'sounds/move.wav',
                'bonus': 'sounds/bonus.wav',
                'obstacle': 'sounds/obstacle.wav',
'win': 'sounds/win.wav',
                'lose': 'sounds/lose.wav',
                'climb': 'sounds/climb.wav',
                'select': 'sounds/select.wav',
                'victory': 'sounds/victory.wav',
                'defeat': 'sounds/defeat.wav',
                'background': 'sounds/background.mp3'
            }
            
            # Create sounds directory if it doesn't exist
            if not os.path.exists('sounds'):
                os.makedirs('sounds')
            
            # Load or generate sounds
            for sound_name, file_path in sound_files.items():
                if os.path.exists(file_path):
                    self.sounds[sound_name] = pygame.mixer.Sound(file_path)
                else:
                    # Generate procedural sounds as fallback
                    self.sounds[sound_name] = self.generate_sound(sound_name)
                    
        except Exception as e:
            print(f"Sound loading error: {e}. Using procedural sounds.")
            self.generate_all_sounds()
    
    def generate_sound(self, sound_name):
        """Generate procedural sounds for when sound files aren't available"""
        if not self.numpy_available:
            return self.create_dummy_sound()
            
        sample_rate = 44100
        duration = 0.1  # seconds
        
        if sound_name == 'move':
            # Short beep for movement
            return self.create_beep(440, duration, 0.3)
        elif sound_name == 'bonus':
            # Rising chime for bonus
            return self.create_rising_chime(duration * 2)
        elif sound_name == 'obstacle':
            # Low thud for obstacle
            return self.create_beep(110, duration, 0.5)
        elif sound_name == 'win':
            # Happy chime for win
            return self.create_chime_sequence([523, 659, 784], duration * 0.3)
        elif sound_name == 'lose':
            # Sad tone for lose
            return self.create_chime_sequence([392, 349, 330], duration * 0.4)
        elif sound_name == 'climb':
            # Rope/climbing sound
            return self.create_climb_sound(duration)
        elif sound_name == 'select':
            # Soft click for selection
            return self.create_beep(660, duration * 0.5, 0.2)
        elif sound_name == 'victory':
            # Victory fanfare
            return self.create_victory_fanfare()
        elif sound_name == 'defeat':
            # Defeat sound
            return self.create_defeat_sound()
        elif sound_name == 'background':
            # Background music placeholder
            return self.create_background_music()
        else:
            # Default beep
            return self.create_beep(440, duration, 0.3)
    
    def create_dummy_sound(self):
        """Create a dummy sound when numpy is not available"""
        # Create a minimal sound buffer
        return pygame.mixer.Sound(buffer=bytes([0] * 4410))
    
    def create_beep(self, frequency, duration, volume):
        """Create a simple beep sound"""
        if not self.numpy_available:
            return self.create_dummy_sound()
            
        sample_rate = 44100
        samples = int(sample_rate * duration)
        # Create mono audio
        mono_audio = (32767 * volume * np.sin(2 * np.pi * frequency * np.arange(samples) / sample_rate)).astype(np.int16)
        # Convert to stereo by duplicating the channel
        stereo_audio = np.column_stack((mono_audio, mono_audio))
        buffer = pygame.sndarray.make_sound(stereo_audio)
        return buffer
    
    def create_rising_chime(self, duration):
        """Create a rising chime sound for bonuses"""
        if not self.numpy_available:
            return self.create_dummy_sound()
            
        sample_rate = 44100
        samples = int(sample_rate * duration)
        t = np.linspace(0, duration, samples)
        
        # Rising frequency
        start_freq = 440
        end_freq = 880
        freq = start_freq + (end_freq - start_freq) * (t / duration)
        
        # Generate sound with volume envelope
        wave = np.sin(2 * np.pi * freq * t)
        envelope = np.ones(samples)
        envelope[:int(0.1*samples)] = np.linspace(0, 1, int(0.1*samples))
        envelope[-int(0.2*samples):] = np.linspace(1, 0, int(0.2*samples))
        
        wave *= envelope
        mono_audio = (32767 * 0.4 * wave).astype(np.int16)
        # Convert to stereo
        stereo_audio = np.column_stack((mono_audio, mono_audio))
        
        return pygame.sndarray.make_sound(stereo_audio)
    
    def create_chime_sequence(self, frequencies, note_duration):
        """Create a sequence of chimes"""
        if not self.numpy_available:
            return self.create_dummy_sound()
            
        sample_rate = 44100
        total_duration = note_duration * len(frequencies)
        samples = int(sample_rate * total_duration)
        wave = np.zeros(samples)
        
        for i, freq in enumerate(frequencies):
            start_sample = int(i * note_duration * sample_rate)
            end_sample = int((i + 1) * note_duration * sample_rate)
            note_samples = end_sample - start_sample
            
            t = np.linspace(0, note_duration, note_samples)
            note_wave = np.sin(2 * np.pi * freq * t)
            
            # Apply envelope
            envelope = np.ones(note_samples)
            attack = int(0.1 * note_samples)
            release = int(0.3 * note_samples)
            envelope[:attack] = np.linspace(0, 1, attack)
            envelope[-release:] = np.linspace(1, 0, release)
            
            note_wave *= envelope
            wave[start_sample:end_sample] += note_wave
        
        # Normalize and convert
        wave = np.clip(wave, -1, 1)
        mono_audio = (32767 * 0.5 * wave).astype(np.int16)
        # Convert to stereo
        stereo_audio = np.column_stack((mono_audio, mono_audio))
        
        return pygame.sndarray.make_sound(stereo_audio)
    
    def create_climb_sound(self, duration):
        """Create a climbing/rope sound"""
        if not self.numpy_available:
            return self.create_dummy_sound()
            
        sample_rate = 44100
        samples = int(sample_rate * duration)
        t = np.linspace(0, duration, samples)
        
        # Create noise with filtering to simulate rope sounds
        noise = np.random.uniform(-1, 1, samples)
        # Simple low-pass filter (moving average)
        for i in range(1, samples-1):
            noise[i] = 0.7 * noise[i] + 0.15 * noise[i-1] + 0.15 * noise[i+1]
        
        # Volume envelope
        envelope = np.ones(samples)
        attack = int(0.05 * samples)
        release = int(0.3 * samples)
        envelope[:attack] = np.linspace(0, 1, attack)
        envelope[-release:] = np.linspace(1, 0, release)
        
        wave = noise * envelope
        mono_audio = (32767 * 0.3 * wave).astype(np.int16)
        # Convert to stereo
        stereo_audio = np.column_stack((mono_audio, mono_audio))
        
        return pygame.sndarray.make_sound(stereo_audio)
    
    def create_victory_fanfare(self):
        """Create a victory fanfare sound"""
        notes = [
            (523, 0.3), (659, 0.3), (784, 0.3), (1047, 0.5),
            (784, 0.2), (1047, 0.8)
        ]
        return self.create_note_sequence(notes)
    
    def create_defeat_sound(self):
        """Create a defeat sound"""
        notes = [
            (392, 0.4), (349, 0.4), (330, 0.4), (294, 0.6)
        ]
        return self.create_note_sequence(notes)
    
    def create_note_sequence(self, notes):
        """Create a sequence of notes"""
        if not self.numpy_available:
            return self.create_dummy_sound()
            
        sample_rate = 44100
        total_duration = sum(note[1] for note in notes)
        samples = int(sample_rate * total_duration)
        wave = np.zeros(samples)
        
        current_sample = 0
        for freq, duration in notes:
            note_samples = int(sample_rate * duration)
            t = np.linspace(0, duration, note_samples)
            note_wave = np.sin(2 * np.pi * freq * t)
            
            # Apply envelope
            envelope = np.ones(note_samples)
            attack = int(0.1 * note_samples)
            release = int(0.3 * note_samples)
            envelope[:attack] = np.linspace(0, 1, attack)
            envelope[-release:] = np.linspace(1, 0, release)
            
            note_wave *= envelope
            
            end_sample = current_sample + note_samples
            if end_sample <= samples:
                wave[current_sample:end_sample] += note_wave
            current_sample = end_sample
        
        # Normalize and convert
        wave = np.clip(wave, -1, 1)
        mono_audio = (32767 * 0.5 * wave).astype(np.int16)
        # Convert to stereo
        stereo_audio = np.column_stack((mono_audio, mono_audio))
        
        return pygame.sndarray.make_sound(stereo_audio)
    
    def create_background_music(self):
        """Create simple background music"""
        # This is a placeholder - in a real game you'd use actual music files
        return self.create_beep(440, 0.1, 0.1) if self.numpy_available else self.create_dummy_sound()
    
    def generate_all_sounds(self):
        """Generate all sounds procedurally"""
        if not self.numpy_available:
            # Create dummy sounds if numpy is not available
            dummy_sound = self.create_dummy_sound()
            for sound_name in ['move', 'bonus', 'obstacle', 'win', 'lose', 'climb', 'select', 'victory', 'defeat']:
                self.sounds[sound_name] = dummy_sound
            return
        
        self.sounds = {
            'move': self.create_beep(440, 0.1, 0.3),
            'bonus': self.create_rising_chime(0.5),
            'obstacle': self.create_beep(110, 0.2, 0.5),
            'win': self.create_chime_sequence([523, 659, 784], 0.2),
            'lose': self.create_chime_sequence([392, 349, 330], 0.3),
            'climb': self.create_climb_sound(0.3),
            'select': self.create_beep(660, 0.05, 0.2),
            'victory': self.create_victory_fanfare(),
            'defeat': self.create_defeat_sound(),
            'background': self.create_background_music()
        }
    
    def play_sound(self, sound_name, volume_scale=1.0):
        """Play a sound effect with adjusted volume"""
        if sound_name in self.sounds:
            sound = self.sounds[sound_name]
            sound.set_volume(self.sfx_volume * volume_scale)
            sound.play()
    
    def play_music(self):
        """Play background music (placeholder)"""
        # In a real implementation, you'd load and play actual music
        try:
            pygame.mixer.music.load('sounds/background.mp3')
            pygame.mixer.music.set_volume(self.music_volume)
            pygame.mixer.music.play(-1)  # Loop indefinitely
        except:
            pass  # No background music available
    
    def stop_music(self):
        """Stop background music"""
        pygame.mixer.music.stop()
    
    def set_music_volume(self, volume):
        """Set background music volume (0.0 to 1.0)"""
        self.music_volume = max(0.0, min(1.0, volume))
        pygame.mixer.music.set_volume(self.music_volume)
    
    def set_sfx_volume(self, volume):
        """Set sound effects volume (0.0 to 1.0)"""
        self.sfx_volume = max(0.0, min(1.0, volume))

class ParticleSystem:
    """Particle system for visual effects"""
    def __init__(self):
        self.particles = []
    
    def add_particles(self, x, y, color, count=10, speed=2, size_range=(2, 6)):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed_val = random.uniform(0.5, speed)
            size = random.randint(size_range[0], size_range[1])
            lifetime = random.uniform(20, 60)
            self.particles.append({
                'x': x, 'y': y,
                'vx': math.cos(angle) * speed_val,
                'vy': math.sin(angle) * speed_val,
                'color': color,
                'size': size,
                'lifetime': lifetime,
                'max_lifetime': lifetime
            })
    
    def update(self):
        for particle in self.particles[:]:
            particle['x'] += particle['vx']
            particle['y'] += particle['vy']
            particle['vy'] += 0.1  # Gravity
            particle['lifetime'] -= 1
            
            if particle['lifetime'] <= 0:
                self.particles.remove(particle)
    
    def draw(self, surface):
        for particle in self.particles:
            alpha = int(255 * (particle['lifetime'] / particle['max_lifetime']))
            color = list(particle['color'])
            if len(color) == 3:
                color.append(alpha)
            else:
                color[3] = alpha
                
            pygame.draw.circle(
                surface, 
                color, 
                (int(particle['x']), int(particle['y'])), 
                int(particle['size'] * (particle['lifetime'] / particle['max_lifetime']))
            )

class AnimatedSprite:
    """Animated sprite for characters"""
    def __init__(self, colors, size=30):
        self.colors = colors
        self.size = size
        self.animation_time = 0
        self.animation_speed = 0.1
        
    def update(self, dt):
        self.animation_time += dt * self.animation_speed
        
    def draw(self, surface, x, y, is_player=True):
        # Pulsating effect
        pulse = math.sin(self.animation_time) * 3 + self.size
        
        # Gradient circle
        for i, color in enumerate(self.colors):
            radius = pulse - i * 4
            if radius > 0:
                pygame.draw.circle(surface, color, (x, y), int(radius))
        
        # Character icon
        icon_color = TEXT_WHITE
        if is_player:
            # Draw climber icon
            pygame.draw.circle(surface, icon_color, (x, y), 8, 2)
            # Body
            pygame.draw.line(surface, icon_color, (x, y+8), (x, y+15), 2)
            # Arms and legs
            pygame.draw.line(surface, icon_color, (x, y+10), (x-8, y+5), 2)
            pygame.draw.line(surface, icon_color, (x, y+10), (x+8, y+5), 2)
            pygame.draw.line(surface, icon_color, (x, y+15), (x-6, y+20), 2)
            pygame.draw.line(surface, icon_color, (x, y+15), (x+6, y+20), 2)
        else:
            # Draw robot icon
            pygame.draw.rect(surface, icon_color, (x-10, y-10, 20, 20), 2, border_radius=3)
            # Antenna
            pygame.draw.line(surface, icon_color, (x, y-10), (x, y-15), 2)
            pygame.draw.circle(surface, NEON_CYAN, (x, y-15), 3)
            # Eyes
            pygame.draw.circle(surface, NEON_CYAN, (x-4, y-4), 2)
            pygame.draw.circle(surface, NEON_CYAN, (x+4, y-4), 2)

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
    
    def __init__(self, game, is_second_ai=False):
        self.game = game
        self.is_second_ai = is_second_ai  # Track if this is AI2 in AI vs AI mode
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
        # Determine which position this AI controls
        # In AI vs AI mode: AI 1 (is_second_ai=False) controls player_pos, AI 2 (is_second_ai=True) controls ai_pos
        # In Human vs AI mode: AI always controls ai_pos
        if self.game.game_mode == GameMode.AI_VS_AI and not self.is_second_ai:
            # AI 1 in AI vs AI mode - controls player_pos
            if self.game.player_finished:
                return None
            my_pos = self.game.player_pos
            opponent_pos = self.game.ai_pos
            my_score = self.game.player_score
            opponent_score = self.game.ai_score
            my_finished = self.game.player_finished
            opponent_finished = self.game.ai_finished
            is_ai_turn = False  # For get_valid_moves
            ai_label = "AI 1"
        else:
            # AI 2 in AI vs AI mode, or single AI in Human vs AI mode - controls ai_pos
            if self.game.ai_finished:
                return None
            my_pos = self.game.ai_pos
            opponent_pos = self.game.player_pos
            my_score = self.game.ai_score
            opponent_score = self.game.player_score
            my_finished = self.game.ai_finished
            opponent_finished = self.game.player_finished
            is_ai_turn = True  # For get_valid_moves
            ai_label = "AI 2" if self.is_second_ai else "AI"
        
        self.game.logger.log(f"{ai_label} analyzing position ({my_pos[0]}, {my_pos[1]}), Height: {GRID_ROWS - my_pos[1]}", "AI")
        
        moves = self.get_valid_moves(my_pos, is_ai=is_ai_turn)
        if not moves:
            self.game.logger.log(f"{ai_label} has no valid moves!", "AI")
            return None
        
        best_move = None
        best_score = -float('inf')
        move_evaluations = []
        
        # Create a snapshot of current bonuses
        bonuses_snapshot = self.game.bonuses.copy()
        
        # Check for immediate winning move
        for new_x, new_y, direction, priority in moves:
            if new_y == 0:  # Reached top
                self.game.logger.log(f"{ai_label} WINNING MOVE FOUND: {direction}!", "AI")
                return (new_x, new_y)
        
        # Evaluate each move with minimax - FIXED: Start from depth=1
        for new_x, new_y, direction, priority in moves:
            # Simulate the move - need to pass positions in correct order for make_move_copy
            # make_move_copy expects (ai_pos, player_pos, ...) format
            if self.game.game_mode == GameMode.AI_VS_AI and not self.is_second_ai:
                # AI 1 controls player_pos
                (sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                 sim_ai_finished, sim_player_finished, sim_bonuses) = self.make_move_copy(
                    opponent_pos, my_pos, opponent_score, my_score,
                    opponent_finished, my_finished, (new_x, new_y), False, bonuses_snapshot)
                
                # For evaluation, we want to maximize player (my) score, so swap the evaluation
                score = self.minimax(sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                                    sim_ai_finished, sim_player_finished, 1, True,
                                    -float('inf'), float('inf'), sim_bonuses)
                # Negate because we're player maximizing but minimax returns from AI perspective
                score = -score
            else:
                # AI 2 or single AI controls ai_pos
                (sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                 sim_ai_finished, sim_player_finished, sim_bonuses) = self.make_move_copy(
                    my_pos, opponent_pos, my_score, opponent_score,
                    my_finished, opponent_finished, (new_x, new_y), True, bonuses_snapshot)
                
                score = self.minimax(sim_ai_pos, sim_player_pos, sim_ai_score, sim_player_score,
                                    sim_ai_finished, sim_player_finished, 1, False,
                                    -float('inf'), float('inf'), sim_bonuses)
            
            move_evaluations.append((direction, score))
            
            if score > best_score:
                best_score = score
                best_move = (new_x, new_y)
        
        # Log decision
        move_evaluations.sort(key=lambda x: x[1], reverse=True)
        self.game.logger.log(f"{ai_label} Top moves: {move_evaluations[:3]}", "STRATEGY")
        
        if best_move:
            direction = next((d for x, y, d, p in moves if (x, y) == best_move), "UNKNOWN")
            self.game.logger.log(f"{ai_label} chose: {direction} to ({best_move[0]}, {best_move[1]}) [score: {best_score:.1f}]", "AI")
        
        return best_move

class WallClimbingGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Wall Climbing Challenge - Optimal AI Strategy Game")
        self.clock = pygame.time.Clock()
        
        # Load fonts
        self.title_font = pygame.font.Font(None, 48)
        self.header_font = pygame.font.Font(None, 36)
        self.font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 22)
        self.bold_font = pygame.font.Font(None, 32)
        self.bold_font.set_bold(True)
        
        # Initialize sound system
        self.sound_manager = SoundManager()
        
        # Initialize visual effects
        self.particles = ParticleSystem()
        self.player_sprite = AnimatedSprite(PLAYER_GRADIENT)
        self.ai_sprite = AnimatedSprite(AI_GRADIENT)
        self.ai2_sprite = AnimatedSprite(AI2_GRADIENT)
        
        # Animation states
        self.move_animation = None
        self.bonus_animation = None
        self.screen_shake = 0
        
        # Initialize logger
        self.logger = GameLogger()
        self.logger.log("Wall Climbing Game initialized", "INFO")
        
        # Game mode
        self.game_mode = GameMode.HUMAN_VS_AI
        self.mode_button_rect = pygame.Rect(15, 110, SIDEBAR_WIDTH - 30, 50)
        
        # Game state
        self.reset_game()
        
        # AI instances
        self.ai = OptimalAI(self, is_second_ai=False)  # AI 1 (always exists)
        self.ai2 = None  # AI 2 (only in AI vs AI mode)
        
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
        
        # Reset animations
        self.move_animation = None
        self.bonus_animation = None
        self.screen_shake = 0
        
        # Play reset sound
        self.sound_manager.play_sound('select')
        
        mode_str = self.game_mode.value
        self.logger.log(f"Game reset - Mode: {mode_str} - Players start at bottom, climb to top!", "INFO")
        
    def toggle_game_mode(self):
        """Toggle between Human vs AI and AI vs AI modes"""
        if self.game_mode == GameMode.HUMAN_VS_AI:
            self.game_mode = GameMode.AI_VS_AI
            self.ai2 = OptimalAI(self, is_second_ai=True)
            self.logger.log("Switched to AI vs AI mode", "MODE")
        else:
            self.game_mode = GameMode.HUMAN_VS_AI
            self.ai2 = None
            self.logger.log("Switched to Human vs AI mode", "MODE")
        
        self.sound_manager.play_sound('select')
        self.reset_game()
        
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
        """Handle a climbing move with penalty system and visual effects"""
        if is_ai:
            if self.ai_finished:
                return
            
            self.ai_moves_taken += 1
            old_pos = self.ai_pos
            self.ai_pos = new_pos
            
            # Play movement sound
            self.sound_manager.play_sound('move', 0.7)
            
            # Add movement particles
            grid_x = SIDEBAR_WIDTH + (WINDOW_WIDTH - SIDEBAR_WIDTH - GRID_WIDTH) // 2
            grid_y = (WINDOW_HEIGHT - GRID_HEIGHT) // 2
            screen_x = grid_x + new_pos[0] * CELL_SIZE + CELL_SIZE // 2
            screen_y = grid_y + new_pos[1] * CELL_SIZE + CELL_SIZE // 2
            particle_color = AI2_GRADIENT[1] if self.game_mode == GameMode.AI_VS_AI and self.current_turn == 'ai' else AI_GRADIENT[1]
            self.particles.add_particles(screen_x, screen_y, particle_color, 8, 3)
            
            # Check if reached top
            if new_pos[1] == 0:
                if not self.ai_finished:
                    self.ai_finished = True
                    # Give 1 point for reaching finish line (like any other move)
                    self.ai_score += 1
                    self.screen_shake = 10
                    self.sound_manager.play_sound('win')
                    ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI and self.current_turn == 'ai' else "AI"
                    self.logger.log(f"{ai_label} REACHED THE TOP! +1 point! Total: {self.ai_score}", "WIN")
            else:
                # Apply penalty if player finished and AI hasn't
                if self.player_finished and not self.ai_finished:
                    self.ai_score -= 1
                    self.sound_manager.play_sound('lose')
                    ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI and self.current_turn == 'ai' else "AI"
                    opponent_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "Player"
                    self.logger.log(f"{ai_label} penalized! -1 point ({opponent_label} reached top first)", "PENALTY")
                else:
                    self.ai_score += 1
            
            ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI and self.current_turn == 'ai' else "AI"
            self.logger.log(f"{ai_label} climbed from ({old_pos[0]},{old_pos[1]}) to ({new_pos[0]},{new_pos[1]})", "CLIMB")
        else:
            if self.player_finished:
                return
            
            self.player_moves_taken += 1
            old_pos = self.player_pos
            self.player_pos = new_pos
            
            # Play movement sound
            self.sound_manager.play_sound('move', 0.7)
            
            # Add movement particles
            grid_x = SIDEBAR_WIDTH + (WINDOW_WIDTH - SIDEBAR_WIDTH - GRID_WIDTH) // 2
            grid_y = (WINDOW_HEIGHT - GRID_HEIGHT) // 2
            screen_x = grid_x + new_pos[0] * CELL_SIZE + CELL_SIZE // 2
            screen_y = grid_y + new_pos[1] * CELL_SIZE + CELL_SIZE // 2
            self.particles.add_particles(screen_x, screen_y, PLAYER_GRADIENT[1], 8, 3)
            
            # Check if reached top
            if new_pos[1] == 0:
                if not self.player_finished:
                    self.player_finished = True
                    # Give 1 point for reaching finish line (like any other move)
                    self.player_score += 1
                    self.screen_shake = 10
                    self.sound_manager.play_sound('win')
                    player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "PLAYER"
                    self.logger.log(f"{player_label} REACHED THE TOP! +1 point! Total: {self.player_score}", "WIN")
            else:
                # Apply penalty if AI finished and player hasn't
                if self.ai_finished and not self.player_finished:
                    self.player_score -= 1
                    self.sound_manager.play_sound('lose')
                    player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "Player"
                    self.logger.log(f"{player_label} penalized! -1 point (AI reached top first)", "PENALTY")
                else:
                    self.player_score += 1
            
            player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "Player"
            self.logger.log(f"{player_label} climbed from ({old_pos[0]},{old_pos[1]}) to ({new_pos[0]},{new_pos[1]})", "CLIMB")
        
        # Check bonus collection (only if not finished)
        if not (is_ai and self.ai_finished) and not (not is_ai and self.player_finished):
            if new_pos in self.bonuses:
                value = self.bonuses[new_pos]
                if is_ai:
                    self.ai_score += value
                    current = "AI 2" if self.game_mode == GameMode.AI_VS_AI and self.current_turn == 'ai' else "AI"
                else:
                    self.player_score += value
                    current = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "Player"
                del self.bonuses[new_pos]
                self.logger.log(f"{current} collected {value} point bonus! Total: {self.ai_score if is_ai else self.player_score}", "BONUS")
                
                # Play bonus sound
                self.sound_manager.play_sound('bonus')
                
                # Bonus collection effect
                grid_x = SIDEBAR_WIDTH + (WINDOW_WIDTH - SIDEBAR_WIDTH - GRID_WIDTH) // 2
                grid_y = (WINDOW_HEIGHT - GRID_HEIGHT) // 2
                screen_x = grid_x + new_pos[0] * CELL_SIZE + CELL_SIZE // 2
                screen_y = grid_y + new_pos[1] * CELL_SIZE + CELL_SIZE // 2
                self.particles.add_particles(screen_x, screen_y, BONUS_GRADIENT[0], 15, 4, (3, 8))
    
    def check_winner(self):
        """Check if someone won"""
        # Win by reaching top with enough points
        if self.ai_finished and self.ai_score >= self.winning_score:
            ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
            player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "Player"
            self.logger.log(f"{ai_label} WINS! Reached top with {self.ai_score} points vs {player_label}'s {self.player_score}", "WIN")
            self.sound_manager.play_sound('victory')
            return 'ai'
        elif self.player_finished and self.player_score >= self.winning_score:
            player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "PLAYER"
            ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
            self.logger.log(f"{player_label} WINS! Reached top with {self.player_score} points vs {ai_label}'s {self.ai_score}", "WIN")
            self.sound_manager.play_sound('victory')
            return 'player'
        
        # Check if both finished
        if self.ai_finished and self.player_finished:
            if self.ai_score > self.player_score:
                ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
                player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "Player"
                self.logger.log(f"{ai_label} WINS! Both finished. Scores: {ai_label} {self.ai_score} vs {player_label} {self.player_score}", "WIN")
                self.sound_manager.play_sound('victory')
                return 'ai'
            elif self.player_score > self.ai_score:
                player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "PLAYER"
                ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
                self.logger.log(f"{player_label} WINS! Both finished. Scores: {player_label} {self.player_score} vs {ai_label} {self.ai_score}", "WIN")
                self.sound_manager.play_sound('victory')
                return 'player'
            else:
                self.logger.log(f"TIE GAME! Both finished with {self.player_score} points", "WIN")
                self.sound_manager.play_sound('win')
                return 'tie'
        
        # If at least one finished and both have equal moves, end game
        at_least_one_finished = self.ai_finished or self.player_finished
        if at_least_one_finished and (self.player_moves_taken == self.ai_moves_taken):
            if self.ai_score > self.player_score:
                ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
                player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "Player"
                self.logger.log(f"{ai_label} WINS! Equal moves. Scores: {ai_label} {self.ai_score} vs {player_label} {self.player_score}", "WIN")
                self.sound_manager.play_sound('victory')
                return 'ai'
            elif self.player_score > self.ai_score:
                player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "PLAYER"
                ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
                self.logger.log(f"{player_label} WINS! Equal moves. Scores: {player_label} {self.player_score} vs {ai_label} {self.ai_score}", "WIN")
                self.sound_manager.play_sound('victory')
                return 'player'
            else:
                self.logger.log(f"TIE GAME! Equal moves with {self.player_score} points", "WIN")
                self.sound_manager.play_sound('win')
                return 'tie'
        
        return None
    
    def next_turn(self):
        """Switch turns"""
        if self.current_turn == 'player':
            self.current_turn = 'ai'
        else:
            self.current_turn = 'player'
            self.turn_count += 1
        
        # Play turn switch sound
        self.sound_manager.play_sound('select', 0.3)
    
    def draw_grid(self):
        """Draw the climbing wall with modern brick wall styling"""
        grid_surface = pygame.Surface((GRID_WIDTH, GRID_HEIGHT), pygame.SRCALPHA)
        
        # Fill with dark background (empty space)
        grid_surface.fill(GRID_BG)
        
        # Draw brick wall cells (climbable areas) - all cells except obstacles
        for y in range(GRID_ROWS):
            for x in range(GRID_COLS):
                # Skip obstacles (they remain as empty/dark space)
                if (x, y) in self.obstacles:
                    continue
                
                # Skip finish line row (will be drawn separately)
                if y == 0:
                    continue
                
                # Calculate brick position
                brick_x = x * CELL_SIZE
                brick_y = y * CELL_SIZE
                
                # Add slight offset variation for realistic brick pattern
                offset = 2 if y % 2 == 0 else 0
                
                # Draw mortar/background first
                mortar_rect = pygame.Rect(brick_x, brick_y, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(grid_surface, MORTAR, mortar_rect)
                
                # Draw main brick with inset for mortar effect
                brick_rect = pygame.Rect(brick_x + 1, brick_y + 1, CELL_SIZE - 2, CELL_SIZE - 2)
                
                # Base brick color
                pygame.draw.rect(grid_surface, BRICK_BASE, brick_rect)
                
                # Add 3D depth - top highlight
                highlight_rect = pygame.Rect(brick_x + 1, brick_y + 1, CELL_SIZE - 2, 4)
                pygame.draw.rect(grid_surface, BRICK_LIGHT, highlight_rect)
                
                # Add 3D depth - bottom shadow
                shadow_rect = pygame.Rect(brick_x + 1, brick_y + CELL_SIZE - 5, CELL_SIZE - 2, 4)
                pygame.draw.rect(grid_surface, BRICK_DARK, shadow_rect)
                
                # Add texture variation (slight color differences)
                if (x + y) % 3 == 0:
                    texture = pygame.Surface((CELL_SIZE - 2, CELL_SIZE - 2), pygame.SRCALPHA)
                    texture.fill((0, 0, 0, 15))  # Very subtle darkening
                    grid_surface.blit(texture, (brick_x + 1, brick_y + 1))
        
        # Draw subtle grid lines for modern look
        for x in range(GRID_COLS + 1):
            pygame.draw.line(grid_surface, GRID_LINES, 
                           (x * CELL_SIZE, 0), 
                           (x * CELL_SIZE, GRID_HEIGHT), 1)
        for y in range(GRID_ROWS + 1):
            pygame.draw.line(grid_surface, GRID_LINES,
                           (0, y * CELL_SIZE),
                           (GRID_WIDTH, y * CELL_SIZE), 1)
        
        # Draw finish line at top with modern gradient and glow
        for x in range(GRID_COLS):
            color_ratio = x / GRID_COLS
            r = int(ACCENT_GREEN[0] * (1 - color_ratio) + NEON_CYAN[0] * color_ratio)
            g = int(ACCENT_GREEN[1] * (1 - color_ratio) + NEON_CYAN[1] * color_ratio)
            b = int(ACCENT_GREEN[2] * (1 - color_ratio) + NEON_CYAN[2] * color_ratio)
            
            # Main finish cell
            finish_rect = pygame.Rect(x * CELL_SIZE + 2, 2, CELL_SIZE - 4, CELL_SIZE - 4)
            pygame.draw.rect(grid_surface, (r, g, b), finish_rect, border_radius=8)
            
            # Add glow effect
            glow_rect = pygame.Rect(x * CELL_SIZE + 4, 4, CELL_SIZE - 8, CELL_SIZE // 2)
            glow_color = (min(255, r + 40), min(255, g + 40), min(255, b + 40))
            pygame.draw.rect(grid_surface, glow_color, glow_rect, border_radius=6)
        
        # Finish line text with shadow
        finish_shadow = self.font.render("FINISH LINE", True, (0, 0, 0))
        finish_text = self.font.render("FINISH LINE", True, TEXT_WHITE)
        shadow_rect = finish_shadow.get_rect(center=(GRID_WIDTH // 2 + 2, CELL_SIZE // 2 + 2))
        text_rect = finish_text.get_rect(center=(GRID_WIDTH // 2, CELL_SIZE // 2))
        grid_surface.blit(finish_shadow, shadow_rect)
        grid_surface.blit(finish_text, text_rect)
        
        # Draw obstacles as empty space with modern styling
        for x, y in self.obstacles:
            # Draw deep shadow to emphasize missing brick
            obstacle_rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(grid_surface, OBSTACLE_GRADIENT[0], obstacle_rect)
            
            # Add inner shadow for depth
            inner_rect = pygame.Rect(x * CELL_SIZE + 3, y * CELL_SIZE + 3, 
                                    CELL_SIZE - 6, CELL_SIZE - 6)
            pygame.draw.rect(grid_surface, OBSTACLE_GRADIENT[1], inner_rect, border_radius=3)
            
            # Add subtle highlight on edges to show it's recessed
            pygame.draw.line(grid_surface, (30, 30, 35), 
                           (x * CELL_SIZE, y * CELL_SIZE), 
                           (x * CELL_SIZE + CELL_SIZE, y * CELL_SIZE), 1)
            pygame.draw.line(grid_surface, (30, 30, 35), 
                           (x * CELL_SIZE, y * CELL_SIZE), 
                           (x * CELL_SIZE, y * CELL_SIZE + CELL_SIZE), 1)
        
        # Draw bonuses with enhanced glow effect
        for (x, y), value in self.bonuses.items():
            center_x = x * CELL_SIZE + CELL_SIZE // 2
            center_y = y * CELL_SIZE + CELL_SIZE // 2
            
            # Animated pulsing glow
            pulse = abs(math.sin(pygame.time.get_ticks() * 0.003)) * 0.3 + 0.7
            
            # Outer glow with pulse
            for radius in range(18, 8, -2):
                alpha = int((100 - (18 - radius) * 8) * pulse)
                glow_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_surface, (*BONUS_GRADIENT[0], alpha), 
                                 (radius, radius), radius)
                grid_surface.blit(glow_surface, 
                                (center_x - radius, center_y - radius),
                                special_flags=pygame.BLEND_RGBA_ADD)
            
            # Main bonus coin with metallic effect
            pygame.draw.circle(grid_surface, BONUS_GRADIENT[1], (center_x, center_y), 12)
            pygame.draw.circle(grid_surface, BONUS_GRADIENT[0], (center_x, center_y), 10)
            
            # Highlight for 3D effect
            pygame.draw.circle(grid_surface, (255, 255, 200), 
                             (center_x - 2, center_y - 2), 4)
            
            # Shadow for 3D effect
            pygame.draw.circle(grid_surface, (180, 100, 0), 
                             (center_x + 1, center_y + 1), 8)
            
            # Bonus value with shadow
            value_shadow = self.small_font.render(f"+{value}", True, (0, 0, 0))
            value_text = self.small_font.render(f"+{value}", True, TEXT_WHITE)
            shadow_rect = value_shadow.get_rect(center=(center_x + 1, center_y + 1))
            text_rect = value_text.get_rect(center=(center_x, center_y))
            grid_surface.blit(value_shadow, shadow_rect)
            grid_surface.blit(value_text, text_rect)
        
        # Position grid on screen with screen shake
        grid_x = SIDEBAR_WIDTH + (WINDOW_WIDTH - SIDEBAR_WIDTH - GRID_WIDTH) // 2
        grid_y = (WINDOW_HEIGHT - GRID_HEIGHT) // 2
        
        if self.screen_shake > 0:
            grid_x += random.randint(-3, 3)
            grid_y += random.randint(-3, 3)
            self.screen_shake -= 1
        
        self.screen.blit(grid_surface, (grid_x, grid_y))
        
        # Draw players on top of grid
        self.draw_players(grid_x, grid_y)
    
    def draw_players(self, grid_x, grid_y):
        """Draw players with animations"""
        # Player (or AI 1 in AI vs AI mode)
        px, py = self.player_pos
        player_x = grid_x + px * CELL_SIZE + CELL_SIZE // 2
        player_y = grid_y + py * CELL_SIZE + CELL_SIZE // 2
        
        if self.game_mode == GameMode.AI_VS_AI:
            # Draw as AI 1 (blue)
            self.player_sprite.draw(self.screen, player_x, player_y, is_player=False)
        else:
            # Draw as human player
            self.player_sprite.draw(self.screen, player_x, player_y, is_player=True)
        
        # AI (or AI 2 in AI vs AI mode)
        ax, ay = self.ai_pos
        ai_x = grid_x + ax * CELL_SIZE + CELL_SIZE // 2
        ai_y = grid_y + ay * CELL_SIZE + CELL_SIZE // 2
        
        if self.game_mode == GameMode.AI_VS_AI:
            # Draw as AI 2 (orange)
            self.ai2_sprite.draw(self.screen, ai_x, ai_y, is_player=False)
        else:
            # Draw as AI (purple)
            self.ai_sprite.draw(self.screen, ai_x, ai_y, is_player=False)
    
    def draw_sidebar(self):
        """Draw modern game stats sidebar"""
        # Sidebar background with subtle gradient
        for y in range(0, WINDOW_HEIGHT, 2):
            alpha = 150 + int(105 * (y / WINDOW_HEIGHT))
            color = (CARD_BG[0], CARD_BG[1], CARD_BG[2], alpha)
            pygame.draw.rect(self.screen, color, (0, y, SIDEBAR_WIDTH, 2))
        
        # Sidebar border
        pygame.draw.line(self.screen, ACCENT_BLUE, (SIDEBAR_WIDTH, 0), (SIDEBAR_WIDTH, WINDOW_HEIGHT), 3)
        
        y_offset = 20
        
        # Title with gradient
        title_surf = self.title_font.render("WALL CLIMBING", True, NEON_CYAN)
        self.screen.blit(title_surf, (SIDEBAR_WIDTH // 2 - title_surf.get_width() // 2, y_offset))
        y_offset += 60
        
        # Game mode selector button
        mouse_pos = pygame.mouse.get_pos()
        is_hovered = self.mode_button_rect.collidepoint(mouse_pos)
        
        # Draw mode selector button
        button_color = ACCENT_PURPLE if is_hovered else ACCENT_BLUE
        pygame.draw.rect(self.screen, button_color, self.mode_button_rect, border_radius=8)
        pygame.draw.rect(self.screen, TEXT_WHITE, self.mode_button_rect, 2, border_radius=8)
        
        mode_text = self.font.render(self.game_mode.value, True, TEXT_WHITE)
        mode_rect = mode_text.get_rect(center=self.mode_button_rect.center)
        self.screen.blit(mode_text, mode_rect)
        
        y_offset = self.mode_button_rect.bottom + 20
        
        # Game info card
        self.draw_card(15, y_offset, SIDEBAR_WIDTH - 30, 120, "GAME STATUS")
        y_offset += 30
        
        # Turn info
        text = self.font.render(f"Turn: {self.turn_count}", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset))
        y_offset += 35
        
        # Heights with progress bars
        player_height = GRID_ROWS - self.player_pos[1]
        ai_height = GRID_ROWS - self.ai_pos[1]
        max_height = GRID_ROWS
        
        # Player/AI1 height
        self.draw_progress_bar(30, y_offset, SIDEBAR_WIDTH - 60, 12, player_height/max_height, PLAYER_GRADIENT[0])
        player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "You"
        text = self.small_font.render(f"{player_label}: {player_height}/{max_height}", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset + 15))
        y_offset += 40
        
        # AI/AI2 height  
        ai_color = AI2_GRADIENT[0] if self.game_mode == GameMode.AI_VS_AI else AI_GRADIENT[0]
        self.draw_progress_bar(30, y_offset, SIDEBAR_WIDTH - 60, 12, ai_height/max_height, ai_color)
        ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
        text = self.small_font.render(f"{ai_label}: {ai_height}/{max_height}", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset + 15))
        y_offset += 50
        
        # Scores card
        self.draw_card(15, y_offset, SIDEBAR_WIDTH - 30, 150, "SCORES")
        y_offset += 30
        
        # Player/AI1 score
        player_color = ACCENT_GREEN if self.player_score > self.ai_score else TEXT_WHITE
        player_label = "AI 1" if self.game_mode == GameMode.AI_VS_AI else "YOU"
        score_text = self.bold_font.render(f"{player_label}: {self.player_score}", True, player_color)
        self.screen.blit(score_text, (30, y_offset))
        y_offset += 40
        
        # AI/AI2 score
        ai_color = ACCENT_GREEN if self.ai_score > self.player_score else TEXT_WHITE
        ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
        score_text = self.bold_font.render(f"{ai_label}: {self.ai_score}", True, ai_color)
        self.screen.blit(score_text, (30, y_offset))
        y_offset += 50
        
        # Winning condition
        win_text = self.small_font.render(f"First to {self.winning_score} wins!", True, NEON_CYAN)
        self.screen.blit(win_text, (30, y_offset))
        y_offset += 40
        
        # Stats card
        self.draw_card(15, y_offset, SIDEBAR_WIDTH - 30, 120, "STATISTICS")
        y_offset += 30
        
        # Move counts
        player_label = "AI 1 Moves" if self.game_mode == GameMode.AI_VS_AI else "Your Moves"
        text = self.small_font.render(f"{player_label}: {self.player_moves_taken}", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset))
        y_offset += 25
        
        ai_label = "AI 2 Moves" if self.game_mode == GameMode.AI_VS_AI else "AI Moves"
        text = self.small_font.render(f"{ai_label}: {self.ai_moves_taken}", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset))
        y_offset += 35
        
        # Finished status with icons
        if self.player_finished:
            player_label = "AI 1 FINISHED" if self.game_mode == GameMode.AI_VS_AI else "FINISHED"
            self.draw_status_badge(30, y_offset, player_label, ACCENT_GREEN)
            y_offset += 30
            
        if self.ai_finished:
            ai_label = "AI 2 FINISHED" if self.game_mode == GameMode.AI_VS_AI else "AI FINISHED"
            self.draw_status_badge(30, y_offset, ai_label, ACCENT_PURPLE if self.game_mode == GameMode.HUMAN_VS_AI else ACCENT_ORANGE)
            y_offset += 30
        
        # Current turn indicator
        y_offset += 20
        if self.current_turn == 'player':
            turn_label = "AI 1 TURN" if self.game_mode == GameMode.AI_VS_AI else "YOUR TURN"
            self.draw_turn_indicator(15, y_offset, SIDEBAR_WIDTH - 30, turn_label, PLAYER_GRADIENT[0])
        else:
            turn_label = "AI 2 TURN" if self.game_mode == GameMode.AI_VS_AI else "AI TURN"
            turn_color = AI2_GRADIENT[0] if self.game_mode == GameMode.AI_VS_AI else AI_GRADIENT[0]
            self.draw_turn_indicator(15, y_offset, SIDEBAR_WIDTH - 30, turn_label, turn_color)
        y_offset += 60
        
        # AI Info card
        self.draw_card(15, y_offset, SIDEBAR_WIDTH - 30, 80, "AI STRATEGY")
        y_offset += 30
        text = self.small_font.render("Minimax Algorithm", True, NEON_CYAN)
        self.screen.blit(text, (30, y_offset))
        y_offset += 25
        text = self.small_font.render("Depth: 3", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset))
        
        # Sound controls
        y_offset += 40
        self.draw_card(15, y_offset, SIDEBAR_WIDTH - 30, 100, "SOUND")
        y_offset += 30
        text = self.small_font.render("M: Toggle Music", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset))
        y_offset += 25
        text = self.small_font.render("S: Toggle SFX", True, TEXT_LIGHT)
        self.screen.blit(text, (30, y_offset))
        y_offset += 25
        
        # Controls at bottom
        y_offset = WINDOW_HEIGHT - 200
        self.draw_card(15, y_offset, SIDEBAR_WIDTH - 30, 180, "CONTROLS")
        y_offset += 30
        
        if self.game_mode == GameMode.HUMAN_VS_AI:
            controls = [
                "↑ : Climb Up",
                "← → : Move Left/Right", 
                "SHIFT + ←/→ : Diagonal",
                "SPACE : Skip Turn",
                "R : Reset Game",
                "ESC : Quit"
            ]
        else:
            controls = [
                "Watch AI battle!",
                "",
                "",
                "R : Reset Game",
                "ESC : Quit"
            ]
        
        for control in controls:
            text = self.small_font.render(control, True, TEXT_LIGHT)
            self.screen.blit(text, (30, y_offset))
            y_offset += 25
    
    def draw_card(self, x, y, width, height, title=None):
        """Draw a modern card UI element"""
        # Card background with shadow
        shadow_rect = pygame.Rect(x + 3, y + 3, width, height)
        pygame.draw.rect(self.screen, (0, 0, 0, 100), shadow_rect, border_radius=12)
        
        # Main card
        card_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, CARD_BG, card_rect, border_radius=10)
        pygame.draw.rect(self.screen, ACCENT_BLUE, card_rect, 2, border_radius=10)
        
        # Title
        if title:
            title_text = self.small_font.render(title, True, NEON_CYAN)
            title_rect = title_text.get_rect(center=(x + width // 2, y + 15))
            self.screen.blit(title_text, title_rect)
    
    def draw_progress_bar(self, x, y, width, height, progress, color):
        """Draw a modern progress bar"""
        # Background
        bg_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, (60, 60, 80), bg_rect, border_radius=6)
        
        # Progress
        if progress > 0:
            progress_width = max(10, int(width * progress))
            progress_rect = pygame.Rect(x, y, progress_width, height)
            pygame.draw.rect(self.screen, color, progress_rect, border_radius=6)
            
            # Shine effect
            shine_rect = pygame.Rect(x, y, progress_width, height // 2)
            pygame.draw.rect(self.screen, (255, 255, 255, 50), shine_rect, border_radius=6)
    
    def draw_status_badge(self, x, y, text, color):
        """Draw a status badge"""
        text_surf = self.small_font.render(text, True, TEXT_WHITE)
        padding = 10
        width = text_surf.get_width() + padding * 2
        height = text_surf.get_height() + padding
        
        badge_rect = pygame.Rect(x, y, width, height)
        pygame.draw.rect(self.screen, color, badge_rect, border_radius=15)
        pygame.draw.rect(self.screen, TEXT_WHITE, badge_rect, 1, border_radius=15)
        
        self.screen.blit(text_surf, (x + padding, y + padding // 2))
    
    def draw_turn_indicator(self, x, y, width, text, color):
        """Draw a turn indicator"""
        indicator_rect = pygame.Rect(x, y, width, 40)
        
        # Animated background
        pulse = math.sin(pygame.time.get_ticks() * 0.01) * 0.2 + 0.8
        pulse_color = (
            min(255, int(color[0] * pulse)),
            min(255, int(color[1] * pulse)),
            min(255, int(color[2] * pulse))
        )
        
        pygame.draw.rect(self.screen, pulse_color, indicator_rect, border_radius=8)
        pygame.draw.rect(self.screen, TEXT_WHITE, indicator_rect, 2, border_radius=8)
        
        text_surf = self.bold_font.render(text, True, TEXT_WHITE)
        text_rect = text_surf.get_rect(center=indicator_rect.center)
        self.screen.blit(text_surf, text_rect)
    
    def run(self):
        """Main game loop"""
        running = True
        game_over = False
        winner = None
        ai_move_delay = 1000
        last_ai_move = 0
        last_time = pygame.time.get_ticks()
        
        # Start background music
        self.sound_manager.play_music()
        music_enabled = True
        sfx_enabled = True
        
        while running:
            current_time = pygame.time.get_ticks()
            dt = (current_time - last_time) / 1000.0  # Delta time in seconds
            last_time = current_time
            
            # Update animations
            self.player_sprite.update(dt)
            self.ai_sprite.update(dt)
            self.ai2_sprite.update(dt)
            self.particles.update()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        mouse_pos = pygame.mouse.get_pos()
                        # Check if mode button was clicked
                        if self.mode_button_rect.collidepoint(mouse_pos) and not game_over:
                            self.toggle_game_mode()
                
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    
                    if event.key == pygame.K_r:
                        self.reset_game()
                        self.ai = OptimalAI(self, is_second_ai=False)
                        if self.game_mode == GameMode.AI_VS_AI:
                            self.ai2 = OptimalAI(self, is_second_ai=True)
                        game_over = False
                        winner = None
                    
                    # Sound controls
                    if event.key == pygame.K_m:
                        music_enabled = not music_enabled
                        if music_enabled:
                            self.sound_manager.set_music_volume(0.5)
                            self.sound_manager.play_music()
                        else:
                            self.sound_manager.stop_music()
                    
                    if event.key == pygame.K_s:
                        sfx_enabled = not sfx_enabled
                        self.sound_manager.set_sfx_volume(0.7 if sfx_enabled else 0.0)
                    
                    # Handle human input only in Human vs AI mode
                    if not game_over and self.game_mode == GameMode.HUMAN_VS_AI and self.current_turn == 'player' and not self.player_finished:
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
                                self.sound_manager.play_sound('obstacle')
                                self.logger.log(f"Player hit obstacle at ({new_pos[0]}, {new_pos[1]})", "OBSTACLE")
                        
                        if moved:
                            winner = self.check_winner()
                            if winner:
                                game_over = True
                            else:
                                self.next_turn()
            
            # AI turn (handles both Human vs AI and AI vs AI modes)
            if not game_over and current_time - last_ai_move > ai_move_delay:
                # Determine which AI should move
                if self.current_turn == 'ai' and not self.ai_finished:
                    # AI (or AI2 in AI vs AI mode) moves
                    if self.game_mode == GameMode.AI_VS_AI and self.ai2:
                        best_move = self.ai2.get_best_move()
                    else:
                        best_move = self.ai.get_best_move()
                    
                    if best_move:
                        self.handle_move(best_move, is_ai=True)
                    else:
                        ai_label = "AI 2" if self.game_mode == GameMode.AI_VS_AI else "AI"
                        self.logger.log(f"{ai_label} skipped turn (no valid moves)", "AI")
                    
                    winner = self.check_winner()
                    if winner:
                        game_over = True
                    else:
                        self.next_turn()
                    
                    last_ai_move = current_time
                    
                elif self.game_mode == GameMode.AI_VS_AI and self.current_turn == 'player' and not self.player_finished:
                    # In AI vs AI mode, AI1 moves on "player" turn
                    best_move = self.ai.get_best_move()
                    
                    if best_move:
                        self.handle_move(best_move, is_ai=False)
                    else:
                        self.logger.log("AI 1 skipped turn (no valid moves)", "AI")
                    
                    winner = self.check_winner()
                    if winner:
                        game_over = True
                    else:
                        self.next_turn()
                    
                    last_ai_move = current_time
            
            # Draw everything
            self.screen.fill(DARK_BG)
            
            # Draw background pattern
            for i in range(0, WINDOW_WIDTH, 40):
                for j in range(0, WINDOW_HEIGHT, 40):
                    if (i + j) % 80 == 0:
                        pygame.draw.rect(self.screen, (30, 30, 45), (i, j, 2, 2))
            
            self.draw_grid()
            self.draw_sidebar()
            self.particles.draw(self.screen)
            
            # Draw game over screen
            if game_over:
                # Dark overlay
                overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 180))
                self.screen.blit(overlay, (0, 0))
                
                # Result card
                card_width, card_height = 500, 300
                card_x = (WINDOW_WIDTH - card_width) // 2
                card_y = (WINDOW_HEIGHT - card_height) // 2
                
                self.draw_card(card_x, card_y, card_width, card_height, "GAME OVER")
                
                # Result text
                if self.game_mode == GameMode.AI_VS_AI:
                    if winner == 'player':
                        result_text = self.title_font.render("AI 1 WINS!", True, ACCENT_GREEN)
                        sub_text = self.font.render("AI 1 dominated the climb!", True, TEXT_LIGHT)
                    elif winner == 'ai':
                        result_text = self.title_font.render("AI 2 WINS!", True, ACCENT_ORANGE)
                        sub_text = self.font.render("AI 2 conquered the wall!", True, TEXT_LIGHT)
                    else:
                        result_text = self.title_font.render("DRAW GAME", True, NEON_CYAN)
                        sub_text = self.font.render("Both AIs were equally matched!", True, TEXT_LIGHT)
                else:
                    if winner == 'player':
                        result_text = self.title_font.render("VICTORY!", True, ACCENT_GREEN)
                        sub_text = self.font.render("You outsmarted the AI!", True, TEXT_LIGHT)
                    elif winner == 'ai':
                        result_text = self.title_font.render("DEFEAT", True, ACCENT_RED)
                        sub_text = self.font.render("The AI was too clever!", True, TEXT_LIGHT)
                    else:
                        result_text = self.title_font.render("DRAW GAME", True, NEON_CYAN)
                        sub_text = self.font.render("Equal match!", True, TEXT_LIGHT)
                
                result_rect = result_text.get_rect(center=(WINDOW_WIDTH // 2, card_y + 80))
                self.screen.blit(result_text, result_rect)
                
                sub_rect = sub_text.get_rect(center=(WINDOW_WIDTH // 2, card_y + 130))
                self.screen.blit(sub_text, sub_rect)
                
                # Final score
                if self.game_mode == GameMode.AI_VS_AI:
                    score_text = self.font.render(f"Final Score - AI 1: {self.player_score} | AI 2: {self.ai_score}", True, TEXT_WHITE)
                else:
                    score_text = self.font.render(f"Final Score - You: {self.player_score} | AI: {self.ai_score}", True, TEXT_WHITE)
                score_rect = score_text.get_rect(center=(WINDOW_WIDTH // 2, card_y + 180))
                self.screen.blit(score_text, score_rect)
                
                # Restart prompt
                restart_text = self.small_font.render("Press R to play again or ESC to quit", True, TEXT_LIGHT)
                restart_rect = restart_text.get_rect(center=(WINDOW_WIDTH // 2, card_y + 230))
                self.screen.blit(restart_text, restart_rect)
            
            pygame.display.flip()
            self.clock.tick(60)
        
        # Save final log
        self.logger.log("=== Game Session Ended ===", "INFO")
        mode_str = self.game_mode.value
        self.logger.log(f"Mode: {mode_str}", "INFO")
        if self.game_mode == GameMode.AI_VS_AI:
            self.logger.log(f"Final Scores - AI 1: {self.player_score}, AI 2: {self.ai_score}", "INFO")
        else:
            self.logger.log(f"Final Scores - Player: {self.player_score}, AI: {self.ai_score}", "INFO")
        print(f"\nGame log saved to: {self.logger.log_file}")
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = WallClimbingGame()
    game.run()