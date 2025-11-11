use rayon::prelude::*;
use rustc_hash::{FxHashMap, FxHashSet};

use std::hash::{Hash, Hasher};
use xxhash_rust::xxh3::Xxh3;

use std::sync::Mutex;
type BandHash = u64;

type Bucket = FxHashSet<usize>;

type BandMap = FxHashMap<BandHash, Bucket>;

pub fn bucket_document(
    doc_id: usize,
    signature: &[u64],
    b_bands: usize,
    r_rows: usize,
    lsh_buckets: &mut [BandMap],
) {
    for j in 0..b_bands {
        let start = j * r_rows;
        let end = (j + 1) * r_rows;

        let band_slice = &signature[start..end];

        let mut hasher = Xxh3::new();
        band_slice.hash(&mut hasher);
        let band_hash = hasher.finish();

        lsh_buckets[j].entry(band_hash).or_default().insert(doc_id);
    }
}

#[allow(dead_code)]
pub fn find_similar_buckets(
    lsh_buckets: Vec<BandMap>,
) -> FxHashMap<u64, Vec<usize>> {
    use std::sync::Mutex;
    
    let result = Mutex::new(FxHashMap::default());
    
    lsh_buckets
        .into_par_iter()
        .enumerate()
        .for_each(|(band_idx, band_map)| {
            let mut local_buckets = Vec::new();
            
            for (band_hash, bucket) in band_map.into_iter() {
                let len = bucket.len();
                // Only keep buckets with 2+ documents and within size limit
                if len >= 2 {
                    let mut docs: Vec<usize> = bucket.into_iter().collect();
                    docs.sort_unstable();
                    
                    // Create unique hash combining band index and band hash
                    let unique_hash = band_hash.wrapping_mul(1000000007).wrapping_add(band_idx as u64);
                    local_buckets.push((unique_hash, docs));
                }
            }
            
            if !local_buckets.is_empty() {
                let mut map = result.lock().unwrap();
                map.extend(local_buckets);
            }
        });
    
    result.into_inner().unwrap()
}


#[allow(dead_code)]
pub fn find_candidate_pairs(
    lsh_buckets: Vec<BandMap>,
    max_bucket_size: usize,
) -> FxHashSet<(usize, usize)> {
    
    let result = Mutex::new(FxHashSet::default());
    
    lsh_buckets
        .into_par_iter()
        .for_each(|band_map| {
            for (_, bucket) in band_map.into_iter() {
                let len = bucket.len();
                if len < 2 || len > max_bucket_size {
                    continue;
                }
                
                let mut docs: Vec<usize> = bucket.into_iter().collect();
                docs.sort_unstable();
                
                let mut local_pairs = Vec::with_capacity((docs.len() * (docs.len() - 1)) / 2);
                for i in 0..docs.len() {
                    for j in (i + 1)..docs.len() {
                        local_pairs.push((docs[i], docs[j]));
                    }
                }
                
                let mut set = result.lock().unwrap();
                set.extend(local_pairs);
            }
        });
    
    result.into_inner().unwrap()
}

struct UnionFind {
    parent: Vec<usize>,
    rank: Vec<usize>,
}

impl UnionFind {
    fn new(n: usize) -> Self {
        Self {
            parent: (0..n).collect(),
            rank: vec![0; n],
        }
    }

    fn find(&mut self, x: usize) -> usize {
        if self.parent[x] != x {
            self.parent[x] = self.find(self.parent[x]); // Path compression
        }
        self.parent[x]
    }

    fn union(&mut self, x: usize, y: usize) {
        let root_x = self.find(x);
        let root_y = self.find(y);

        if root_x != root_y {
            // Union by rank
            if self.rank[root_x] < self.rank[root_y] {
                self.parent[root_x] = root_y;
            } else if self.rank[root_x] > self.rank[root_y] {
                self.parent[root_y] = root_x;
            } else {
                self.parent[root_y] = root_x;
                self.rank[root_x] += 1;
            }
        }
    }
}


#[allow(dead_code)]
pub fn find_document_clusters(
    lsh_buckets: Vec<BandMap>,
    num_documents: usize,
    max_bucket_size: usize,
    min_cluster_size: usize,
) -> FxHashMap<usize, Vec<usize>> {
    let mut observed_docs: FxHashSet<usize> = FxHashSet::default();
    let mut max_observed: usize = 0;
    for band_map in &lsh_buckets {
        for (_band_hash, bucket) in band_map.iter() {
            for &doc_id in bucket.iter() {
                observed_docs.insert(doc_id);
                if doc_id > max_observed {
                    max_observed = doc_id;
                }
            }
        }
    }

    let needed = if max_observed + 1 > num_documents {
        max_observed + 1
    } else {
        num_documents
    };

    let mut uf = UnionFind::new(needed);

    for band_map in lsh_buckets {
        for (_band_hash, bucket) in band_map {
            let len = bucket.len();
            if len >= 2 && len <= max_bucket_size {
                let docs: Vec<usize> = bucket.into_iter().collect();

                for i in 0..docs.len() {
                    for j in (i + 1)..docs.len() {
                        let a = docs[i];
                        let b = docs[j];
                        if a < needed && b < needed {
                            uf.union(a, b);
                        }
                    }
                }
            }
        }
    }

    let mut clusters: FxHashMap<usize, Vec<usize>> = FxHashMap::default();
    for &doc_id in observed_docs.iter() {
        if doc_id < needed {
            let root = uf.find(doc_id);
            clusters.entry(root).or_default().push(doc_id);
        }
    }
    
    let filtered_clusters: FxHashMap<usize, Vec<usize>> = clusters
        .into_iter()
        .filter(|(_, docs)| docs.len() >= min_cluster_size)
        .map(|(_, mut docs)| {
            docs.sort_unstable();
            docs
        })
        .enumerate()
        .map(|(idx, docs)| (idx, docs))
        .collect();
    
    filtered_clusters
}
