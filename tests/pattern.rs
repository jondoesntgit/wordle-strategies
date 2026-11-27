use wordle::{pattern, pattern_str};

fn p(g: &str, a: &str) -> String {
    let w = |s: &str| {
        let b = s.as_bytes();
        [b[0], b[1], b[2], b[3], b[4]]
    };
    pattern_str(pattern(&w(g), &w(a)))
}

#[test]
fn basic() {
    assert_eq!(p("crane", "crane"), "🟩🟩🟩🟩🟩");
    assert_eq!(p("crane", "build"), "⬛⬛⬛⬛⬛");
    assert_eq!(p("crane", "react"), "🟨🟨🟩⬛🟨");
}

#[test]
fn repeated_letters() {
    // Only one E in the answer: the green one wins, the other is gray.
    assert_eq!(p("geese", "those"), "⬛⬛⬛🟩🟩");
    // Two Ls guessed, two in answer, neither in place: both yellow.
    assert_eq!(p("llama", "hello"), "🟨🟨⬛⬛⬛");
    // Yellows assigned left to right only while copies remain.
    assert_eq!(p("speed", "abide"), "⬛⬛🟨⬛🟨");
    assert_eq!(p("eerie", "there"), "🟨⬛🟨⬛🟩");
}
