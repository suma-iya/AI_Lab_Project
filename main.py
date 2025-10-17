import sys
import os
import game_ui_tk


# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from game_ui_tk import ScoreBasedGameTk
except ImportError:
    print("Error: game_ui_tk.py not found. Make sure all files are in the same directory.")
    sys.exit(1)

def main():
    """Main entry point for the Score-Based Adversarial Grid Game."""
    print("=" * 70)
    print("SCORE-BASED ADVERSARIAL GRID GAME - HUMAN vs AI")
    print("=" * 70)
    print()
    print("Game Objectives:")
    print("• Maximize your score by making smart moves")
    print("• Collect bonus cells for extra points")
    print("• Avoid obstacles that cost points and turns")
    print("• Block your opponent's movement paths")
    print("• Unlimited moves: race to the finish while maximizing score")
    print()
    print("Controls:")
    print("• A/←: Move Left")
    print("• W/↑: Move Forward")
    print("• D/→: Move Right")
    print("• S/↓: Move Back")
    print("• H/F/V/M/P: Switch AI strategy (Heuristic/Fuzzy/Adversarial/Minimax/Pathfinding)")
    print("• R/F5: Restart game")
    print()
    print("Scoring System:")
    print("• +1 point for each valid move")
    print("• Bonuses: +2/+3/+5 points and jump forward by that amount")
    print("• Obstacles: −2 points and pushed back 2 rows")
    print("• Dynamic obstacles can appear during gameplay")
    print("• Winner: Highest score; tie-breaker is fewest moves to finish")
    print()
    print("AI Strategies:")
    print("• Heuristic Search: Focuses on score maximization and bonus collection")
    print("• Adversarial Search: Predicts your moves and tries to block/outcompete you")
    print("• Fuzzy Logic: Dynamic risk assessment based on game state")
    print("• Minimax AI: Calculates maximum possible score using minimax algorithm")
    print("• Pathfinding AI: Uses A* pathfinding with minimax to find optimal route to finish")
    print()
    print("Starting game...")
    print("=" * 70)
    
    try:
        # Create and run the game
        game = ScoreBasedGameTk()
        game.run()
    except KeyboardInterrupt:
        print("\nGame interrupted by user.")
    except Exception as e:
        print(f"\nError running game: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()