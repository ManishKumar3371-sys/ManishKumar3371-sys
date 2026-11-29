import chess
import chess.svg
import os
import re
import json
import urllib.request
import urllib.parse

REPO = os.environ.get('GITHUB_REPOSITORY', 'ManishKumar3371-sys/ManishKumar3371-sys')
STATE_FILE = 'chess_state.txt'
SVG_FILE = 'chess_board.svg'
README_FILE = 'README.md'


def get_board():
    try:
        with open(STATE_FILE, 'r') as f:
            return chess.Board(f.read().strip())
    except Exception:
        return chess.Board()


def save_board(board):
    with open(STATE_FILE, 'w') as f:
        f.write(board.fen())


def render_svg(board, last_move=None):
    svg = chess.svg.board(
        board,
        size=400,
        lastmove=last_move,
        colors={
            'square light': '#f0d9b5',
            'square dark': '#b58863',
            'margin': '#212121',
            'coord': '#e8e8e8',
        }
    )
    with open(SVG_FILE, 'w') as f:
        f.write(svg)


def move_url(uci):
    title = urllib.parse.quote(f'chess: move {uci}')
    body = urllib.parse.quote(f'I want to play `{uci}` ♟️')
    return f'https://github.com/{REPO}/issues/new?title={title}&body={body}'


def reset_url():
    return f'https://github.com/{REPO}/issues/new?title={urllib.parse.quote("chess: reset")}&body={urllib.parse.quote("Please reset the chess board.")}'


def build_move_links(board):
    moves = sorted(board.legal_moves, key=lambda m: board.san(m))
    rows = []
    for move in moves:
        san = board.san(move)
        rows.append(f'[{san}]({move_url(move.uci())})')
    return ' · '.join(rows)


def build_chess_section(board, last_move_san=None, last_player=None):
    turn = 'White ♙' if board.turn == chess.WHITE else 'Black ♟️'

    if board.is_checkmate():
        winner = 'Black ♟️' if board.turn == chess.WHITE else 'White ♙'
        status = f'🏁 **Checkmate! {winner} wins!**'
        moves_block = f'[🔄 Start New Game]({reset_url()})'
    elif board.is_stalemate() or board.is_insufficient_material():
        status = '🤝 **Draw! Game over.**'
        moves_block = f'[🔄 Start New Game]({reset_url()})'
    elif board.is_check():
        status = f'⚠️ **{turn} is in CHECK!** Pick a move below:'
        moves_block = build_move_links(board)
    else:
        status = f'🎯 **{turn}\'s turn** — pick a move below to play!'
        moves_block = build_move_links(board)

    last_move_line = ''
    if last_move_san and last_player:
        last_move_line = f'\n> 🎯 Last move: **@{last_player}** played `{last_move_san}`\n'

    return f"""## ♟️ Play Chess With Me!

<p align="center">
  <img src="chess_board.svg" width="420" alt="Live Chess Board" />
</p>
{last_move_line}
{status}

<details>
<summary>📋 Click to see all valid moves</summary>
<br/>

{moves_block}

</details>

> [🔄 Reset Board]({reset_url()}) &nbsp;|&nbsp; ♟️ Click any move above to challenge me!"""


def update_readme(board, last_move_san=None, last_player=None):
    with open(README_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    new_section = build_chess_section(board, last_move_san, last_player)
    pattern = r'## ♟️ Play Chess With Me!.*?(?=\n---|\n## |\Z)'
    updated = re.sub(pattern, new_section, content, flags=re.DOTALL)

    with open(README_FILE, 'w', encoding='utf-8') as f:
        f.write(updated)


def github_api(method, path, data=None):
    token = os.environ.get('GITHUB_TOKEN', '')
    url = f'https://api.github.com/repos/{REPO}/{path}'
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header('Authorization', f'token {token}')
    req.add_header('Accept', 'application/vnd.github.v3+json')
    req.add_header('Content-Type', 'application/json')
    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print(f'GitHub API error: {e}')


def close_issue(number, comment):
    github_api('POST', f'issues/{number}/comments', {'body': comment})
    github_api('PATCH', f'issues/{number}', {'state': 'closed'})


def main():
    title = os.environ.get('ISSUE_TITLE', '')
    number = os.environ.get('ISSUE_NUMBER', '')
    user = os.environ.get('ISSUE_USER', 'anonymous')

    board = get_board()

    # --- Reset ---
    if re.search(r'chess:\s*reset', title, re.IGNORECASE):
        board = chess.Board()
        save_board(board)
        render_svg(board)
        update_readme(board)
        if number:
            close_issue(number, f'♟️ Board reset by **@{user}**! A fresh game starts now. Check the [profile README](https://github.com/{REPO}).')
        return

    # --- Move ---
    m = re.search(r'chess:\s*move\s+([a-h][1-8][a-h][1-8][qrbnQRBN]?)', title, re.IGNORECASE)
    if not m:
        if number:
            close_issue(number, '❌ Invalid format. Use: `chess: move e2e4` (UCI notation)')
        return

    uci = m.group(1).lower()
    try:
        move = chess.Move.from_uci(uci)
        if move not in board.legal_moves:
            if number:
                close_issue(number, f'❌ Illegal move `{uci}`. Please pick a valid move from the README.')
            return

        san = board.san(move)
        board.push(move)
        save_board(board)
        render_svg(board, last_move=move)
        update_readme(board, san, user)

        if number:
            close_issue(number, f'✅ **@{user}** played `{san}`! Board updated. [View game →](https://github.com/{REPO})')

    except Exception as e:
        if number:
            close_issue(number, f'❌ Error: `{e}`')
        raise


if __name__ == '__main__':
    main()
