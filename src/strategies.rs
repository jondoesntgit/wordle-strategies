//! Solving strategies.

use crate::{Game, Strategy, NUM_PATTERNS};
use rayon::prelude::*;
use std::sync::OnceLock;

/// Greedy information-theoretic solver (the 3Blue1Brown-style baseline).
///
/// Each turn it picks the guess, from the full allowed list, whose feedback
/// pattern has the highest Shannon entropy over the remaining candidate
/// answers (i.e. the guess expected to cut the candidate set the most).
/// Ties go to guesses that could themselves be the answer. With one or two
/// candidates left, it just guesses a candidate.
pub struct Entropy {
    first: OnceLock<usize>,
}

impl Entropy {
    pub fn new() -> Self {
        Entropy { first: OnceLock::new() }
    }
}

impl Default for Entropy {
    fn default() -> Self {
        Self::new()
    }
}

pub fn entropy(counts: &[u16; NUM_PATTERNS], n: usize) -> f64 {
    let n = n as f64;
    counts
        .iter()
        .filter(|&&c| c > 0)
        .map(|&c| {
            let p = c as f64 / n;
            -p * p.log2()
        })
        .sum()
}

/// Best guess by entropy over `candidates`; ties prefer candidates.
pub fn best_entropy_guess(game: &Game, candidates: &[u16]) -> (usize, f64) {
    let mut is_cand = vec![false; game.guesses.len()];
    for &c in candidates {
        is_cand[game.answer_guess_idx[c as usize]] = true;
    }
    (0..game.guesses.len())
        .into_par_iter()
        .map(|g| {
            let h = entropy(&game.buckets(g, candidates), candidates.len());
            (g, h)
        })
        .reduce(
            || (usize::MAX, f64::NEG_INFINITY),
            |a, b| {
                let key = |(g, h): (usize, f64)| {
                    (h, g != usize::MAX && is_cand[g], std::cmp::Reverse(g))
                };
                if key(b).partial_cmp(&key(a)) == Some(std::cmp::Ordering::Greater) {
                    b
                } else {
                    a
                }
            },
        )
}

impl Strategy for Entropy {
    fn name(&self) -> String {
        "entropy".into()
    }

    fn choose(&self, game: &Game, history: &[(usize, u8)], candidates: &[u16]) -> usize {
        if candidates.len() <= 2 {
            return game.answer_guess_idx[candidates[0] as usize];
        }
        if history.is_empty() {
            return *self.first.get_or_init(|| best_entropy_guess(game, candidates).0);
        }
        best_entropy_guess(game, candidates).0
    }
}
