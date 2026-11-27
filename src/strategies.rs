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

impl Entropy {
    /// Entropy solver with a forced first guess (index into `game.guesses`).
    pub fn with_first(g: usize) -> Self {
        let e = Entropy { first: OnceLock::new() };
        e.first.set(g).unwrap();
        e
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

/// Zipf frequencies loaded from `data/zipf.txt` (lines of `word zipf`), indexed by answer.
pub struct Freq {
    pub by_answer: Vec<f32>,
}

impl Freq {
    pub fn load(path: &str, game: &Game) -> Self {
        let map: std::collections::HashMap<String, f32> = std::fs::read_to_string(path)
            .unwrap_or_else(|e| panic!("reading {path}: {e}"))
            .lines()
            .filter_map(|l| {
                let (w, z) = l.split_once(' ')?;
                Some((w.to_string(), z.parse().ok()?))
            })
            .collect();
        let by_answer = game
            .answers
            .iter()
            .map(|a| *map.get(&String::from_utf8_lossy(a).to_string()).unwrap_or(&0.0))
            .collect();
        Freq { by_answer }
    }
}

/// How the endgame guess is picked once few candidates remain.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Endgame {
    /// Most frequent remaining candidate.
    MostCommon,
    /// Uniformly random remaining candidate (seeded).
    Random,
}

/// Entropy solver, but once `candidates.len() <= threshold` it stops searching for
/// information-maximizing guesses and just guesses a candidate chosen by `Endgame`.
pub struct EntropyEndgame {
    inner: Entropy,
    freq: Freq,
    mode: Endgame,
    threshold: usize,
    seed: u64,
}

impl EntropyEndgame {
    pub fn new(freq: Freq, mode: Endgame, threshold: usize, seed: u64) -> Self {
        EntropyEndgame { inner: Entropy::new(), freq, mode, threshold, seed }
    }
}

fn mix(mut x: u64) -> u64 {
    x ^= x >> 33;
    x = x.wrapping_mul(0xff51afd7ed558ccd);
    x ^= x >> 33;
    x = x.wrapping_mul(0xc4ceb9fe1a85ec53);
    x ^ (x >> 33)
}

impl Strategy for EntropyEndgame {
    fn name(&self) -> String {
        match self.mode {
            Endgame::MostCommon => format!("entropy_common{}", self.threshold),
            Endgame::Random => format!("entropy_random{}", self.threshold),
        }
    }

    fn choose(&self, game: &Game, history: &[(usize, u8)], candidates: &[u16]) -> usize {
        if candidates.len() > self.threshold || history.is_empty() {
            return self.inner.choose(game, history, candidates);
        }
        let pick = match self.mode {
            Endgame::MostCommon => *candidates
                .iter()
                .max_by(|&&a, &&b| {
                    self.freq.by_answer[a as usize]
                        .partial_cmp(&self.freq.by_answer[b as usize])
                        .unwrap()
                        .then(b.cmp(&a))
                })
                .unwrap(),
            Endgame::Random => {
                // Seeded hash of (seed, history, candidates): deterministic per game.
                let mut h = mix(self.seed);
                for &(g, p) in history {
                    h = mix(h ^ ((g as u64) << 8 | p as u64));
                }
                for &c in candidates {
                    h = mix(h ^ c as u64);
                }
                candidates[(h % candidates.len() as u64) as usize]
            }
        };
        game.answer_guess_idx[pick as usize]
    }
}

/// Zipf frequency for every allowed guess, indexed like `game.guesses`.
pub fn load_zipf_by_guess(path: &str, game: &Game) -> Vec<f32> {
    let map: std::collections::HashMap<String, f32> = std::fs::read_to_string(path)
        .unwrap_or_else(|e| panic!("reading {path}: {e}"))
        .lines()
        .filter_map(|l| {
            let (w, z) = l.split_once(' ')?;
            Some((w.to_string(), z.parse().ok()?))
        })
        .collect();
    game.guesses
        .iter()
        .map(|g| *map.get(&String::from_utf8_lossy(g).to_string()).unwrap_or(&0.0))
        .collect()
}

/// Every allowed word (not just known answers) with Zipf >= `min_zipf` that is consistent
/// with the feedback so far. This is the pool a human who doesn't know the answer list faces.
pub fn pool(game: &Game, zipf: &[f32], min_zipf: f32, history: &[(usize, u8)]) -> Vec<usize> {
    let consistent = |relax: bool| -> Vec<usize> {
        (0..game.guesses.len())
            .filter(|&c| relax || zipf[c] >= min_zipf)
            .filter(|&c| {
                history
                    .iter()
                    .all(|&(g, p)| crate::pattern(&game.guesses[g], &game.guesses[c]) == p)
            })
            .collect()
    };
    let p = consistent(false);
    if p.is_empty() { consistent(true) } else { p }
}

/// A human-style solver with no knowledge of the answer list: always guess a word from
/// `pool` (all consistent words at least `min_zipf` common), either the most common one
/// or a random one. Uses a fixed opener.
pub struct PoolGreedy {
    zipf: Vec<f32>,
    mode: Endgame,
    min_zipf: f32,
    seed: u64,
    opener: usize,
}

impl PoolGreedy {
    pub fn new(game: &Game, mode: Endgame, min_zipf: f32, seed: u64, opener: &str) -> Self {
        let opener = game
            .guesses
            .iter()
            .position(|g| g == opener.as_bytes())
            .unwrap_or_else(|| panic!("opener {opener} not in guess list"));
        PoolGreedy { zipf: load_zipf_by_guess("data/zipf.txt", game), mode, min_zipf, seed, opener }
    }

    pub fn pool_for(&self, game: &Game, history: &[(usize, u8)]) -> Vec<usize> {
        pool(game, &self.zipf, self.min_zipf, history)
    }

    pub fn zipf(&self, g: usize) -> f32 {
        self.zipf[g]
    }

    pub fn pick(&self, pool: &[usize], history: &[(usize, u8)]) -> usize {
        match self.mode {
            Endgame::MostCommon => *pool
                .iter()
                .max_by(|&&a, &&b| self.zipf[a].partial_cmp(&self.zipf[b]).unwrap().then(b.cmp(&a)))
                .unwrap(),
            Endgame::Random => {
                let mut h = mix(self.seed);
                for &(g, p) in history {
                    h = mix(h ^ ((g as u64) << 8 | p as u64));
                }
                for &c in pool {
                    h = mix(h ^ c as u64);
                }
                pool[(h % pool.len() as u64) as usize]
            }
        }
    }
}

impl Strategy for PoolGreedy {
    fn name(&self) -> String {
        let m = if self.mode == Endgame::MostCommon { "common" } else { "random" };
        format!("pool_{m}_z{}", self.min_zipf)
    }

    fn choose(&self, game: &Game, history: &[(usize, u8)], _candidates: &[u16]) -> usize {
        if history.is_empty() {
            return self.opener;
        }
        let p = self.pool_for(game, history);
        self.pick(&p, history)
    }
}
