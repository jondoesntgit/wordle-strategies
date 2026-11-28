//! Pair search: choose two opening words that jointly cover many of the most common letters,
//! then play them as "guess A; if more than `threshold` candidates remain, guess B; otherwise
//! switch to a by-hand entropy step over the remaining candidates".

use crate::human::{self, EndPool, Human, Opening, Reuse};
use crate::strategies::entropy;
use crate::{play, word_str, Game, GameResult, Strategy, NUM_PATTERNS};
use rayon::prelude::*;
use std::collections::HashMap;

/// Fixed first guess A, fixed second guess B while more than `threshold` candidates remain,
/// otherwise the candidate with the highest entropy among the remaining candidates.
pub struct PairThen {
    pub a: usize,
    pub b: usize,
    pub threshold: usize,
    pub label: String,
}

impl Strategy for PairThen {
    fn name(&self) -> String {
        self.label.clone()
    }

    fn choose(&self, game: &Game, history: &[(usize, u8)], candidates: &[u16]) -> usize {
        if history.is_empty() {
            return self.a;
        }
        if history.len() == 1 && candidates.len() > self.threshold {
            return self.b;
        }
        if candidates.len() <= 2 {
            return game.answer_guess_idx[candidates[0] as usize];
        }
        // By-hand step: pick the candidate that splits the remaining candidates best.
        let mut best = (f64::MIN, candidates[0] as usize);
        for &c in candidates {
            let g = game.answer_guess_idx[c as usize];
            let counts: [u16; NUM_PATTERNS] = game.buckets(g, candidates);
            let h = entropy(&counts, candidates.len());
            if h > best.0 {
                best = (h, g);
            }
        }
        best.1
    }
}

/// Mean guesses and failures (>6 guesses) over every answer.
pub fn evaluate(game: &Game, strat: &dyn Strategy) -> (f64, usize) {
    let results: Vec<GameResult> = (0..game.answers.len()).into_par_iter().map(|a| play(game, strat, a)).collect();
    let n = results.len() as f64;
    let total: usize = results.iter().map(|r| r.guesses.len()).sum();
    let fails = results.iter().filter(|r| r.guesses.len() > 6).count();
    (total as f64 / n, fails)
}

/// Cheap screen: expected number of answers left after both fixed guesses (sum of squared joint buckets / n).
fn screen(game: &Game, a: usize, b: usize) -> f64 {
    let n = game.answers.len();
    let mut keys: Vec<u32> = (0..n).map(|i| game.pat(a, i) as u32 * 243 + game.pat(b, i) as u32).collect();
    keys.sort_unstable();
    let mut sum: u64 = 0;
    let mut i = 0;
    while i < keys.len() {
        let mut j = i;
        while j < keys.len() && keys[j] == keys[i] {
            j += 1;
        }
        let c = (j - i) as u64;
        sum += c * c;
        i = j;
    }
    sum as f64 / n as f64
}


/// Full human model: guess A; guess B while more than `threshold` candidates remain
/// (the human model's own rule N picks guess 3+); by-hand entropy over the 5,000-word vocabulary below the threshold.
pub fn human_pair(game: &Game, a: usize, b: usize, threshold: usize) -> human::Summary {
    let p = human::Params {
        opening: Opening::A,
        reuse: Reuse::N,
        vocab_size: 5000,
        handoff: threshold,
        first: word_str(&game.guesses[a]).to_lowercase(),
        end_pool: EndPool::Vocab,
        beta: 1.0,
        prior: 0.0,
    };
    let mut h = Human::new(game, "data/zipf.txt", p);
    h.second_table = Some(vec![Some(b); NUM_PATTERNS]);
    human::evaluate(&h, &game.answers)
}

fn mask(w: &[u8; 5]) -> u32 {
    w.iter().fold(0u32, |m, &c| m | 1 << (c - b'a'))
}

