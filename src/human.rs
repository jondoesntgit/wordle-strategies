//! A model of a human player who knows only the N most common words (no answer list).
//!
//! Phase 1 (opening): memorized exploration guesses chosen by a deterministic letter rule.
//! Phase 2 (handoff): once at most `handoff` vocabulary words still fit the clues, do a
//! by-hand entropy step over those few candidates.

use crate::{pattern, pattern_str, word_str, Game, Word, MAX_TURNS, SOLVED};
use rayon::prelude::*;

const VOWELS: u32 = (1 << 0) | (1 << 4) | (1 << 8) | (1 << 14) | (1 << 20); // a e i o u

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Opening {
    /// Any word; maximize new-letter coverage.
    A,
    /// At most one distinct vowel per guess, and it must be a vowel not tried yet.
    B,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Reuse {
    /// Only letters not yet tried.
    N,
    /// Also reward reusing yellow letters in new positions (from the third guess on).
    Y,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum EndPool {
    /// By-hand entropy step may only guess one of the remaining candidates.
    Cands,
    /// May also guess any other vocabulary word that splits the candidates better.
    Vocab,
    /// Any allowed guess (ceiling test; not human-feasible).
    All,
}

#[derive(Clone, Debug)]
pub struct Params {
    pub opening: Opening,
    pub reuse: Reuse,
    pub vocab_size: usize,
    pub handoff: usize,
    pub first: String,
    pub end_pool: EndPool,
    /// Weight of a reused yellow letter relative to a brand-new letter.
    pub beta: f32,
    /// Candidate prior: weight = exp(prior * zipf). 0 = all candidates equally likely.
    pub prior: f32,
}


/// Feedback patterns for every (guess, guess) pair, built once per process: ng x ng bytes.
static GG: std::sync::OnceLock<Vec<u8>> = std::sync::OnceLock::new();

fn gg_table(game: &Game) -> &'static [u8] {
    GG.get_or_init(|| {
        let ng = game.guesses.len();
        let mut t = vec![0u8; ng * ng];
        for g in 0..ng {
            for c in 0..ng {
                t[g * ng + c] = pattern(&game.guesses[g], &game.guesses[c]);
            }
        }
        t
    })
}

pub struct Human<'a> {
    pub game: &'a Game,
    pub p: Params,
    zipf: Vec<f32>,
    /// Allowed-guess indices of the vocabulary (most common first).
    pub vocab: Vec<usize>,
    in_vocab: Vec<bool>,
    mask: Vec<u32>,
    weight: [f32; 26],
    /// Words the opening phase may choose from: the vocabulary plus the first word.
    pool: Vec<usize>,
    first: usize,
    /// Optional table: pattern after guess 1 -> guess 2 (used while more than `handoff` words fit).
    pub second_table: Option<Vec<Option<usize>>>,
    /// Trap rule: after a guess with at least this many greens (turn >= 3), widen the candidate list to every allowed word that fits.
    pub trap: Option<u32>,
    /// Frequency prior used to weight the widened candidates.
    pub trap_prior: f32,
    /// Trap rule only fires when at most this many vocabulary candidates remain.
    pub trap_cmax: usize,
    /// Memo for rule-N exploration picks, keyed by (tried letters, absent letters).
    pick_cache: std::sync::Mutex<std::collections::HashMap<(u32, u32), Option<usize>>>,
    /// Memo for by-hand entropy picks, keyed by the exact candidate list.
    entropy_cache: std::sync::Mutex<std::collections::HashMap<Vec<usize>, usize>>,
}

pub struct Played {
    pub history: Vec<(usize, u8)>,
    /// Candidates (vocabulary words that fit) after each guess; `cands_before[0]` is the vocab size.
    pub cands_after: Vec<usize>,
    pub solved_in: usize,
    /// Number of guesses made before the by-hand entropy phase started, if it ever did.
    pub handoff_after: Option<usize>,
    pub truth_in_vocab: bool,
}

