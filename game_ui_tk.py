import tkinter as tk
from tkinter import messagebox, ttk
import threading
import os
import queue  # For thread-safe communication
import copy   # For deep-copying game state
import traceback # For better error logging
from typing import Optional, Tuple, Dict, Any

# Import pygame for sound
try:
    import pygame
except ImportError:
    print("----------------------------------------------------------------")
    print("ERROR: 'pygame' library not found. Sound will be disabled.")
    print("This is the new required library for sound.")
    print("Please install it by running:")
    print("pip install pygame")
    print("----------------------------------------------------------------")
    pygame = None

# Import the two other files
from game_state import GameState
from ai_strategies import AIAgent

class SoundManager:
    """Handles all sound playback using pygame.mixer."""
    def __init__(self, music_folder: str):
        self.sounds = {}
        if not pygame:
            print("SoundManager: Pygame not found. Sounds are disabled.")
            self.enabled = False
            return

        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            self.enabled = True
            print("SoundManager: Initialized.")
            
            # Pre-load all sounds
            self.load_sound("move", os.path.join(music_folder, "move.mp3"))
            self.load_sound("cheer", os.path.join(music_folder, "cheer.mp3"))
            self.load_sound("cry", os.path.join(music_folder, "cry.mp3"))

        except Exception as e:
            print(f"Error initializing pygame.mixer: {e}. Sound will be disabled.")
            self.enabled = False

    def load_sound(self, name: str, path: str):
        if not self.enabled:
            return
        
        if not os.path.exists(path):
            print(f"Warning: Sound file not found: {path}")
            return
            
        try:
            self.sounds[name] = pygame.mixer.Sound(path)
            print(f"SoundManager: Loaded '{name}' from {path}")
        except Exception as e:
            print(f"Error loading sound {name}: {e}")

    def play(self, name: str):
        """Plays a pre-loaded sound. This is non-blocking."""
        if not self.enabled or name not in self.sounds:
            return
        
        try:
            self.sounds[name].play()
        except Exception as e:
            print(f"Error playing sound {name}: {e}")
            
    def quit(self):
        """Stops all sounds and closes the mixer."""
        if self.enabled:
            print("SoundManager: Quitting.")
            pygame.mixer.quit()


