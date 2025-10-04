
import tkinter as tk
from tkinter import messagebox
from game_state import GameState
from ai_strategies import AIAgent

class HillClimbingGameTk:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Hill Climbing - Human vs AI")
        self.root.geometry("1400x900")
        self.root.configure(bg='#1a1a2e')
        
        self.game_state = GameState()
        self.ai_agent = AIAgent(self.game_state)
        self.current_strategy = "fuzzy"
        self.waiting_for_input = True
        self.last_ai_decision = None
        
        self.setup_ui()
        self.update_display()
        
        self.root.bind('1', lambda e: self.make_player_move(0))
        self.root.bind('2', lambda e: self.make_player_move(1))
        self.root.bind('3', lambda e: self.make_player_move(2))
        self.root.bind('r', lambda e: self.restart_game())
    
    def setup_ui(self):
        main = tk.Frame(self.root, bg='#1a1a2e')
        main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Left sidebar
        sidebar = tk.Frame(main, bg='#16213e', width=300)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 20))
        sidebar.pack_propagate(False)
        
        tk.Label(sidebar, text="HILL CLIMBING", font=('Arial', 24, 'bold'),
                bg='#16213e', fg='white').pack(pady=20)
        
        # Stats
        stats_frame = tk.Frame(sidebar, bg='#0f3460')
        stats_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(stats_frame, text="STATS", font=('Arial', 12, 'bold'),
                bg='#0f3460', fg='white').pack(pady=10)
        
        self.stats_labels = {}
        for key, label in [('turn', 'Turn'), ('player_moves', 'Your Moves'), 
                          ('ai_moves', 'AI Moves')]:
            row = tk.Frame(stats_frame, bg='#0f3460')
            row.pack(fill=tk.X, padx=10, pady=5)
            tk.Label(row, text=label, bg='#0f3460', fg='#aaa',
                    font=('Arial', 10)).pack(side=tk.LEFT)
            self.stats_labels[key] = tk.Label(row, text='0', bg='#0f3460',
                                             fg='white', font=('Arial', 10, 'bold'))
            self.stats_labels[key].pack(side=tk.RIGHT)
        
        # Strategy buttons
        tk.Label(sidebar, text="AI STRATEGY", font=('Arial', 12, 'bold'),
                bg='#16213e', fg='white').pack(pady=(20, 10))
        
        self.strategy_buttons = {}
        for key, text in [('heuristic', 'Heuristic'), ('adversarial', 'Adversarial'),
                         ('fuzzy', 'Fuzzy Logic')]:
            btn = tk.Button(sidebar, text=text, font=('Arial', 11),
                          command=lambda k=key: self.set_strategy(k),
                          bg='#0f3460', fg='white', relief=tk.FLAT,
                          cursor='hand2', padx=20, pady=10)
            btn.pack(fill=tk.X, padx=20, pady=5)
            self.strategy_buttons[key] = btn
        
        self.update_strategy_buttons()
        
        # Main area
        center = tk.Frame(main, bg='#1a1a2e')
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Canvas
        canvas_frame = tk.Frame(center, bg='#16213e')
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        tk.Label(canvas_frame, text="CLIMBING WALL", font=('Arial', 16, 'bold'),
                bg='#16213e', fg='white').pack(pady=15)
        
        self.canvas = tk.Canvas(canvas_frame, width=600, height=550,
                               bg='#0f3460', highlightthickness=0)
        self.canvas.pack(padx=20, pady=(0, 20))
        
        # Move buttons
        btn_frame = tk.Frame(center, bg='#16213e')
        btn_frame.pack(fill=tk.X)
        
        tk.Label(btn_frame, text="YOUR MOVE", font=('Arial', 14, 'bold'),
                bg='#16213e', fg='white').pack(pady=15)
        
        buttons = tk.Frame(btn_frame, bg='#16213e')
        buttons.pack(pady=20)
        
        self.move_buttons = []
        for i, text in enumerate(['LEFT', 'STRAIGHT', 'RIGHT']):
            frame = tk.Frame(buttons, bg='#16213e')
            frame.pack(side=tk.LEFT, padx=15)
            
            btn = tk.Button(frame, text=text, font=('Arial', 13, 'bold'),
                          bg='#3a86ff', fg='white', width=12, height=2,
                          relief=tk.RAISED, bd=4, cursor='hand2',
                          command=lambda m=i: self.make_player_move(m))
            btn.pack()
            
            info = tk.Label(frame, text='...', font=('Arial', 10),
                          bg='#16213e', fg='#aaa')
            info.pack(pady=8)
            
            self.move_buttons.append((btn, info))
    
    def draw_wall(self):
        self.canvas.delete('all')
        size = 45
        x_start, y_start = 50, 40
        
        # Finish
        self.canvas.create_rectangle(x_start, y_start - 5,
                                    x_start + self.game_state.width * size, y_start,
                                    fill='#06d6a0', outline='')
        self.canvas.create_text(x_start + 60, y_start - 15,
                               text='FINISH', font=('Arial', 10, 'bold'),
                               fill='#06d6a0')
        
        # Grid
        wall_y = y_start + 20
        for row in range(self.game_state.height):
            for col in range(self.game_state.width):
                x = x_start + col * size
                y = wall_y + row * size
                
                self.canvas.create_rectangle(x, y, x + size, y + size,
                                            fill='#16213e', outline='#0f3460', width=2)
                
                if self.game_state.wall[row, col] == 1:
                    self.canvas.create_rectangle(x + 5, y + 5,
                                                x + size - 5, y + size - 5,
                                                fill='#ef476f', outline='')
                    self.canvas.create_text(x + size//2, y + size//2,
                                          text='X', font=('Arial', 18, 'bold'),
                                          fill='white')
        
        # Players - DRAW LAST SO THEY'RE ON TOP
        self.draw_player(x_start, wall_y, self.game_state.player_pos, '#3a86ff', 'YOU')
        self.draw_player(x_start, wall_y, self.game_state.ai_pos, '#b388ff', 'AI')
        
        # Start
        start_y = wall_y + self.game_state.height * size + 20
        self.canvas.create_rectangle(x_start, start_y,
                                    x_start + self.game_state.width * size, start_y + 4,
                                    fill='#ffd60a', outline='')
        self.canvas.create_text(x_start + 60, start_y + 15,
                               text='START', font=('Arial', 10, 'bold'),
                               fill='#ffd60a')
    
    def draw_player(self, x_start, y_start, pos, color, label):
        row, col = pos
        x = x_start + col * 45 + 22
        y = y_start + row * 45 + 22
        
        # Multiple circles for glow
        for r in [20, 18, 16]:
            self.canvas.create_oval(x-r, y-r, x+r, y+r,
                                   fill=color if r==16 else '',
                                   outline=color, width=3 if r==16 else 1)
        
        self.canvas.create_text(x, y, text=label,
                               font=('Arial', 8, 'bold'), fill='white')
    
    def update_display(self):
        self.stats_labels['turn'].config(text=str(self.game_state.turn_counter))
        self.stats_labels['player_moves'].config(text=str(self.game_state.player_moves))
        self.stats_labels['ai_moves'].config(text=str(self.game_state.ai_moves))
        
        for i, (btn, info) in enumerate(self.move_buttons):
            obs = self.game_state.get_obstacles_ahead(self.game_state.player_pos, i)
            info.config(text=f'{obs} obstacles' if obs > 0 else 'Clear')
            btn.config(state=tk.NORMAL if self.waiting_for_input else tk.DISABLED)
        
        self.draw_wall()
    
    def make_player_move(self, move):
        if not self.waiting_for_input or self.game_state.game_over:
            return
        
        self.waiting_for_input = False
        self.game_state.move_player(move)
        self.update_display()
        
        if not self.game_state.game_over:
            self.root.after(500, self.make_ai_move)
        else:
            self.show_game_over()
    
    def make_ai_move(self):
        if self.game_state.game_over:
            return
        
        move, info = self.ai_agent.make_move(self.current_strategy)
        self.last_ai_decision = info
        self.game_state.move_ai(move)
        self.game_state.turn_counter += 1
        self.waiting_for_input = True
        self.update_display()
        
        if self.game_state.game_over:
            self.show_game_over()
    
    def set_strategy(self, strategy):
        self.current_strategy = strategy
        self.update_strategy_buttons()
    
    def update_strategy_buttons(self):
        for key, btn in self.strategy_buttons.items():
            if key == self.current_strategy:
                btn.config(bg='#3a86ff', fg='white')
            else:
                btn.config(bg='#0f3460', fg='white')
    
    def restart_game(self):
        self.game_state = GameState()
        self.ai_agent = AIAgent(self.game_state)
        self.waiting_for_input = True
        self.last_ai_decision = None
        self.update_display()
    
    def show_game_over(self):
        winner = self.game_state.winner
        msg = "You won!" if winner == "Human" else "AI wins!"
        if messagebox.askyesno("Game Over", f"{msg}\n\nPlay again?"):
            self.restart_game()
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    game = HillClimbingGameTk()
    game.run()