impl<'a> Human<'a> {
    pub fn new(game: &'a Game, zipf_path: &str, p: Params) -> Self {
        let zipf = crate::strategies::load_zipf_by_guess(zipf_path, game);
        let mut order: Vec<usize> = (0..game.guesses.len()).collect();
        order.sort_by(|&a, &b| zipf[b].partial_cmp(&zipf[a]).unwrap().then(a.cmp(&b)));
        let vocab: Vec<usize> = order[..p.vocab_size.min(order.len())].to_vec();
        let mut in_vocab = vec![false; game.guesses.len()];
        for &v in &vocab {
            in_vocab[v] = true;
        }
        let mask: Vec<u32> = game
            .guesses
            .iter()
            .map(|w| w.iter().fold(0u32, |m, &c| m | 1 << (c - b'a')))
            .collect();
        // Letter weights: document frequency over all allowed words.
        let mut weight = [0f32; 26];
        for m in &mask {
            for l in 0..26 {
                if m >> l & 1 == 1 {
                    weight[l] += 1.0;
                }
            }
        }
        let n = game.guesses.len() as f32;
        for w in weight.iter_mut() {
            *w /= n;
        }
        let first = game
            .guesses
            .iter()
            .position(|g| g == p.first.to_lowercase().as_bytes())
            .unwrap_or_else(|| panic!("first word {} not in guess list", p.first));
        let mut pool = vocab.clone();
        if !in_vocab[first] {
            pool.push(first);
        }
        Human { game, p, zipf, vocab, in_vocab, mask, weight, pool, first, second_table: None, trap: None, trap_prior: 1.0, trap_cmax: usize::MAX, pick_cache: Default::default(), entropy_cache: Default::default() }
    }

    /// The memorized exploration sequence under rule N (feedback-independent).
    pub fn fixed_sequence(&self, len: usize) -> Vec<String> {
        let mut tried = self.mask[self.first];
        let mut out = vec![word_str(self.word(self.first))];
        while out.len() < len {
            match self.opening_pick(tried, 0, &[0u8; 26], false) {
                Some(g) => {
                    tried |= self.mask[g];
                    out.push(word_str(self.word(g)));
                }
                None => break,
            }
        }
        out
    }

    /// Change the first guess (cheap; keeps the vocabulary).
    pub fn set_first(&mut self, g: usize) {
        self.pool.truncate(self.vocab.len());
        if !self.in_vocab[g] {
            self.pool.push(g);
        }
        self.first = g;
        self.p.first = word_str(self.word(g)).to_lowercase();
    }

    pub fn zipf(&self, g: usize) -> f32 {
        self.zipf[g]
    }

    fn pat(&self, g: usize, c: usize) -> u8 {
        gg_table(self.game)[g * self.game.guesses.len() + c]
    }

    fn word(&self, g: usize) -> &Word {
        &self.game.guesses[g]
    }

    /// Pick an exploration guess. `yellow`: per letter, the positions it may still be tried in
    /// (only letters currently yellow and not located), used by rule Y.
    fn opening_pick(
        &self,
        tried: u32,
        absent: u32,
        yellow_free: &[u8; 26],
        use_yellow: bool,
    ) -> Option<usize> {
        if !use_yellow {
            if let Some(&hit) = self.pick_cache.lock().unwrap().get(&(tried, absent)) {
                return hit;
            }
            let r = self.opening_pick_uncached(tried, absent, yellow_free, false);
            self.pick_cache.lock().unwrap().insert((tried, absent), r);
            return r;
        }
        self.opening_pick_uncached(tried, absent, yellow_free, use_yellow)
    }

