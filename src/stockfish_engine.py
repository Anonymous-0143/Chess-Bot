from stockfish import Stockfish
import os

class StockfishEngine:
    """
    Wrapper for the Stockfish chess engine to analyze FEN positions.
    """
    def __init__(self, stockfish_path="stockfish.exe", depth=15):
        self.stockfish_path = stockfish_path
        self.depth = depth
        self.engine = None
        self._initialize_engine()

    def _initialize_engine(self):
        """Initializes the Stockfish engine if the executable is found."""
        if not os.path.exists(self.stockfish_path):
            print(f"Warning: Stockfish executable not found at {self.stockfish_path}")
            return
            
        try:
            self.engine = Stockfish(path=self.stockfish_path, depth=self.depth)
        except Exception as e:
            print(f"Failed to initialize Stockfish: {e}")

    def analyze_position(self, fen):
        """
        Analyzes the given FEN position and returns the best move, evaluation, and top 3 moves.
        
        Args:
            fen (str): The FEN string to analyze.
            
        Returns:
            dict: Analysis results containing 'best_move', 'evaluation', and 'top_moves'.
        """
        if not self.engine:
            return {
                "best_move": None,
                "evaluation": "Engine not loaded",
                "top_moves": []
            }
            
        if not self.engine.is_fen_valid(fen):
            return {
                "best_move": None,
                "evaluation": "Invalid FEN",
                "top_moves": []
            }

        # Self-healing block: attempt analysis, restart engine if it has crashed
        try:
            self.engine.set_fen_position(fen)
            best_move = self.engine.get_best_move()
            evaluation = self.engine.get_evaluation()
            top_moves_raw = self.engine.get_top_moves(3)
        except Exception as e:
            print(f"Stockfish engine error: {e}. Re-initializing engine...")
            self._initialize_engine()
            if not self.engine:
                return {
                    "best_move": None,
                    "evaluation": "Engine crashed and failed to restart",
                    "top_moves": []
                }
            try:
                self.engine.set_fen_position(fen)
                best_move = self.engine.get_best_move()
                evaluation = self.engine.get_evaluation()
                top_moves_raw = self.engine.get_top_moves(3)
            except Exception as e2:
                print(f"Stockfish crashed again after restart: {e2}")
                return {
                    "best_move": None,
                    "evaluation": "Engine crashed twice",
                    "top_moves": []
                }
        
        # Format evaluation
        eval_str = "0.0"
        if evaluation["type"] == "cp":
            eval_str = f"{evaluation['value'] / 100.0:+.2f}"
        elif evaluation["type"] == "mate":
            eval_str = f"M{evaluation['value']}"
            
        # Format top moves
        top_moves = []
        for i, move_data in enumerate(top_moves_raw):
            move_eval = ""
            if move_data.get("Centipawn") is not None:
                move_eval = f"{move_data['Centipawn'] / 100.0:+.2f}"
            elif move_data.get("Mate") is not None:
                move_eval = f"M{move_data['Mate']}"
                
            top_moves.append({
                "move": move_data["Move"],
                "eval": move_eval
            })
            
        return {
            "best_move": best_move,
            "evaluation": eval_str,
            "top_moves": top_moves
        }
