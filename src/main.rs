//! Run a strategy against every answer and report stats.
//!
//! Usage: wordle [STRATEGY] [--answers PATH] [--guesses PATH] [--out DIR]
//!        wordle play ANSWER [STRATEGY]      (show one game)

use std::fmt::Write as _;
use std::fs;
use std::time::Instant;
use wordle::strategies::{Endgame, Entropy, EntropyEndgame, Freq, PoolGreedy};
use wordle::*;

/// Strategies: `entropy`, `commonN` (entropy, then guess the most frequent candidate once
/// <= N remain), `randomN` (same but a random candidate; vary with --seed).
fn make_strategy(name: &str, game: &Game, seed: u64) -> Box<dyn Strategy> {
    let endgame = |prefix: &str, mode: Endgame| -> Option<Box<dyn Strategy>> {
        let n: usize = name.strip_prefix(prefix)?.parse().ok()?;
        Some(Box::new(EntropyEndgame::new(Freq::load("data/zipf.txt", game), mode, n, seed)))
    };
    if name == "entropy" {
        return Box::new(Entropy::new());
    }
    // poolcommonZ / poolrandomZ: human-style, no answer list; pool = all words with zipf >= Z.
    for (prefix, mode) in [("poolcommon", Endgame::MostCommon), ("poolrandom", Endgame::Random)] {
        if let Some(z) = name.strip_prefix(prefix).and_then(|z| z.parse::<f32>().ok()) {
            return Box::new(PoolGreedy::new(game, mode, z, seed, "crane"));
        }
    }
    endgame("common", Endgame::MostCommon)
        .or_else(|| endgame("random", Endgame::Random))
        .unwrap_or_else(|| panic!("unknown strategy '{name}' (entropy, commonN, randomN, poolcommonZ, poolrandomZ)"))
}

/// Do all words differ only at one shared position (a rhyme family like _ATCH)?
fn is_family(words: &[Word]) -> bool {
    (0..5).any(|pos| {
        words.iter().all(|w| (0..5).all(|i| i == pos || w[i] == words[0][i]))
    })
}

/// Direct test of "guess the most common remaining candidate": at the first moment the entropy
/// solver has 2-6 candidates left, how often is the true answer the most frequent one?
fn endgame_report(game: &Game) {
    println!("--- Candidate pool = original answer list only (every answer equally likely)");
    endgame_answer_list(game);
    for z in [0.0f32, 2.0] {
        println!("\n--- Candidate pool = all allowed words with Zipf >= {z} (human who doesn't know the answer list)");
        endgame_pool(game, z);
    }
}

/// Same question, but the candidates are every plausible word, not just the answer list.
fn endgame_pool(game: &Game, min_zipf: f32) {
    use rayon::prelude::*;
    let walker = PoolGreedy::new(game, Endgame::MostCommon, min_zipf, 0, "crane");
    // For each answer, play the most-common policy; at the first turn with 2-6 pool words left,
    // record (pool size, whether the true answer is the most frequent, tie-share).
    let rows: Vec<(usize, f64, f64)> = (0..game.answers.len())
        .into_par_iter()
        .filter_map(|a| {
            let mut history: Vec<(usize, u8)> = Vec::new();
            for _ in 0..MAX_TURNS {
                let guess = if history.is_empty() {
                    game.guesses.iter().position(|w| w == b"crane").unwrap()
                } else {
                    let p = walker.pool_for(game, &history);
                    if p.len() >= 2 && p.len() <= 6 {
                        let truth = game.answer_guess_idx[a];
                        let top = p.iter().map(|&c| walker.zipf(c)).fold(f32::MIN, f32::max);
                        let tied = p.iter().filter(|&&c| walker.zipf(c) == top).count() as f64;
                        let credit = if p.contains(&truth) && walker.zipf(truth) == top { 1.0 / tied } else { 0.0 };
                        return Some((p.len(), credit, 1.0 / p.len() as f64));
                    }
                    walker.pick(&p, &history)
                };
                let pat = game.pat(guess, a);
                if pat == SOLVED {
                    return None;
                }
                history.push((guess, pat));
            }
            None
        })
        .collect();
    println!("size  games  top-freq=true  chance");
    for size in 2..=6usize {
        let sel: Vec<_> = rows.iter().filter(|r| r.0 == size).collect();
        let n = sel.len() as f64;
        if n == 0.0 {
            continue;
        }
        println!(
            "{size:>4}  {:>5}  {:>11.1}%  {:>5.1}%",
            sel.len(),
            100.0 * sel.iter().map(|r| r.1).sum::<f64>() / n,
            100.0 * sel.iter().map(|r| r.2).sum::<f64>() / n
        );
    }
}

