# Square One · Task 2 chess bot

## Interface

Call `get_move(fen: str) -> str` in `bot.py` with a standard, nonterminal chess FEN. It returns one lowercase UCI move for the active side, including a promotion suffix when applicable. The bot uses only Python's standard library. The requirements file contains a comment only.

## How the bot chooses a move

1. **Generate legal moves.** A border of sentinel squares around the board simplifies movement along files and diagonals. The bot applies a candidate to a copy of the board, updates castling rights and en passant, then rejects it if the moving king is attacked. Castling also requires a safe starting square and transit square.
2. **Secure a fallback.** Choose a verified legal candidate before searching. Return immediately on a forced move or a mate in one.
3. **Look ahead.** Iterative deepening increases the search one ply at a time. Negamax reverses the score when the player changes. Alpha-beta cutoffs skip alternatives that cannot improve the current choice. Captures, promotions and moves that caused earlier cutoffs are considered first.
4. **Spend time on close decisions.** The first child receives a full search. Later children get a narrow probe and are searched again when necessary. Late quiet moves can receive a shallower probe. A hypothetical pass is used only for pruning eligible branches, never as a returned move. At a leaf the bot follows captures, promotions and forced replies to check, with a depth cap.
5. **Evaluate.** Piece values and square bonuses favour development, king shelter, bishop pairs, open rook files and passed pawns. Lower remaining material shifts the emphasis towards king activity and pawn advancement.
6. **Respect the clock.** Each call starts a fresh search with a 0.72-second internal budget. If time expires during a deeper iteration, the bot keeps the last completed choice. A wall-clock deadline leaves some allowance for scheduling delays.

The bot examines reversible cycles along its current line. A FEN alone cannot reveal previous occurrences in the real game. The tournament controller adjudicates repetition and draw claims. Selective search can miss long combinations.

## Data and attribution

No model was trained. The evaluation constants are hand-designed and no weights file is needed. All moves are computed on demand. There are no external chess engines, network calls, subprocesses, opening books, endgame tablebases or tables keyed by board position.

The IITG.ai starter supplied the function signature and UCI contract. The random placeholder was replaced by an original implementation. ChatGPT assisted with implementation, explanation and local testing. No third-party move-generation or search code was incorporated.

## Local checks

Run these commands in the folder containing `bot.py` after extracting the archive.

```sh
python -B -c "from bot import get_move; print(get_move('7k/5Q2/6K1/8/8/8/8/8 w - - 0 1'))"
python -B -c "from bot import get_move; print(get_move('8/8/8/8/8/8/2k5/K6r w - - 0 1'))"
```

The first position has multiple mating moves. The second has only one legal reply, `a1a2`.

- Legal-move tree counts matched the [Chess Programming Wiki perft references](https://www.chessprogramming.org/Perft_Results) for positions 1 through 6 and the mirror of position 4. Positions 1 and 3 were checked through depth 4 and the rest through depth 3. Only the test positions and reference counts were used for this check.
- Replayed 19,633 recorded plies from 256 distinct games in the competition training CSV. Checked the move coordinates, check flags and recorded mates. The games were used only for testing. The bot has no data-file dependency.
- On the local Windows machine with Python 3.14.7, all 27 timed calls returned legal moves. The slowest took about 0.72 seconds. The official Python 3.11 Docker runtime was unavailable for this test.
- Local practice used four starting lines, both colours and four simple opponents. The bot won eight games each against random play, greedy captures and two-ply and three-ply material minimax. The test harness shortened the bot's budget to 0.03 seconds for the first three opponents and 0.07 seconds for the last. These opponents used the same move generator. The official anchors and tournament conditions may differ.