pub fn run(game: &Game, extra: &HashMap<String, String>) {
    let get = |k: &str, d: usize| extra.get(k).and_then(|v| v.parse().ok()).unwrap_or(d);
    let top_letters = get("top-letters", 12);
    let (min_cov, max_cov) = (get("min", 10), get("max", 12));
    let keep = get("keep", 200);
    let threshold = get("threshold", 10);

    // Most common letters across the answer list (by total occurrences).
    let mut freq = [0usize; 26];
    for w in &game.answers {
        for &c in w {
            freq[(c - b'a') as usize] += 1;
        }
    }
    let mut order: Vec<usize> = (0..26).collect();
    order.sort_by_key(|&i| std::cmp::Reverse(freq[i]));
    let top: u32 = order[..top_letters].iter().fold(0, |m, &i| m | 1 << i);
    let top_letters_str: String = order[..top_letters].iter().map(|&i| (b'a' + i as u8) as char).collect();
    println!("top {top_letters} letters by answer-list frequency: {top_letters_str}");

    // Allowed words that contain at least one common letter, then all pairs with coverage in range.
    let masks: Vec<u32> = game.guesses.iter().map(|w| mask(w) & top).collect();
    let cov = |m: u32| (m.count_ones()) as usize;
    let pairs: Vec<(usize, usize)> = (0..game.guesses.len())
        .into_par_iter()
        .flat_map_iter(|a| {
            let masks = &masks;
            ((a + 1)..masks.len()).filter_map(move |b| {
                let c = cov(masks[a] | masks[b]);
                (c >= min_cov && c <= max_cov).then_some((a, b))
            })
        })
        .collect();
    println!("{} pairs cover {}..={} of those letters", pairs.len(), min_cov, max_cov);

    // Cheap screen on the answer list; keep the best `keep` pairs.
    if let Some(d) = extra.get("detail") {
        let (wa, wb) = d.split_once(',').expect("--detail A,B");
        let idx = |w: &str| game.guesses.iter().position(|x| x == w.to_lowercase().as_bytes()).expect("word");
        let (a, b) = (idx(wa), idx(wb));
        let p = human::Params {
            opening: Opening::A, reuse: Reuse::N, vocab_size: get("vocab", 5000), handoff: threshold,
            first: wa.to_lowercase(), end_pool: match extra.get("endpool").map(String::as_str) { Some("cands") => EndPool::Cands, Some("all") => EndPool::All, _ => EndPool::Vocab }, beta: 1.0, prior: 0.0,
        };
        let mut h = Human::new(game, "data/zipf.txt", p);
        h.second_table = Some(vec![Some(b); NUM_PATTERNS]);
        h.trap_prior = extra.get("trap-prior").and_then(|v| v.parse().ok()).unwrap_or(1.0);
        h.trap_cmax = extra.get("trap-cmax").and_then(|v| v.parse().ok()).unwrap_or(usize::MAX);
        h.trap = extra.get("trap").and_then(|v| v.parse().ok());
        let sm = human::evaluate(&h, &game.answers);
        println!("avg {:.4} fails {} worst {} dist(by guesses, index 0 = 1 guess) {:?}", sm.avg, sm.fails, sm.worst, sm.dist);
        let plays: Vec<_> = game.answers.iter().map(|t| h.play(t)).collect();
        let n = plays.len() as f64;
        let bad: Vec<String> = plays.iter().zip(game.answers.iter()).filter(|(p, _)| p.solved_in > 6 || p.solved_in == 0).map(|(p, w)| format!("{}({}{})", word_str(w), p.solved_in, if p.truth_in_vocab { "" } else { ",out-of-vocab" })).collect();
        println!("failures (>6 guesses): {}", bad.join(" "));
        for (p, w) in plays.iter().zip(game.answers.iter()) {
            if p.solved_in > 6 {
                let line: Vec<String> = p.history.iter().map(|&(g, pt)| format!("{} {}", word_str(&game.guesses[g]), crate::pattern_str(pt))).collect();
                println!("  {}: {} | cands after each: {:?}", word_str(w), line.join(" > "), p.cands_after);
            }
        }
        let mut by_turn = std::collections::BTreeMap::new();
        for p in &plays { *by_turn.entry(p.handoff_after).or_insert(0usize) += 1; }
        println!("{wa}->{wb}: handoff (by-hand entropy starts) after N guesses:");
        for (k, v) in &by_turn { println!("  {:?}: {} ({:.1}%)", k, v, 100.0 * *v as f64 / n); }
        for t in 0..3 {
            let mut c: Vec<usize> = plays.iter().filter_map(|p| p.cands_after.get(t).copied()).collect();
            c.sort();
            let le = c.iter().filter(|&&x| x <= threshold).count();
            println!("after guess {}: vocab words left median {} mean {:.1}; <= {} left in {:.1}% of answers",
                t + 1, c[c.len() / 2], c.iter().sum::<usize>() as f64 / c.len() as f64, threshold, 100.0 * le as f64 / n);
        }
        return;
    }

    let rank_by_sim = extra.get("rank").map(String::as_str) == Some("sim");
    let mut scored: Vec<(f64, usize, usize)> = if rank_by_sim {
        // Rank every pair by the cheap candidate-only simulation (fast: ~0.2 s per 100 pairs).
        let mut v = Vec::with_capacity(pairs.len());
        for &(a, b) in &pairs {
            let strat = PairThen { a, b, threshold, label: String::new() };
            v.push((evaluate(game, &strat).0, a, b));
        }
        v
    } else {
        pairs.par_iter().map(|&(a, b)| (screen(game, a, b), a, b)).collect()
    };
    scored.sort_by(|x, y| x.0.partial_cmp(&y.0).unwrap());
    let kept = &scored[..keep.min(scored.len())];
    if rank_by_sim {
        println!("ranked {} pairs by simulation; best sim avg {:.4}", scored.len(), scored[0].0);
    }

    // Full evaluation of the kept pairs, plus the TRACE + LIONS benchmark.
    let idx = |w: &str| game.guesses.iter().position(|x| x == w.as_bytes());
    let mut bench_pairs: Vec<(usize, usize)> = Vec::new();
    if let (Some(t), Some(l)) = (idx("trace"), idx("lions")) {
        bench_pairs.push((t, l));
    }
    let mut rows: Vec<(f64, f64, usize, String, usize)> = Vec::new();
    let mut to_eval: Vec<(usize, usize)> = kept.iter().map(|&(_, a, b)| (a, b)).collect();
    to_eval.extend(bench_pairs.clone());
    for (a, b) in to_eval {
        let strat = PairThen { a, b, threshold, label: format!("{} {}", word_str(&game.guesses[a]), word_str(&game.guesses[b])) };
        let (avg, fails) = evaluate(game, &strat);
        let coverage = cov(masks[a] | masks[b]);
        rows.push((avg, screen(game, a, b), coverage, strat.label.clone(), fails));
    }
    if extra.get("model").map(String::as_str) == Some("human") {
        let mut hrows: Vec<(f64, usize, f64, String, usize)> = Vec::new();
        let mut all: Vec<(usize, usize)> = kept.iter().map(|&(_, a, b)| (a, b)).collect();
        all.extend(bench_pairs.iter().copied());
        for (a, b) in all {
            let sum = human_pair(game, a, b, threshold);
            let label = format!("{} {}", word_str(&game.guesses[a]), word_str(&game.guesses[b]));
            hrows.push((sum.avg, sum.fails, sum.avg_handoff_turn, label, cov(masks[a] | masks[b])));
        }
        hrows.sort_by(|x, y| x.0.partial_cmp(&y.0).unwrap());
        println!("\nHuman model (vocab 5000, handoff {threshold}, by-hand over vocab; guess 2 fixed):");
        println!("{:<14}{:>9}{:>10}{:>8}{:>14}", "pair", "coverage", "avg", "fails", "handoff turn");
        let show = get("show", 40);
        for (avg, fails, ht, label, c) in hrows.iter().take(show) {
            println!("{:<14}{:>9}{:>10.4}{:>8}{:>14.2}", label, c, avg, fails, ht);
        }
        println!("...");
        for (avg, fails, ht, label, c) in hrows.iter().filter(|r| r.3 == "TRACE LIONS") {
            println!("{:<14}{:>9}{:>10.4}{:>8}{:>14.2}   <- benchmark", label, c, avg, fails, ht);
        }
        return;
    }

    rows.sort_by(|x, y| x.0.partial_cmp(&y.0).unwrap());
    println!("\n{:<14}{:>9}{:>12}{:>10}{:>10}", "pair", "coverage", "screen-left", "avg", "fails");
    for (avg, sc, c, label, fails) in &rows {
        println!("{:<14}{:>9}{:>12.1}{:>10.4}{:>10}", label, c, sc, avg, fails);
    }
}