    fn opening_pick_uncached(
        &self,
        tried: u32,
        absent: u32,
        yellow_free: &[u8; 26],
        use_yellow: bool,
    ) -> Option<usize> {
        let best = |strict: bool| -> Option<usize> {
            let mut best: Option<(f32, f32, usize)> = None;
            for &g in &self.pool {
                let m = self.mask[g];
                if m & absent != 0 || (strict && m & tried != 0) {
                    continue;
                }
                if self.p.opening == Opening::B {
                    let v = m & VOWELS;
                    if v.count_ones() > 1 || (v != 0 && v & tried != 0 && tried & VOWELS != VOWELS) {
                        continue;
                    }
                }
                let mut s = 0.0;
                for l in 0..26 {
                    if (m & !tried) >> l & 1 == 1 {
                        s += self.weight[l];
                    }
                }
                if use_yellow {
                    let w = self.word(g);
                    for (pos, &c) in w.iter().enumerate() {
                        let l = (c - b'a') as usize;
                        if yellow_free[l] >> pos & 1 == 1 {
                            s += self.p.beta * self.weight[l];
                        }
                    }
                }
                if s <= 0.0 {
                    continue;
                }
                let better = match best {
                    None => true,
                    Some((bs, bz, bg)) => {
                        s > bs || (s == bs && (self.zipf[g] > bz || (self.zipf[g] == bz && g < bg)))
                    }
                };
                if better {
                    best = Some((s, self.zipf[g], g));
                }
            }
            best.map(|b| b.2)
        };
        if self.p.reuse == Reuse::N {
            best(true).or_else(|| best(false))
        } else {
            best(false)
        }
    }

    /// By-hand entropy step: the guess that best splits `cands` (uniform over candidates).
    fn entropy_pick(&self, cands: &[usize]) -> usize {
        if cands.len() == 1 {
            return cands[0];
        }
        if self.p.prior == 0.0 {
            if let Some(&g) = self.entropy_cache.lock().unwrap().get(cands) {
                return g;
            }
            let g = self.entropy_pick_uncached(cands);
            self.entropy_cache.lock().unwrap().insert(cands.to_vec(), g);
            return g;
        }
        self.entropy_pick_uncached(cands)
    }

    fn entropy_pick_uncached(&self, cands: &[usize]) -> usize {
        let pool = self.default_pool(cands);
        self.entropy_pick_in(cands, &pool, self.p.prior)
    }

    fn default_pool(&self, cands: &[usize]) -> Vec<usize> {
        match self.p.end_pool {
            EndPool::Cands => cands.to_vec(),
            EndPool::All => (0..self.game.guesses.len()).collect(),
            EndPool::Vocab => {
                let mut v = self.vocab.clone();
                if !v.iter().any(|&x| x == self.first) {
                    v.push(self.first);
                }
                v
            }
        }
    }

    fn entropy_pick_in(&self, cands: &[usize], pool: &[usize], prior: f32) -> usize {
        let wts: Vec<f64> = cands.iter().map(|&c| ((prior * self.zipf[c]) as f64).exp()).collect();
        let total: f64 = wts.iter().sum();
        let mut best: Option<(f64, bool, f32, usize)> = None;
        let mut buf: Vec<(u8, f64)> = Vec::with_capacity(cands.len());
        for &g in pool {
            // Sparse entropy: only the (few) candidates matter, so sort their patterns instead of
            // scanning all 243 buckets for every pool word.
            buf.clear();
            for (i, &c) in cands.iter().enumerate() {
                buf.push((self.pat(g, c), wts[i]));
            }
            buf.sort_unstable_by_key(|x| x.0);
            let mut h = 0.0f64;
            let mut k = 0;
            while k < buf.len() {
                let pv = buf[k].0;
                let mut m = 0.0;
                while k < buf.len() && buf[k].0 == pv {
                    m += buf[k].1;
                    k += 1;
                }
                let q = m / total;
                h -= q * q.log2();
            }
            // Round so float noise doesn't beat the "prefer a candidate" tie-break.
            let h = (h * 1e9).round() / 1e9;
            let is_c = cands.contains(&g);
            let better = match best {
                None => true,
                Some((bh, bc, bz, bg)) => {
                    h > bh
                        || (h == bh
                            && (is_c && !bc
                                || (is_c == bc && (self.zipf[g] > bz || (self.zipf[g] == bz && g < bg)))))
                }
            };
            if better {
                best = Some((h, is_c, self.zipf[g], g));
            }
        }
        best.unwrap().3
    }