class ScoreBasedGameTk:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Score-Based Adversarial Grid Game - Human vs AI")
        self.root.geometry("1000x1000") 
        self.root.configure(bg='#f8f9fa')
        
        # Initialize the new SoundManager
        self.music_folder = "music"
        self.sound_manager = SoundManager(self.music_folder)
        
        self.colors = {
            'primary': '#2563eb', 'secondary': '#7c3aed', 'success': '#10b981',
            'warning': '#f59e0b', 'danger': '#ef4444', 'light': '#f8f9fa',
            'dark': '#1f2937', 'surface': '#ffffff', 'accent': '#06b6d4',
            'muted': '#6b7280'
        }
        
        # Use the 12x12 grid
        self.game_state = GameState(height=12, width=12)
        self.ai_agent_class = AIAgent # We create a new agent for each move
        self.current_strategy = "fuzzy"
        self.waiting_for_input = True
        self.last_ai_decision = None
        self.last_move_result = None
        self.stats_labels = {} 
        
        self.ai_queue = queue.Queue()
        self.ai_is_thinking = False

        self.setup_ui()
        self.update_display()
        self.start_queue_checker()
        
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Keyboard controls
        self.root.bind('<Key-a>', lambda e: self.make_player_move(0))
        self.root.bind('<Key-w>', lambda e: self.make_player_move(1))
        self.root.bind('<Key-d>', lambda e: self.make_player_move(2))
        self.root.bind('<Key-s>', lambda e: self.make_player_move(3))
        self.root.bind('<Left>', lambda e: self.make_player_move(0))
        self.root.bind('<Up>', lambda e: self.make_player_move(1))
        self.root.bind('<Right>', lambda e: self.make_player_move(2))
        self.root.bind('<Down>', lambda e: self.make_player_move(3))
        self.root.bind('<Key-r>', lambda e: self.restart_game())
        self.root.bind('<F5>', lambda e: self.restart_game())
        self.root.bind('<Key-h>', lambda e: self.set_strategy('heuristic'))
        self.root.bind('<Key-f>', lambda e: self.set_strategy('fuzzy'))
        self.root.bind('<Key-v>', lambda e: self.set_strategy('adversarial'))
        self.root.bind('<Key-m>', lambda e: self.set_strategy('minimax'))
        self.root.bind('<Key-p>', lambda e: self.set_strategy('pathfinding'))
        
        self.root.focus_set()

    def on_closing(self):
        """Called when the user closes the window."""
        print("Window closing...")
        self.sound_manager.quit()
        try:
            self.root.destroy()
        except tk.TclError:
            pass # Already destroyed

    def setup_ui(self):
        main = tk.Frame(self.root, bg=self.colors['light'])
        main.pack(fill=tk.BOTH, expand=True, padx=25, pady=25)
        
        header = tk.Frame(main, bg=self.colors['surface'], relief=tk.RAISED, bd=2)
        header.pack(fill=tk.X, pady=(0, 20))
        
        title_frame = tk.Frame(header, bg=self.colors['surface'])
        title_frame.pack(pady=20)
        
        tk.Label(title_frame, text="🎯 SCORE-BASED GRID GAME", font=('Segoe UI', 28, 'bold'),
                bg=self.colors['surface'], fg=self.colors['primary']).pack()
        
        tk.Label(title_frame, text="Maximize Score • Collect Bonuses • Block Opponent", font=('Segoe UI', 14),
                bg=self.colors['surface'], fg=self.colors['muted']).pack()
        
        content = tk.Frame(main, bg=self.colors['light'])
        content.pack(fill=tk.BOTH, expand=True)
        
        stats_bar = tk.Frame(content, bg=self.colors['surface'], relief=tk.RAISED, bd=2)
        stats_bar.pack(fill=tk.X, pady=(0, 10), padx=5)

        def create_stat_label(parent, text, key, color):
            frame = tk.Frame(parent, bg=self.colors['surface'])
            tk.Label(frame, text=text, font=('Segoe UI', 12, 'bold'),
                     bg=self.colors['surface'], fg=self.colors['dark']).pack(side=tk.LEFT, padx=(10, 5))
            self.stats_labels[key] = tk.Label(frame, text='0', font=('Segoe UI', 12, 'bold'),
                                              bg=self.colors['surface'], fg=color)
            self.stats_labels[key].pack(side=tk.LEFT, padx=(0, 10))
            return frame

        create_stat_label(stats_bar, "Turn:", 'turn', self.colors['warning']).pack(side=tk.LEFT, padx=10)
        create_stat_label(stats_bar, "Your Score:", 'player_score', self.colors['success']).pack(side=tk.LEFT, padx=10)
        create_stat_label(stats_bar, "AI Score:", 'ai_score', self.colors['danger']).pack(side=tk.LEFT, padx=10)
        
        strategy_frame = create_stat_label(stats_bar, "AI Mode:", 'strategy', self.colors['secondary'])
        strategy_frame.pack(side=tk.LEFT, padx=10)
        
        self.restart_btn = tk.Button(stats_bar, text="🔄 RESTART", 
                                   font=('Segoe UI', 12, 'bold'),
                                   command=self.restart_game,
                                   bg=self.colors['warning'], fg='white',
                                   relief=tk.RAISED, bd=2, cursor='hand2',
                                   activebackground=self.colors['warning'])
        self.restart_btn.pack(side=tk.RIGHT, padx=20, pady=10)

        game_area = tk.Frame(content, bg=self.colors['surface'], relief=tk.RAISED, bd=2)
        game_area.pack(fill=tk.BOTH, expand=True)
        
        canvas_header = tk.Frame(game_area, bg=self.colors['surface'])
        canvas_header.pack(fill=tk.X, pady=10)
        
        tk.Label(canvas_header, text="🎯 GAME GRID", font=('Segoe UI', 20, 'bold'),
                bg=self.colors['surface'], fg=self.colors['primary']).pack()
        
        canvas_container = tk.Frame(game_area, bg=self.colors['surface'])
        canvas_container.pack(fill=tk.BOTH, expand=True, padx=25, pady=(0, 25))
        
        self.canvas = tk.Canvas(canvas_container, width=700, height=550,
                               bg=self.colors['light'], highlightthickness=2,
                               highlightbackground=self.colors['primary'])
        
        scrollbar = tk.Scrollbar(canvas_container, orient=tk.VERTICAL, 
                               command=self.canvas.yview, width=20)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.canvas.bind('<Configure>', lambda e: self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
    
    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
    def draw_grid(self):
        try:
            self.canvas.delete('all')
            size = 60
            x_start, y_start = 50, 50
            
            # Baby Pink
            color_babypink = "#FFC0CB"
            color_babypink_light = "#FFD1D1"
            
            for row in range(self.game_state.height):
                for col in range(self.game_state.width):
                    x = x_start + col * size
                    y = y_start + row * size
                    
                    self.canvas.create_rectangle(x, y, x + size, y + size,
                                                 fill=color_babypink, 
                                                 outline=self.colors['muted'], width=1)
                    
                    if (row + col) % 2 == 0:
                        self.canvas.create_rectangle(x, y, x + size, y + size,
                                                     fill=color_babypink_light, outline='')
                        
            for col in range(self.game_state.width):
                x = x_start + col * size
                y = y_start + self.game_state.finish_row * size
                for i in range(0, size, 10):
                    color = '#000000' if (col + i // 10) % 2 == 0 else '#FFFFFF'
                    self.canvas.create_rectangle(x + i, y, x + i + 10, y + 10, fill=color, outline='')
                self.canvas.create_text(x + size//2, y + size//2, text='🏁',
                                       font=('Arial', 20), fill=self.colors['dark'])
            
            # Draw bonuses
            for row, col, points in self.game_state.bonus_cells:
                if (row, col) not in self.game_state.collected_bonuses:
                    x = x_start + col * size
                    y = y_start + row * size
                    color = self.colors['success'] if points == 5 else self.colors['accent'] if points == 3 else self.colors['warning']
                    
                    self.canvas.create_oval(x + size//4, y + size//4, x + (size*3)//4, y + (size*3)//4,
                                           fill=color, outline='white', width=2)
                    self.canvas.create_text(x + size//2, y + size//2, text=f"+{points}",
                                           font=('Segoe UI', 10, 'bold'), fill='white')
                        
            # Draw obstacles (Dark Black)
            for row in range(self.game_state.height):
                for col in range(self.game_state.width):
                    if self.game_state.grid[row, col] == 1:
                        x = x_start + col * size
                        y = y_start + row * size
                        self.canvas.create_rectangle(x + 4, y + 4, x + size - 4, y + size - 4,
                                                     fill=self.colors['dark'], outline='#000000', width=2)
                        self.canvas.create_text(x + size//2, y + size//2, text='🧱',
                                               font=('Arial', 16), fill='white')
            
            # Draw Girl (Human) and Robot (AI)
            self.draw_player(x_start, y_start, self.game_state.player_pos, self.colors['primary'], '👧 YOU', size)
            self.draw_player(x_start, y_start, self.game_state.ai_pos, self.colors['danger'], '🤖 AI', size)
            
            # Draw dynamic obstacles
            for obs_row, obs_col in self.game_state.dynamic_obstacles:
                x = x_start + obs_col * size
                y = y_start + obs_row * size
                self.canvas.create_rectangle(x + 2, y + 2, x + size - 2, y + size - 2,
                                             fill=self.colors['danger'], outline=self.colors['dark'], width=3)
                self.canvas.create_text(x + size//2, y + size//2, text='⚡',
                                       font=('Arial', 16), fill='white')
                
            self.canvas.configure(scrollregion=self.canvas.bbox('all'))
        except tk.TclError:
            pass # Handle error if canvas is destroyed
        except AttributeError:
            # This can happen if the game_state.py is *still* the wrong one
            # But the new file will fix this.
            pass

    def draw_player(self, x_start, y_start, pos, color, label, size):
        row, col = pos
        x = x_start + col * size + size//2
        y = y_start + row * size + size//2
        radius = size//3
        
        for r in [radius + 8, radius + 6, radius + 4, radius + 2]:
            self.canvas.create_oval(x-r, y-r, x+r, y+r, fill='', outline=color, width=2)
            
        self.canvas.create_oval(x-radius, y-radius, x+radius, y+radius,
                               fill=color, outline='white', width=3)
        
        emoji, text = label.split(' ', 1)
        self.canvas.create_text(x, y-2, text=emoji, font=('Arial', 16))
        self.canvas.create_text(x, y + radius + 15, text=text,
                               font=('Segoe UI', 9, 'bold'), fill=color)

    def update_display(self):
        """Updates all labels and redraws the grid."""
        try:
            self.stats_labels['turn'].config(text=str(self.game_state.turn_counter))
            self.stats_labels['player_score'].config(text=str(self.game_state.player_score))
            self.stats_labels['ai_score'].config(text=str(self.game_state.ai_score))
            
            if self.ai_is_thinking:
                self.stats_labels['strategy'].config(text="Thinking...", fg=self.colors['warning'])
            else:
                self.stats_labels['strategy'].config(text=self.current_strategy.capitalize(), fg=self.colors['secondary'])
                
            self.draw_grid()
        except tk.TclError:
            pass # Handle error if window is closing

    def make_player_move(self, move):
        """Handles the human player's move."""
        if not self.waiting_for_input or self.game_state.game_over or self.game_state.current_player != "human":
            return
        
        try:
            self.waiting_for_input = False
            
            self.sound_manager.play("move")
            
            self.last_move_result = self.game_state.move_player(move)
            self.game_state.switch_turn()
            self.update_display()
            
            if self.game_state.game_over:
                self.show_game_over_dialog()
            else:
                self.start_ai_move()
        
        except Exception as e:
            print(f"Error during player move: {e}")
            traceback.print_exc()
            self.waiting_for_input = True

    def start_ai_move(self):
        """Starts the AI's thinking process in a separate thread."""
        if self.game_state.game_over or self.game_state.current_player != "ai":
            return
        
        self.ai_is_thinking = True
        self.update_display()
        print(f"AI is thinking using {self.current_strategy}...")

        strategy_to_use = str(self.current_strategy)
        threading.Thread(
            target=self._calculate_ai_move,
            args=(strategy_to_use,),
            daemon=True
        ).start()

    def _calculate_ai_move(self, strategy: str):
        """
        [WORKER THREAD] Performs the heavy AI calculation.
        This uses a deep copy of the game state to prevent freezes.
        """
        result = None
        try:
            # Create a "photocopy" of the game state
            game_state_copy = copy.deepcopy(self.game_state)
            
            # Create a new, temporary AI agent to think with this copy
            temp_ai_agent = self.ai_agent_class(game_state_copy) 
            
            # This is the slow part! Runs on the copy.
            ai_move, ai_info = temp_ai_agent.make_move(strategy)
            
            result = {"success": True, "move": ai_move, "info": ai_info}

        except Exception as e:
            print("="*60)
            print(f"CRITICAL ERROR in AI strategy '{strategy}': {e}")
            traceback.print_exc()
            print("AI move failed. A random move (1 'Forward') will be used.")
            print("="*60)
            result = {"success": False, "move": 1, "info": {"error": str(e)}}
        finally:
            if self.ai_is_thinking: # Check if game was restarted
                self.ai_queue.put(result)

    def start_queue_checker(self):
        """Starts the loop to check the AI queue for results."""
        self.root.after(100, self.check_ai_queue)

    def check_ai_queue(self):
        """
        [MAIN THREAD] Checks the queue for a result from the AI thread.
        """
        try:
            result: Dict[str, Any] = self.ai_queue.get(block=False)
            
            print("AI has made a decision.")
            self.ai_is_thinking = False
            
            if result.get("success"):
                ai_move = result["move"]
                self.last_ai_decision = result["info"]
            else:
                ai_move = 1 # Default to 'forward' on error
                self.last_ai_decision = result["info"]

            try:
                self.sound_manager.play("move")
                self.game_state.move_ai(ai_move) 
                self.game_state.switch_turn()
            except Exception as e:
                print(f"Error applying AI move: {e}")
                traceback.print_exc()
            
            self.update_display()
            
            if self.game_state.game_over:
                self.show_game_over_dialog()
            else:
                self.waiting_for_input = True 

        except queue.Empty:
            pass # AI is still thinking
        except Exception as e:
            # Handle errors if window is closed while checking
            if "application has been destroyed" not in str(e):
                print(f"Error in queue checker: {e}")
                traceback.print_exc()
        finally:
            try:
                self.root.after(100, self.check_ai_queue)
            except tk.TclError:
                pass # Window was destroyed

    def set_strategy(self, strategy):
        """Sets the AI strategy for the next move."""
        if self.ai_is_thinking:
            print(f"Cannot change strategy while AI is thinking.")
            return
        self.current_strategy = strategy
        print(f"AI Strategy set to: {strategy.upper()}")
        self.update_display() 

    def restart_game(self):
        """Restarts the game."""
        
        if self.ai_is_thinking:
            print("Restarting... (Interrupting AI)")
            self.ai_is_thinking = False # Tell thread to not put result in queue
            # Clear queue
            while not self.ai_queue.empty():
                try:
                    self.ai_queue.get(block=False)
                except queue.Empty:
                    break
        
        original_bg = self.restart_btn.cget('bg')
        self.restart_btn.config(bg=self.colors['success'], text="RESTARTING...")
        self.root.update()
        
        self.game_state = GameState(height=12, width=12)
        self.waiting_for_input = True
        self.last_ai_decision = None
        
        self.update_display()
        
        self.root.after(500, lambda: self.restart_btn.config(
            bg=original_bg, text="🔄 RESTART"))
        self.root.focus_set()

    def show_game_over_dialog(self):
        winner = self.game_state.winner
        
        if winner == "Human":
            self.sound_manager.play("cheer")
            message = "🎉 YOU WON! 🎉"
            submsg = f"Your Score: {self.game_state.player_score} | AI Score: {self.game_state.ai_score}"
            color = self.colors['success']
        elif winner == "AI":
            self.sound_manager.play("cry")
            message = "🤖 AI WINS 🤖"
            submsg = f"AI Score: {self.game_state.ai_score} | Your Score: {self.game_state.player_score}"
            color = self.colors['danger']
        else:
            message = "🤝 IT'S A TIE! 🤝"
            submsg = f"Both players scored {self.game_state.player_score}!"
            color = self.colors['warning']

        tie_break_note = ""
        if (self.game_state.player_score == self.game_state.ai_score):
            if self.game_state.winner == "Human":
                tie_break_note = "You won the tie-break by finishing in fewer moves."
            elif self.game_state.winner == "AI":
                tie_break_note = "The AI won the tie-break by finishing in fewer moves."
            
        dialog = tk.Toplevel(self.root)
        dialog.title("Game Over")
        dialog.geometry("450x300")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.configure(bg=self.colors['surface'])
        
        try:
            x = self.root.winfo_x() + (self.root.winfo_width() // 2) - (450 // 2)
            y = self.root.winfo_y() + (self.root.winfo_height() // 2) - (300 // 2)
            dialog.geometry(f"+{x}+{y}")
        except tk.TclError:
            pass # Main window might be gone
        
        content = tk.Frame(dialog, bg=self.colors['surface'])
        content.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
        
        tk.Label(content, text=message.split(' ')[0], font=('Segoe UI', 48),
                bg=self.colors['surface']).pack(pady=10)
        
        tk.Label(content, text=message, font=('Segoe UI', 20, 'bold'),
                bg=self.colors['surface'], fg=color).pack()
        
        details = submsg
        if tie_break_note:
            details += f"\n{tie_break_note}"
        tk.Label(content, text=details, font=('Segoe UI', 12),
                bg=self.colors['surface'], fg=self.colors['muted']).pack(pady=10)
        
        btn_frame = tk.Frame(content, bg=self.colors['surface'])
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="🔄 Play Again", font=('Segoe UI', 12, 'bold'),
                 bg=self.colors['primary'], fg='white', padx=20, pady=10,
                 command=lambda: [dialog.destroy(), self.restart_game()],
                 cursor='hand2', relief=tk.RAISED, bd=3).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="❌ Exit", font=('Segoe UI', 12, 'bold'),
                 bg=self.colors['muted'], fg='white', padx=20, pady=10,
                 command=self.on_closing,
                 cursor='hand2', relief=tk.RAISED, bd=3).pack(side=tk.LEFT, padx=10)

    def run(self):
        """Starts the Tkinter main event loop."""
        self.root.mainloop()

# This allows the file to be run directly or imported by main.py
if __name__ == "__main__":
    game_ui = ScoreBasedGameTk()
    game_ui.run()