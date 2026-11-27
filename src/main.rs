//! Run a strategy against every answer and report stats.
//!
//! Usage: wordle [STRATEGY] [--answers PATH] [--guesses PATH] [--out DIR]
//!        wordle play ANSWER [STRATEGY]      (show one game)

use std::fmt::Write as _;
use std::fs;
use std::time::Instant;
use wordle::strategies::Entropy;
use wordle::*;

fn make_strategy(name: &str) -> Box<dyn Strategy> {
    match name {
        "entropy" => Box::new(Entropy::new()),
        other => panic!("unknown strategy '{other}' (available: entropy)"),
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut positional = Vec::new();
    let (mut answers_path, mut guesses_path, mut out_dir) =
        ("data/answers.txt".to_string(), "data/allowed.txt".to_string(), "results".to_string());
    let mut it = args.into_iter();
    while let Some(a) = it.next() {
        match a.as_str() {
            "--answers" => answers_path = it.next().expect("--answers PATH"),
            "--guesses" => guesses_path = it.next().expect("--guesses PATH"),
            "--out" => out_dir = it.next().expect("--out DIR"),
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

    if positional.first().map(String::as_str) == Some("play") {
        let target = positional.get(1).expect("play ANSWER").to_lowercase();
        let strat = make_strategy(positional.get(2).map(String::as_str).unwrap_or("entropy"));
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

    let strat = make_strategy(positional.first().map(String::as_str).unwrap_or("entropy"));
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
    let name = strat.name();
    fs::write(format!("{out_dir}/{name}.csv"), csv).unwrap();
    fs::write(format!("{out_dir}/{name}_summary.txt"), summary).unwrap();
    eprintln!("wrote {out_dir}/{name}.csv and {out_dir}/{name}_summary.txt");
}