    /// Most common word consistent with the history among *all* allowed words (last resort).
    fn fallback_any(&self, history: &[(usize, u8)]) -> usize {
        (0..self.game.guesses.len())
            .filter(|&c| history.iter().all(|&(g, p)| self.pat(g, c) == p))
            .max_by(|&a, &b| self.zipf[a].partial_cmp(&self.zipf[b]).unwrap().then(b.cmp(&a)))
            .unwrap_or(self.first)
    }

    /// True when the trap rule is on and the last guess had at least `trap` greens.
    fn trap_hit(&self, history: &[(usize, u8)], turn: usize, ncands: usize) -> bool {
        match (self.trap, history.last()) {
            (Some(k), Some(&(_, p))) if turn >= 3 && ncands <= self.trap_cmax => {
                let mut q = p;
                let mut greens = 0;
                for _ in 0..5 {
                    if q % 3 == 2 {
                        greens += 1;
                    }
                    q /= 3;
                }
                greens >= k
            }
            _ => false,
        }
    }

    pub fn play(&self, truth: &Word) -> Played {
        let mut cands: Vec<usize> = self.vocab.clone();
        let mut history: Vec<(usize, u8)> = Vec::new();
        let mut cands_after = Vec::new();
        let mut handoff_after = None;
        let (mut tried, mut absent, mut present, mut green) = (0u32, 0u32, 0u32, 0u32);
        // For each letter, bit p set if it may still be tested at position p while yellow.
        let mut yellow_free = [0u8; 26];
        let truth_in_vocab = self.vocab.iter().any(|&v| self.word(v) == truth);
        let mut solved_in = 0;

        for turn in 0..MAX_TURNS {
            let guess = if turn == 0 {
                self.first
            } else if self.trap_hit(&history, turn, cands.len()) {
                handoff_after.get_or_insert(turn);
                let wide: Vec<usize> = (0..self.game.guesses.len())
                    .filter(|&c| history.iter().all(|&(g, p)| self.pat(g, c) == p))
                    .collect();
                if wide.len() <= 1 {
                    wide.first().copied().unwrap_or(self.first)
                } else {
                    let mut pool = self.default_pool(&wide);
                    pool.extend(wide.iter().copied());
                    self.entropy_pick_in(&wide, &pool, self.trap_prior)
                }
            } else if !cands.is_empty() && cands.len() <= self.p.handoff {
                handoff_after.get_or_insert(turn);
                self.entropy_pick(&cands)
            } else if cands.is_empty() {
                self.fallback_any(&history)
            } else {
                let from_table = if turn == 1 {
                    self.second_table.as_ref().and_then(|t| t[history[0].1 as usize])
                } else {
                    None
                };
                let use_y = self.p.reuse == Reuse::Y && turn >= 2;
                from_table.unwrap_or_else(|| {
                    self.opening_pick(tried, absent, &yellow_free, use_y).unwrap_or_else(|| {
                        *cands
                            .iter()
                            .max_by(|&&a, &&b| self.zipf[a].partial_cmp(&self.zipf[b]).unwrap().then(b.cmp(&a)))
                            .unwrap()
                    })
                })
            };
            let pat = pattern(self.word(guess), truth);
            history.push((guess, pat));
            if pat == SOLVED {
                solved_in = turn + 1;
                cands_after.push(1);
                break;
            }
            cands.retain(|&c| self.pat(guess, c) == pat);
            cands_after.push(cands.len());

            // Update what we know.
            let w = self.word(guess);
            let mut q = pat;
            let mut marks = [0u8; 5];
            for m in marks.iter_mut() {
                *m = q % 3;
                q /= 3;
            }
            for i in 0..5 {
                let l = (w[i] - b'a') as usize;
                tried |= 1 << l;
                match marks[i] {
                    2 => {
                        present |= 1 << l;
                        green |= 1 << l;
                    }
                    1 => {
                        present |= 1 << l;
                    }
                    _ => {}
                }
            }
            for l in 0..26 {
                // Letter is absent if it appears in the guess and never as yellow/green there.
                let appears = (0..5).any(|i| (w[i] - b'a') as usize == l);
                let hit = (0..5).any(|i| (w[i] - b'a') as usize == l && marks[i] > 0);
                if appears && !hit {
                    absent |= 1 << l;
                }
            }
            // Yellow letters (present, not yet green) may be re-tested in positions not tried yet.
            for l in 0..26 {
                yellow_free[l] = 0;
                if present >> l & 1 == 1 && green >> l & 1 == 0 {
                    let mut free = 0b11111u8;
                    for &(g, _) in &history {
                        for i in 0..5 {
                            if (self.word(g)[i] - b'a') as usize == l {
                                free &= !(1 << i);
                            }
                        }
                    }
                    yellow_free[l] = free;
                }
            }
        }
        Played { history, cands_after, solved_in, handoff_after, truth_in_vocab }
    }

