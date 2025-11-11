use rand::Rng;
use rustc_hash::FxHashSet;

pub use crate::shingling_rs::PRIME_P;

pub struct HashCoefficients {
    pub a: Vec<u64>,
    pub b: Vec<u64>,
}

pub fn generate_hash_coeffs(m: usize) -> HashCoefficients {
    let mut rng = rand::thread_rng();
    let mut a = Vec::with_capacity(m);
    let mut b = Vec::with_capacity(m);

    for _ in 0..m {
        a.push(rng.gen_range(1..PRIME_P));
        b.push(rng.gen_range(0..PRIME_P));
    }
    HashCoefficients { a, b }
}

pub fn create_signature(shingle_set: &FxHashSet<u64>, coeffs: &HashCoefficients) -> Vec<u64> {
    let m_hashes = coeffs.a.len();
    
    let shingles: Vec<u64> = shingle_set.iter().copied().collect();
    
    let mut signature = vec![u64::MAX; m_hashes];
    
    for i in 0..m_hashes {
        let a = coeffs.a[i];
        let b = coeffs.b[i];
        
        let mut min_hash = u64::MAX;
        
        for &s in &shingles {
            let hash_val = a.wrapping_mul(s).wrapping_add(b) % PRIME_P;
            min_hash = min_hash.min(hash_val);
        }
        
        signature[i] = min_hash;
    }    
    signature
}