fn endgame_answer_list(game: &Game) {
    let freq = Freq::load("data/zipf.txt", game);
    let sets = endgame_sets(game, &Entropy::new(), 2, 6);
    println!("size  games  top-freq=true  chance   | rhyme families only: games  top-freq=true  chance");
    for size in 2..=6usize {
        let (mut n, mut hit, mut chance) = (0.0, 0.0, 0.0);
        let (mut nf, mut hitf, mut chancef) = (0.0, 0.0, 0.0);
        for (ans, cands) in sets.iter().filter(|(_, c)| c.len() == size) {
            let top = cands.iter().map(|&c| freq.by_answer[c as usize]).fold(f32::MIN, f32::max);
            let tied = cands.iter().filter(|&&c| freq.by_answer[c as usize] == top).count() as f64;
            // Ties split credit evenly.
            let credit = if freq.by_answer[*ans] == top { 1.0 / tied } else { 0.0 };
            let words: Vec<Word> = cands.iter().map(|&c| game.answers[c as usize]).collect();
            n += 1.0;
            hit += credit;
            chance += 1.0 / size as f64;
            if is_family(&words) {
                nf += 1.0;
                hitf += credit;
                chancef += 1.0 / size as f64;
            }
        }
        let pct = |a: f64, b: f64| if b > 0.0 { 100.0 * a / b } else { f64::NAN };
        println!(
            "{size:>4}  {n:>5}  {:>11.1}%  {:>5.1}%   |                      {nf:>5}  {:>11.1}%  {:>5.1}%",
            pct(hit, n), pct(chance, n), pct(hitf, nf), pct(chancef, nf)
        );
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut positional = Vec::new();
    let mut seed = 0u64;
    let (mut answers_path, mut guesses_path, mut out_dir) =
        ("data/answers.txt".to_string(), "data/allowed.txt".to_string(), "results".to_string());
    let mut it = args.into_iter();
    while let Some(a) = it.next() {
        match a.as_str() {
            "--answers" => answers_path = it.next().expect("--answers PATH"),
            "--guesses" => guesses_path = it.next().expect("--guesses PATH"),
            "--out" => out_dir = it.next().expect("--out DIR"),
            "--seed" => seed = it.next().expect("--seed N").parse().expect("seed number"),
            _ => positional.push(a),
        }
    }

    let t0 = Instant::now();
    let game = Game::new(load_words(&guesses_path), load_words(&answers_path));
    eprintln!(
        "{} guesses x {} answers, pattern table built in {:.2?}",
        game.guesses.len(),
        game.answers.len(),
        t0.elapsed()
    );

    if positional.first().map(String::as_str) == Some("endgame") {
        endgame_report(&game);
        return;
    }

    if positional.first().map(String::as_str) == Some("play") {
        let target = positional.get(1).expect("play ANSWER").to_lowercase();
        let strat = make_strategy(positional.get(2).map(String::as_str).unwrap_or("entropy"), &game, seed);
        let a = game
            .answers
            .iter()
            .position(|w| w == target.as_bytes())
            .expect("not in answer list");
        let r = play(&game, strat.as_ref(), a);
        for &g in &r.guesses {
            println!("{} {}", word_str(&game.guesses[g]), pattern_str(game.pat(g, a)));
        }
        return;
    }

    let strat = make_strategy(positional.first().map(String::as_str).unwrap_or("entropy"), &game, seed);
    let t1 = Instant::now();
    let results = simulate(&game, strat.as_ref());
    let elapsed = t1.elapsed();

    let n = results.len();
    let mut dist = [0usize; MAX_TURNS + 1];
    for r in &results {
        dist[r.guesses.len()] += 1;
    }
    let total: usize = results.iter().map(|r| r.guesses.len()).sum();
    let fails = results.iter().filter(|r| r.guesses.len() > 6).count();
    let worst = results.iter().map(|r| r.guesses.len()).max().unwrap();
    let opener = word_str(&game.guesses[results[0].guesses[0]]);

    let mut summary = String::new();
    writeln!(summary, "strategy:      {}", strat.name()).unwrap();
    writeln!(summary, "answers:       {n}  (guess list: {})", game.guesses.len()).unwrap();
    writeln!(summary, "opener:        {opener}").unwrap();
    writeln!(summary, "avg guesses:   {:.4}", total as f64 / n as f64).unwrap();
    writeln!(summary, "fails (>6):    {fails} ({:.2}%)", 100.0 * fails as f64 / n as f64).unwrap();
    writeln!(summary, "worst case:    {worst}").unwrap();
    writeln!(summary, "runtime:       {elapsed:.2?}").unwrap();
    writeln!(summary, "distribution:").unwrap();
    for (k, &c) in dist.iter().enumerate().filter(|&(_, &c)| c > 0) {
        writeln!(summary, "  {k}: {c:5} ({:5.2}%)", 100.0 * c as f64 / n as f64).unwrap();
    }
    print!("{summary}");

    fs::create_dir_all(&out_dir).unwrap();
    let mut csv = String::from("answer,num_guesses,guesses\n");
    for r in &results {
        let gs: Vec<String> = r.guesses.iter().map(|&g| word_str(&game.guesses[g])).collect();
        writeln!(csv, "{},{},{}", word_str(&game.answers[r.answer]), r.guesses.len(), gs.join(" "))
            .unwrap();
    }
    let name = if seed == 0 { strat.name() } else { format!("{}_seed{seed}", strat.name()) };
    fs::write(format!("{out_dir}/{name}.csv"), csv).unwrap();
    fs::write(format!("{out_dir}/{name}_summary.txt"), summary).unwrap();
    eprintln!("wrote {out_dir}/{name}.csv and {out_dir}/{name}_summary.txt");
}