    /// Pretty-print one game: guess, colors, how many vocabulary words still fit.
    pub fn show(&self, truth: &Word) -> String {
        let r = self.play(truth);
        let mut s = format!("answer {}\n", word_str(truth));
        for (i, &(g, p)) in r.history.iter().enumerate() {
            let phase = match r.handoff_after {
                Some(h) if i >= h => "by-hand entropy",
                _ if i == 0 => "opener",
                _ => "explore",
            };
            s += &format!(
                "  {}. {} {}  fit now: {:>4}  [{}]\n",
                i + 1,
                word_str(self.word(g)),
                pattern_str(p),
                r.cands_after[i],
                phase
            );
        }
        s
    }
}

pub struct Summary {
    pub n: usize,
    pub avg: f64,
    pub fails: usize,
    pub worst: usize,
    pub dist: Vec<usize>,
    pub reached_handoff: usize,
    pub avg_handoff_turn: f64,
    pub outside_vocab: usize,
}

pub fn evaluate(h: &Human, truths: &[Word]) -> Summary {
    let rs: Vec<Played> = truths.par_iter().map(|t| h.play(t)).collect();
    let n = rs.len();
    let mut dist = vec![0usize; MAX_TURNS + 1];
    for r in &rs {
        dist[r.solved_in] += 1;
    }
    let hand: Vec<usize> = rs.iter().filter_map(|r| r.handoff_after).collect();
    Summary {
        n,
        avg: rs.iter().map(|r| r.solved_in).sum::<usize>() as f64 / n as f64,
        fails: rs.iter().filter(|r| r.solved_in > 6 || r.solved_in == 0).count(),
        worst: rs.iter().map(|r| r.solved_in).max().unwrap_or(0),
        dist,
        reached_handoff: hand.len(),
        avg_handoff_turn: if hand.is_empty() { 0.0 } else { hand.iter().sum::<usize>() as f64 / hand.len() as f64 },
        outside_vocab: rs.iter().filter(|r| !r.truth_in_vocab).count(),
    }
}

impl Summary {
    pub fn line(&self, label: &str) -> String {
        format!(
            "{label:<34} n={:<5} avg {:.4}  fails {:>3} ({:>4.2}%)  worst {:>2}  handoff {:>5.1}% (after guess {:.1})  truth outside vocab {:>3}",
            self.n,
            self.avg,
            self.fails,
            100.0 * self.fails as f64 / self.n as f64,
            self.worst,
            100.0 * self.reached_handoff as f64 / self.n as f64,
            self.avg_handoff_turn,
            self.outside_vocab
        )
    }

    pub fn dist_line(&self) -> String {
        self.dist
            .iter()
            .enumerate()
            .filter(|&(_, &c)| c > 0)
            .map(|(k, &c)| format!("{k}:{c}"))
            .collect::<Vec<_>>()
            .join(" ")
    }
}
