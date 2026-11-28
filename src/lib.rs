//! Core Wordle machinery: feedback patterns, a precomputed pattern table,
//! a `Strategy` trait, and a simulator that plays every answer.

use rayon::prelude::*;
use std::fs;

pub mod human;
pub mod pairs;
pub mod strategies;

pub type Word = [u8; 5];

/// Number of distinct feedback patterns (3^5).
pub const NUM_PATTERNS: usize = 243;
/// Pattern value for "all green".
pub const SOLVED: u8 = 242;

/// Feedback for `guess` against `answer`, encoded base 3 per position
/// (0 = gray, 1 = yellow, 2 = green; position 0 is the least significant digit).
/// Handles repeated letters the way Wordle does: greens first, then yellows
/// left to right while unmatched copies of the letter remain in the answer.
pub fn pattern(guess: &Word, answer: &Word) -> u8 {
    let mut marks = [0u8; 5];
    let mut remaining = [0u8; 26];
    for i in 0..5 {
        if guess[i] == answer[i] {
            marks[i] = 2;
        } else {
            remaining[(answer[i] - b'a') as usize] += 1;
        }
    }
    for i in 0..5 {
        if marks[i] == 0 {
            let c = (guess[i] - b'a') as usize;
            if remaining[c] > 0 {
                marks[i] = 1;
                remaining[c] -= 1;
            }
        }
    }
    marks.iter().rev().fold(0u8, |acc, &m| acc * 3 + m)
}

/// Render a pattern as emoji squares, for logs.
pub fn pattern_str(p: u8) -> String {
    let mut p = p;
    (0..5)
        .map(|_| {
            let d = p % 3;
            p /= 3;
            ["⬛", "🟨", "🟩"][d as usize]
        })
        .collect()
}

pub fn load_words(path: &str) -> Vec<Word> {
    fs::read_to_string(path)
        .unwrap_or_else(|e| panic!("reading {path}: {e}"))
        .lines()
        .map(str::trim)
        .filter(|l| l.len() == 5)
        .map(|l| {
            let b = l.as_bytes();
            [b[0], b[1], b[2], b[3], b[4]]
        })
        .collect()
}

pub fn word_str(w: &Word) -> String {
    String::from_utf8_lossy(w).to_uppercase()
}

/// Everything a strategy needs: the word lists and a precomputed
/// `guesses x answers` pattern table.
pub struct Game {
    pub guesses: Vec<Word>,
    pub answers: Vec<Word>,
    /// For each answer, its index in `guesses` (answers are a subset of guesses).
    pub answer_guess_idx: Vec<usize>,
    table: Vec<u8>,
}

impl Game {
    /// `guesses` must contain every answer.
    pub fn new(guesses: Vec<Word>, answers: Vec<Word>) -> Self {
        let n = answers.len();
        let mut table = vec![0u8; guesses.len() * n];
        table
            .par_chunks_mut(n)
            .zip(guesses.par_iter())
            .for_each(|(row, g)| {
                for (cell, a) in row.iter_mut().zip(&answers) {
                    *cell = pattern(g, a);
                }
            });
        let answer_guess_idx = answers
            .iter()
            .map(|a| {
                guesses
                    .iter()
                    .position(|g| g == a)
                    .unwrap_or_else(|| panic!("answer {} not in guess list", word_str(a)))
            })
            .collect();
        Game { guesses, answers, answer_guess_idx, table }
    }

    #[inline]
    pub fn pat(&self, guess: usize, answer: usize) -> u8 {
        self.table[guess * self.answers.len() + answer]
    }

    /// Bucket sizes of `candidates` (answer indices) under `guess`.
    #[inline]
    pub fn buckets(&self, guess: usize, candidates: &[u16]) -> [u16; NUM_PATTERNS] {
        let row = &self.table[guess * self.answers.len()..];
        let mut counts = [0u16; NUM_PATTERNS];
        for &c in candidates {
            counts[row[c as usize] as usize] += 1;
        }
        counts
    }

    pub fn filter(&self, guess: usize, p: u8, candidates: &[u16]) -> Vec<u16> {
        candidates.iter().copied().filter(|&c| self.pat(guess, c as usize) == p).collect()
    }
}

/// A solving strategy: given the history and remaining candidates, pick a guess
/// (an index into `game.guesses`).
pub trait Strategy: Sync {
    fn name(&self) -> String;
    fn choose(&self, game: &Game, history: &[(usize, u8)], candidates: &[u16]) -> usize;
}

pub struct GameResult {
    pub answer: usize,
    pub guesses: Vec<usize>,
}

/// Hard cap so a broken strategy can't loop forever.
pub const MAX_TURNS: usize = 20;

pub fn play(game: &Game, strat: &dyn Strategy, answer: usize) -> GameResult {
    let mut candidates: Vec<u16> = (0..game.answers.len() as u16).collect();
    let mut history = Vec::new();
    let mut guesses = Vec::new();
    while guesses.len() < MAX_TURNS {
        let g = strat.choose(game, &history, &candidates);
        guesses.push(g);
        let p = game.pat(g, answer);
        if p == SOLVED {
            break;
        }
        candidates = game.filter(g, p, &candidates);
        history.push((g, p));
    }
    GameResult { answer, guesses }
}

pub fn simulate(game: &Game, strat: &dyn Strategy) -> Vec<GameResult> {
    (0..game.answers.len()).into_par_iter().map(|a| play(game, strat, a)).collect()
}

/// For each answer, replay `strat` and record the candidate set at the first turn
/// (after at least one guess) where it has between `lo` and `hi` words.
/// Returns (answer index, candidate set at that moment).
pub fn endgame_sets(
    game: &Game,
    strat: &dyn Strategy,
    lo: usize,
    hi: usize,
) -> Vec<(usize, Vec<u16>)> {
    (0..game.answers.len())
        .into_par_iter()
        .filter_map(|answer| {
            let mut candidates: Vec<u16> = (0..game.answers.len() as u16).collect();
            let mut history = Vec::new();
            for _ in 0..MAX_TURNS {
                if !history.is_empty() && candidates.len() >= lo && candidates.len() <= hi {
                    return Some((answer, candidates));
                }
                let g = strat.choose(game, &history, &candidates);
                let p = game.pat(g, answer);
                if p == SOLVED {
                    return None;
                }
                candidates = game.filter(g, p, &candidates);
                history.push((g, p));
            }
            None
        })
        .collect()
}
