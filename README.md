# wordle-strategies

Simulations comparing Wordle solving strategies, in Rust.

Plan, results summaries and write-ups: [BookStack wiki](https://wiki.jamwheeler.com/books/wordle-strategies)

## Usage

```sh
cargo run --release                 # run the default (entropy) strategy on every answer
cargo run --release -- entropy      # name a strategy explicitly
cargo run --release -- play crane   # show one game
cargo run --release -- endgame      # does 'most common candidate' win? (needs data/zipf.txt)
cargo test --release                # feedback-pattern tests
```

Results go to `results/<strategy>.csv` (every game) and `results/<strategy>_summary.txt`.

## Word lists

`data/answers.txt` (2,309 answers) and `data/allowed.txt` (12,953 allowed guesses) are from
[3Blue1Brown's Wordle video repo](https://github.com/3b1b/videos/tree/master/_2022/wordle/data).

## Strategies

| name | idea | avg guesses | fails |
|---|---|---|---|
| `entropy` | Greedy: each turn, guess the word (from all allowed guesses) that maximizes Shannon entropy of the feedback over remaining answers; ties prefer possible answers; with ≤2 left, guess a candidate. | 3.4643 | 0 |

Other strategies: `commonN` / `randomN` (entropy, then most common / random candidate once N or fewer remain),
`poolcommonZ` / `poolrandomZ` (human-style, no answer list: guess a consistent word with Zipf >= Z, most common or random).
`data/zipf.txt` comes from `python3 analysis/frequency.py` (needs `pip install wordfreq lemminflect scipy matplotlib`).
Human-strategy model: `cargo run --release -- human --opening A --reuse N --first trace --vocab 5000 --handoff 20 --endpool vocab --sequence 4` (see `analysis/RESULTS_HUMAN.md`, `analysis/run_human.sh`).
Analyses: `analysis/RESULTS.md` (root forms, NYT-added answers), `analysis/RESULTS_FREQUENCY.md` (word frequency).

## Adding a strategy

Implement `wordle::Strategy` (`choose(game, history, candidates) -> guess index`) in
`src/strategies.rs` and register it in `make_strategy` in `src/main.rs`.
