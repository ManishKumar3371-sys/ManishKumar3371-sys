"""Run once on GitHub Actions to generate the initial chess_board.svg."""
import chess
import chess.svg

board = chess.Board()
svg = chess.svg.board(
    board,
    size=400,
    colors={
        'square light': '#f0d9b5',
        'square dark':  '#b58863',
        'margin':       '#212121',
        'coord':        '#e8e8e8',
    }
)
with open('chess_board.svg', 'w') as f:
    f.write(svg)
print('chess_board.svg written.')
