use rustc_hash::FxHashSet;

pub const PRIME_P: u64 = 2_147_483_647;

#[allow(dead_code)]
pub fn create_shingle_word(text: &str, k: usize) -> Option<FxHashSet<u64>> {
    let words: Vec<&str> = text.split_whitespace().collect();
    if words.len() < k {
        return None;
    }
    let shingle_set: FxHashSet<u64> = words
        .windows(k)
        .map(|window| {
            let window_str = window.join(" ");
            xxhash_rust::xxh3::xxh3_64(window_str.as_bytes())
        })
        .collect();

    Some(shingle_set)
}

#[allow(dead_code)]
pub fn create_shingle_char(text: &str, k: usize) -> Option<FxHashSet<u64>> {
    let chars: Vec<char> = text.chars().collect();
    if chars.len() < k {
        return None;
    }
    let shingle_set: FxHashSet<u64> = chars
        .windows(k)
        .map(|window| {
            let window_str: String = window.iter().collect();
            xxhash_rust::xxh3::xxh3_64(window_str.as_bytes())
        })
        .collect();
    Some(shingle_set)
}
