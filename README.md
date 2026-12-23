# Square One · Chess rating prediction and chess bot

**Candidate** Ashkan Khan
**Roll number** 260106017

## Task 1

The notebook estimates White and Black Elo from game records. It uses the three CSVs supplied in the IITG.ai competition archive. No player history, external game database or chess engine is needed.

1. Remove exact duplicates. Standardise clocks and outcomes, reconstruct the move count and combine copies of each game only when known fields agree. Leave contradictory exact clocks missing. Strip provisional rating markers and record the flags separately. Exclude four isolated rating codes from the targets.
2. Hold out 20% of complete games with seed 42. Compare a median baseline with ridge regression and small neural networks. Game IDs and provisional flags stay out of the model. All feature statistics that use ratings exclude the game being predicted.
3. Measure development, exchanges, captures, checks and castling separately where appropriate. Opening counts come only from fitting games and exclude a game's own occurrence. The first model uses 69 inputs. The new model adds 32 features based on the typical training-game ratings associated with early moves. Five-fold cross-fitting excludes the entire fold for each training example. Validation and test games use only fitting statistics.
4. Average three networks trained with different seeds. Refit on all 141,921 complete games and write predictions in the order of the supplied template.

### Reproduce Task 1

The local validation experiments used Python 3.14.7 on Windows. With VS Code and the Jupyter extension, open the task1 folder and use an environment containing the packages in requirements.txt. To install them from that folder, run

```sh
python -m pip install -r requirements.txt
```

Place the original `iitg-ai-square-one-chess-elo-prediction.zip` beside the notebook or in a parent directory up to two levels above it. Keep the data archive out of Git. Run `solution.ipynb` from top to bottom in the task1 directory. The last cell regenerates `submission.csv` and checks the ID order, row count and rating values.

### Task 1 validation

These measurements come from separate experiments using the same 28,384 held-out games. Lower mean absolute error (MAE) is better.

| Inputs | MAE in Elo points |
| --- | ---: |
| Median rating for each colour | 246.36 |
| Game details | 242.30 |
| Game details and moves | 197.52 |
| Ridge with game details, moves and openings | 193.93 |
| Single neural network with the same inputs | 183.91 |
| Three networks with extra move patterns | 162.31 |

This is a local model comparison. Test games tend to be longer, so the hidden score may differ. The material features describe exchanges and cannot distinguish a purposeful sacrifice from a mistake. Provisional ratings may introduce noise.

## Task 2

The [chess bot](task2/bot.py) accepts a standard chess FEN and returns a legal UCI move. It uses iterative deepening and alpha-beta search with a 0.72-second internal time budget. Its hand-designed evaluation balances material, piece activity, king safety and pawn structure. No trained weights or third-party packages are required.

See the [bot notes](task2/README.md) for design decisions, sources, examples, limitations and local test results.

## Tools

Python, pandas, NumPy and Matplotlib. ChatGPT assisted with code, analysis and testing.
