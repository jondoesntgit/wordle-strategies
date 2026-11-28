//! Run a strategy against every answer and report stats.
//!
//! Usage: wordle [STRATEGY] [--answers PATH] [--guesses PATH] [--out DIR]
//!        wordle play ANSWER [STRATEGY]      (show one game)

use std::fmt::Write as _;
use std::fs;
use std::time::Instant;
use wordle::{human, pairs, strategies};
use wordle::strategies::{Endgame, Entropy, EntropyEndgame, Freq, PoolGreedy};
use wordle::*;

/// Strategies: `entropy`, `commonN` (entropy, then guess the most frequent candidate once
/// <= N remain), `randomN` (same but a random candidate; vary with --seed).
struct OpenEntropy {
    inner: Entropy,
    name: String,
}
impl Strategy for OpenEntropy {
    fn name(&self) -> String {
        self.name.clone()
    }
    fn choose(&self, game: &Game, history: &[(usize, u8)], candidates: &[u16]) -> usize {
        self.inner.choose(game, history, candidates)
    }
}

fn make_strategy(name: &str, game: &Game, seed: u64) -> Box<dyn Strategy> {
    let endgame = |prefix: &str, mode: Endgame| -> Option<Box<dyn Strategy>> {
        let n: usize = name.strip_prefix(prefix)?.parse().ok()?;
        Some(Box::new(EntropyEndgame::new(Freq::load("data/zipf.txt", game), mode, n, seed)))
    };
    if name == "entropy" {
        return Box::new(Entropy::new());
    }
    if let Some(w) = name.strip_prefix("open:") {
        let g = game.guesses.iter().position(|x| x == w.as_bytes()).expect("opener not in guess list");
        return Box::new(OpenEntropy { inner: Entropy::with_first(g), name: format!("entropy_open_{w}") });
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
    let mut extra: std::collections::HashMap<String, String> = Default::default();
    let (mut answers_path, mut guesses_path, mut out_dir) =
        ("data/answers.txt".to_string(), "data/allowed.txt".to_string(), "results".to_string());
    let mut it = args.into_iter();
    while let Some(a) = it.next() {
        match a.as_str() {
            "--answers" => answers_path = it.next().expect("--answers PATH"),
            "--guesses" => guesses_path = it.next().expect("--guesses PATH"),
            "--out" => out_dir = it.next().expect("--out DIR"),
            k if k.starts_with("--") && !["--answers","--guesses","--out","--seed"].contains(&k) => {
                extra.insert(k[2..].to_string(), it.next().unwrap_or_default());
            }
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

    if positional.first().map(String::as_str) == Some("human") {
        human_cli(&game, &extra);
        return;
    }
    match positional.first().map(String::as_str) {
        Some("opener-stats") => return opener_stats(&game, &extra),
        Some("rank-openers") => return rank_openers(&game, &extra),
        Some("second-guess") => return second_guess(&game, &extra),
        _ => {}
    }
    if positional.first().map(String::as_str) == Some("human-search") {
        human_search(&game, &extra);
        return;
    }

    if positional.first().map(String::as_str) == Some("endgame") {
        endgame_report(&game);
        return;
    }

    if positional.first().map(String::as_str) == Some("pairs") {
        pairs::run(&game, &extra);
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

fn human_params(extra: &std::collections::HashMap<String, String>) -> human::Params {
    let get = |k: &str, d: &str| extra.get(k).cloned().unwrap_or_else(|| d.to_string());
    let opening = match get("opening", "A").as_str() {
        "A" | "a" => human::Opening::A,
        _ => human::Opening::B,
    };
    let first = extra.get("first").cloned().unwrap_or_else(|| {
        if opening == human::Opening::A { "soare" } else { "thank" }.to_string()
    });
    human::Params {
        opening,
        reuse: if get("reuse", "N").eq_ignore_ascii_case("y") { human::Reuse::Y } else { human::Reuse::N },
        vocab_size: get("vocab", "5000").parse().unwrap(),
        handoff: get("handoff", "10").parse().unwrap(),
        first,
        end_pool: if get("endpool", "cands") == "vocab" { human::EndPool::Vocab } else { human::EndPool::Cands },
        beta: get("beta", "1.0").parse().unwrap(),
        prior: get("prior", "0").parse().unwrap(),
    }
}

fn nyt_added(game: &Game) -> Vec<Word> {
    std::fs::read_to_string("data/added.txt")
        .unwrap_or_default()
        .lines()
        .filter(|l| l.len() == 5 && game.guesses.iter().any(|g| g == l.as_bytes()))
        .map(|l| {
            let b = l.as_bytes();
            [b[0], b[1], b[2], b[3], b[4]]
        })
        .collect()
}

fn human_cli(game: &Game, extra: &std::collections::HashMap<String, String>) {
    let p = human_params(extra);
    let mut h = human::Human::new(game, "data/zipf.txt", p.clone());
    if let Some(path) = extra.get("second-table") {
        h.second_table = Some(load_table(game, path));
    }
    let label = format!("{:?}+{:?} {} h{} {}", p.opening, p.reuse, p.first, p.handoff, if p.end_pool == human::EndPool::Cands { "cands" } else { "vocab" });
    let t = Instant::now();
    let s = human::evaluate(&h, &game.answers);
    println!("{}", s.line(&format!("{label} v{}", p.vocab_size)));
    if let Some(path) = extra.get("dump") {
        let rows: String = game.answers.iter().map(|a| format!("{},{}\n", word_str(a), h.play(a).solved_in)).collect();
        std::fs::write(path, rows).unwrap();
    }
    println!("    distribution: {}", s.dist_line());
    let added = nyt_added(game);
    if !added.is_empty() {
        println!("{}", human::evaluate(&h, &added).line("  NYT-added answers"));
    }
    if let Some(n) = extra.get("sequence").and_then(|n| n.parse::<usize>().ok()) {
        println!("exploration sequence (rule N): {}", h.fixed_sequence(n).join(" -> "));
    }
    if let Some(w) = extra.get("answer") {
        let a = game.answers.iter().position(|x| word_str(x).eq_ignore_ascii_case(w)).expect("answer not in list");
        println!("{}", h.show(&game.answers[a]));
    }
    if let Some(n) = extra.get("examples").and_then(|n| n.parse::<usize>().ok()) {
        let stride = game.answers.len() / n;
        for i in 0..n {
            println!("{}", h.show(&game.answers[i * stride + stride / 2]));
        }
    }
    eprintln!("({:.1?})", t.elapsed());
}

/// Screen first words by single-guess entropy, play a subset of games, then rerun the best on all.
fn human_search(game: &Game, extra: &std::collections::HashMap<String, String>) {
    use rayon::prelude::*;
    let base = human_params(extra);
    let top: usize = extra.get("top").map(|t| t.parse().unwrap()).unwrap_or(300);
    let all: Vec<u16> = (0..game.answers.len() as u16).collect();
    let mut ranked: Vec<(usize, f64)> = (0..game.guesses.len())
        .into_par_iter()
        .map(|g| (g, strategies::entropy(&game.buckets(g, &all), all.len())))
        .collect();
    ranked.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap());
    let is_b = base.opening == human::Opening::B;
    let ok = |g: usize| {
        !is_b || game.guesses[g].iter().filter(|c| b"aeiou".contains(c)).collect::<std::collections::HashSet<_>>().len() <= 1
    };
    let mut cand: Vec<usize> = ranked.iter().map(|r| r.0).filter(|&g| ok(g)).take(top).collect();
    for w in ["soare", "thank"] {
        let g = game.guesses.iter().position(|x| x == w.as_bytes()).unwrap();
        if !cand.contains(&g) {
            cand.push(g);
        }
    }
    let subset: Vec<Word> = game.answers.iter().step_by(5).copied().collect();
    let mut scored: Vec<(usize, f64)> = cand
        .iter()
        .map(|&g| {
            let mut p = base.clone();
            p.first = word_str(&game.guesses[g]).to_lowercase();
            p.end_pool = human::EndPool::Cands; // cheap screening
            let h = human::Human::new(game, "data/zipf.txt", p);
            (g, human::evaluate(&h, &subset).avg)
        })
        .collect();
    scored.sort_by(|a, b| a.1.partial_cmp(&b.1).unwrap());
    println!("screened {} first words on {} games ({:?}+{:?}); top 10 rerun on all {}:", cand.len(), subset.len(), base.opening, base.reuse, game.answers.len());
    for &(g, a) in scored.iter().take(10) {
        let mut p = base.clone();
        p.first = word_str(&game.guesses[g]).to_lowercase();
        let h = human::Human::new(game, "data/zipf.txt", p);
        let s = human::evaluate(&h, &game.answers);
        println!("  {}  subset {:.4}  full {:.4}  fails {}", word_str(&game.guesses[g]), a, s.avg, s.fails);
    }
    for w in ["soare", "thank"] {
        let g = game.guesses.iter().position(|x| x == w.as_bytes()).unwrap();
        let pos = scored.iter().position(|x| x.0 == g).unwrap() + 1;
        println!("  {} ranks {} of {} in screening (subset avg {:.4})", w.to_uppercase(), pos, scored.len(), scored[pos - 1].1);
    }
}

/// CSV lines `pattern,word` (extra columns ignored) -> pattern -> guess index.
fn load_table(game: &Game, path: &str) -> Vec<Option<usize>> {
    let mut t = vec![None; 243];
    for l in std::fs::read_to_string(path).unwrap_or_else(|e| panic!("{path}: {e}")).lines().skip(1) {
        let mut it = l.split(',');
        let (Some(p), Some(w)) = (it.next(), it.next()) else { continue };
        if let (Ok(p), Some(g)) = (p.parse::<usize>(), game.guesses.iter().position(|x| x == w.trim().to_lowercase().as_bytes())) {
            t[p] = Some(g);
        }
    }
    t
}

/// First-guess quality: entropy, expected and worst remaining words (answer list and 5,000-word vocabulary).
fn opener_stats(game: &Game, extra: &std::collections::HashMap<String, String>) {
    let words = extra.get("words").cloned().unwrap_or_else(|| "adieu,audio,arose,soare,trace,crate,salet,lions,thank".into());
    let h = human::Human::new(game, "data/zipf.txt", human_params(extra));
    let all: Vec<u16> = (0..game.answers.len() as u16).collect();
    println!("{:<7} {:>8} | answer list: {:>9} {:>6} | 5,000-word vocab: {:>9} {:>6}", "word", "bits", "expected", "worst", "expected", "worst");
    for w in words.split(',') {
        let g = game.guesses.iter().position(|x| x == w.as_bytes()).unwrap_or_else(|| panic!("{w} not allowed"));
        let b = game.buckets(g, &all);
        let bits = strategies::entropy(&b, all.len());
        let exp = b.iter().map(|&n| (n as f64).powi(2)).sum::<f64>() / all.len() as f64;
        let worst = *b.iter().max().unwrap();
        let mut vb = [0u32; 243];
        for &v in &h.vocab {
            vb[wordle::pattern(&game.guesses[g], &game.guesses[v]) as usize] += 1;
        }
        let vexp = vb.iter().map(|&n| (n as f64).powi(2)).sum::<f64>() / h.vocab.len() as f64;
        println!("{:<7} {:>8.3} | {:>22.1} {:>6} | {:>26.1} {:>6}", w.to_uppercase(), bits, exp, worst, vexp, vb.iter().max().unwrap());
    }
}

/// Rank every allowed word as a first guess in the human model: cheap screen on a subset, then full runs.
fn rank_openers(game: &Game, extra: &std::collections::HashMap<String, String>) {
    let mut p = human_params(extra);
    let step: usize = extra.get("step").map(|s| s.parse().unwrap()).unwrap_or(10);
    let topn: usize = extra.get("top").map(|s| s.parse().unwrap()).unwrap_or(50);
    let named = ["adieu", "audio", "arose", "soare", "trace", "crate", "salet", "lions", "thank"];
    let full_pool = p.end_pool;
    p.end_pool = human::EndPool::Cands; // cheap screen
    let mut h = human::Human::new(game, "data/zipf.txt", p.clone());
    let subset: Vec<Word> = game.answers.iter().step_by(step).copied().collect();
    let t = Instant::now();
    let mut scores: Vec<(usize, f64)> = Vec::with_capacity(game.guesses.len());
    for g in 0..game.guesses.len() {
        h.set_first(g);
        scores.push((g, human::evaluate(&h, &subset).avg));
    }
    eprintln!("screened {} first words on {} games in {:.1?}", scores.len(), subset.len(), t.elapsed());
    scores.sort_by(|a, b| a.1.partial_cmp(&b.1).unwrap().then(a.0.cmp(&b.0)));
    let rank_of = |g: usize| scores.iter().position(|s| s.0 == g).unwrap() + 1;
    println!("Stage 1: {} first words, human model (rule {:?}, vocab {}, handoff {}, by-hand step guesses fitting words only), {} of {} answers (every {}th)", scores.len(), p.reuse, p.vocab_size, p.handoff, subset.len(), game.answers.len(), step);
    println!("  top 15 by screen: {}", scores.iter().take(15).map(|s| format!("{} {:.3}", word_str(&game.guesses[s.0]), s.1)).collect::<Vec<_>>().join(", "));
    for w in named {
        let g = game.guesses.iter().position(|x| x == w.as_bytes()).unwrap();
        println!("  {} ranks {} of {} (screen avg {:.4})", w.to_uppercase(), rank_of(g), scores.len(), scores[rank_of(g) - 1].1);
    }
    // Stage 2
    p.end_pool = full_pool;
    let mut h = human::Human::new(game, "data/zipf.txt", p.clone());
    let mut cand: Vec<usize> = scores.iter().take(topn).map(|s| s.0).collect();
    for w in named {
        let g = game.guesses.iter().position(|x| x == w.as_bytes()).unwrap();
        if !cand.contains(&g) {
            cand.push(g);
        }
    }
    let mut full: Vec<(usize, human::Summary)> = cand
        .iter()
        .map(|&g| {
            h.set_first(g);
            (g, human::evaluate(&h, &game.answers))
        })
        .collect();
    full.sort_by(|a, b| a.1.avg.partial_cmp(&b.1.avg).unwrap());
    println!("\nStage 2: top {} from the screen plus named words, all {} answers, by-hand step may guess any vocabulary word", topn, game.answers.len());
    println!("  {:<6} {:>7} {:>6} {:>6} {:>9}", "word", "avg", "fails", "worst", "stage1 rank");
    for (g, s) in &full {
        println!("  {:<6} {:>7.4} {:>6} {:>6} {:>9}", word_str(&game.guesses[*g]), s.avg, s.fails, s.worst, rank_of(*g));
    }
}

/// For every feedback pattern of the first guess, score every vocabulary word as the second guess
/// over the vocabulary words that still fit. Writes /tmp/sg_<first>_{Q,H}.bin (243 x vocab f32),
/// /tmp/sg_vocab.txt and analysis/second_guess_<first>.csv.
fn second_guess(game: &Game, extra: &std::collections::HashMap<String, String>) {
    use rayon::prelude::*;
    let mut p = human_params(extra);
    p.first = extra.get("first").cloned().unwrap_or_else(|| "trace".into());
    let h = human::Human::new(game, "data/zipf.txt", p.clone());
    let first = game.guesses.iter().position(|x| x == p.first.as_bytes()).unwrap();
    let mut groups: Vec<Vec<usize>> = vec![Vec::new(); 243];
    for &v in &h.vocab {
        groups[wordle::pattern(&game.guesses[first], &game.guesses[v]) as usize].push(v);
    }
    let nv = h.vocab.len();
    let rows: Vec<(Vec<f32>, Vec<f32>)> = groups
        .par_iter()
        .map(|cs| {
            let mut q = vec![0f32; nv];
            let mut hh = vec![0f32; nv];
            if cs.is_empty() {
                return (q, hh);
            }
            for (wi, &w) in h.vocab.iter().enumerate() {
                let mut counts = [0u32; 243];
                for &c in cs {
                    counts[wordle::pattern(&game.guesses[w], &game.guesses[c]) as usize] += 1;
                }
                let n = cs.len() as f64;
                q[wi] = counts.iter().map(|&k| (k as f64).powi(2)).sum::<f64>() as f32;
                hh[wi] = counts.iter().filter(|&&k| k > 0).map(|&k| { let x = k as f64 / n; -x * x.log2() }).sum::<f64>() as f32;
            }
            (q, hh)
        })
        .collect();
    let name = p.first.clone();
    let bytes = |sel: usize| -> Vec<u8> {
        rows.iter().flat_map(|r| if sel == 0 { &r.0 } else { &r.1 }.iter().flat_map(|x| x.to_le_bytes())).collect()
    };
    std::fs::write(format!("/tmp/sg_{name}_Q.bin"), bytes(0)).unwrap();
    std::fs::write(format!("/tmp/sg_{name}_H.bin"), bytes(1)).unwrap();
    std::fs::write("/tmp/sg_vocab.txt", h.vocab.iter().map(|&v| word_str(&game.guesses[v]).to_lowercase() + "\n").collect::<String>()).unwrap();
    let mut csv = String::from("pattern,best_word_by_remaining,fit,expected_remaining,best_word_by_entropy,entropy_bits,colors\n");
    for (pi, cs) in groups.iter().enumerate() {
        if cs.is_empty() {
            continue;
        }
        let bq = (0..nv).min_by(|&a, &b| rows[pi].0[a].partial_cmp(&rows[pi].0[b]).unwrap().then(a.cmp(&b))).unwrap();
        let bh = (0..nv).max_by(|&a, &b| rows[pi].1[a].partial_cmp(&rows[pi].1[b]).unwrap().then(b.cmp(&a))).unwrap();
        csv += &format!("{pi},{},{},{:.2},{},{:.3},{}\n", word_str(&game.guesses[h.vocab[bq]]), cs.len(), rows[pi].0[bq] / cs.len() as f32, word_str(&game.guesses[h.vocab[bh]]), rows[pi].1[bh], pattern_str(pi as u8));
    }
    std::fs::write(format!("analysis/second_guess_{name}.csv"), csv).unwrap();
    eprintln!("wrote analysis/second_guess_{name}.csv and /tmp/sg_{name}_*.bin ({} patterns hit)", groups.iter().filter(|g| !g.is_empty()).count());
}
