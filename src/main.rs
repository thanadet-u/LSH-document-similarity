mod lsh_rs;
mod minhashing_rs;
mod shingling_rs;
use crate::shingling_rs::PRIME_P;

// --- Imports ---
use rayon::prelude::*;
use rustc_hash::{FxHashMap, FxHashSet};
use std::error::Error;
use std::time::Instant;

type BandMap = FxHashMap<u64, FxHashSet<usize>>;

fn main() -> Result<(), Box<dyn Error>> {
    println!("Setting up...");

    const M_HASHES: usize = 200;
    const B_BANDS: usize = 10;
    const R_ROWS: usize = M_HASHES / B_BANDS;
    const K_SHINGLE: usize = 5;

    // #[allow(dead_code)]
    // const MAX_BUCKET_SIZE: usize = 1500;






    // make hash coeff
    let start_coeffs = Instant::now();
    let coeffs = minhashing_rs::generate_hash_coeffs(M_HASHES);
    println!(
        "Generated {} hash coefficients in {:.2}s",
        M_HASHES,
        start_coeffs.elapsed().as_secs_f64()
    );



   
    // read file
    let file_path = "enron-email-dataset/cleaned_emails.csv";
    let column_name = "cleaned_message";

    let start_io = Instant::now();
    let mut rdr = csv::Reader::from_path(file_path)?;
    let headers = rdr.headers()?;
    let col_index = headers
        .iter()
        .position(|h| h == column_name)
        .ok_or(format!("Column '{}' not found", column_name))?;

    let texts: Vec<String> = rdr
        .records()
        .par_bridge()
        .filter_map(|result| result.ok())
        .map(|record| record.get(col_index).unwrap_or("").to_string())
        .collect();

    let num_docs = texts.len();
    println!(
        "I/O (loading {} docs) finished in {:.2}s",
        num_docs,
        start_io.elapsed().as_secs_f64()
    );
    let total_time = Instant::now();





    // main pipeline, shingling -> minhash
    println!("Starting MinHashing pipeline for {} documents...", num_docs);
    let start_pipeline = Instant::now();

    let signatures: Vec<(usize, Vec<u64>)> = texts
        .par_iter()
        .enumerate()
        .filter_map(
            |(doc_id, text)| match shingling_rs::create_shingle_word(text, K_SHINGLE) {
                Some(shingle_hashes) => {
                    let signature = minhashing_rs::create_signature(&shingle_hashes, &coeffs);
                    Some((doc_id, signature))
                }
                None => None,
            },
        )
        .collect();

    let pipeline_time = start_pipeline.elapsed().as_secs_f64();
    println!("MinHashing pipeline finished in {:.2}s", pipeline_time);

    // LSH 
    println!("Bucketing {} signatures...", signatures.len());
    let start_bucket = Instant::now();

    let mut lsh_buckets: Vec<BandMap> = (0..B_BANDS).map(|_| FxHashMap::default()).collect();

    for (doc_id, signature) in &signatures {
        lsh_rs::bucket_document(*doc_id, signature, B_BANDS, R_ROWS, &mut lsh_buckets);
    }

    let bucket_time = start_bucket.elapsed().as_secs_f64();
    println!("LSH bucketing finished in {:.2}s", bucket_time);

    let start_pairs = Instant::now();

    // let candidate_pairs = lsh_rs::find_candidate_pairs(lsh_buckets, MAX_BUCKET_SIZE);
    let clusters = lsh_rs::find_document_clusters(lsh_buckets, signatures.len(), PRIME_P.try_into().unwrap(), 2);

    let pair_time = start_pairs.elapsed().as_secs_f64();
    println!("Finding clusters finished in {:.2}s", pair_time);
    // println!("Found {} candidate pairs.", candidate_pairs.len());
    let tt = total_time.elapsed().as_secs_f64();

    let r_rows = M_HASHES / B_BANDS;
    let tipping_point = (1.0 / B_BANDS as f64).powf(1.0 / r_rows as f64);
    let target_s: f64 = 0.8;
    let p_at_target_s = 1.0 - (1.0 - target_s.powi(r_rows as i32)).powi(B_BANDS as i32);

    println!("=====SUMMARY=====");
    println!("DOCUMENT: {}", file_path);
    println!("K-Shingle (k): {}", K_SHINGLE);
    println!("MinHash Signatures (m): {}", M_HASHES);
    println!("LSH Bands (b): {}", B_BANDS);
    println!("LSH Rows (r): {}", r_rows);
    println!("---------------------------------");
    println!(
        "Est. Tipping Point: {:.3} ({}%)",
        tipping_point,
        (tipping_point * 100.0).round()
    );
    println!(
        "P(collision) at s={}: {:.4} ({}%)",
        target_s,
        p_at_target_s,
        (p_at_target_s * 100.0).round()
    );
    println!("---------------------------------");

    let mut cluster_sizes: Vec<usize> = clusters.values().map(|docs| docs.len()).collect();
    cluster_sizes.sort_unstable_by(|a, b| b.cmp(a)); 
    
    println!("\n===== CLUSTER DETAILS =====");
    println!("Total Clusters: {}", clusters.len());
    
    if !cluster_sizes.is_empty() {
        println!("Largest Cluster Size: {}", cluster_sizes[0]);
        println!("Smallest Cluster Size: {}", cluster_sizes[cluster_sizes.len() - 1]);
        
        let total_docs_in_clusters: usize = cluster_sizes.iter().sum();
        let avg_cluster_size = total_docs_in_clusters as f64 / clusters.len() as f64;
        println!("Average Cluster Size: {:.2}", avg_cluster_size);
        println!("Total Documents in Clusters: {}", total_docs_in_clusters);
        
        // Show top 10 largest clusters
        println!("\nTop 10 Largest Clusters:");
        for (i, size) in cluster_sizes.iter().take(10).enumerate() {
            println!("  Cluster #{}: {} documents", i + 1, size);
        }
    }
    
    println!("---------------------------------");
    println!("Total Time: {:.2}s", tt);

    Ok(())
}