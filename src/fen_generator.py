class FENGenerator:
    """
    Converts a dictionary of piece placements into standard FEN notation.
    """
    def __init__(self):
        self.piece_map = {
            "white_pawn": "P",
            "white_knight": "N",
            "white_bishop": "B",
            "white_rook": "R",
            "white_queen": "Q",
            "white_king": "K",
            "black_pawn": "p",
            "black_knight": "n",
            "black_bishop": "b",
            "black_rook": "r",
            "black_queen": "q",
            "black_king": "k"
        }
        self.files = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
        self.ranks = ['8', '7', '6', '5', '4', '3', '2', '1']

    def generate_fen(self, piece_dict, turn="w"):
        """
        Converts the piece dictionary into a FEN string.
        
        Args:
            piece_dict (dict): Mapping of square (e.g., "A1") to piece name.
            turn (str): "w" for white to move, "b" for black to move.
            
        Returns:
            str: The valid FEN string.
        """
        fen_rows = []
        for rank in self.ranks:
            empty_count = 0
            row_str = ""
            for file in self.files:
                square = f"{file}{rank}"
                if square in piece_dict:
                    if empty_count > 0:
                        row_str += str(empty_count)
                        empty_count = 0
                    piece_name = piece_dict[square]
                    row_str += self.piece_map.get(piece_name, "?")
                else:
                    empty_count += 1
            
            if empty_count > 0:
                row_str += str(empty_count)
            fen_rows.append(row_str)
            
        piece_placement = "/".join(fen_rows)
        # Defaulting castling, en passant, halfmove, and fullmove to simple values
        # as a static image doesn't provide these details
        return f"{piece_placement} {turn} - - 0 1"
