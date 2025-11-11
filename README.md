# Static Analytic

This Python project involves two fundamental topics in data engineering: **finding similar items** and **discovering frequent patterns**.

## Part 1: Finding Similar Items

**Dataset:** [Enron Email Dataset](https://www.kaggle.com/datasets/wcukierski/enron-email-dataset)

### **Clean the data**  
   - Extract sender, recipients, subject, and body.  
   - Lowercase, remove punctuation and numbers, normalize spaces.  
   - This is to makes shingling, MinHashing, and LSH faster.


## shingling_rs.rs – Text to Shingles
Creates shingles from text documents.

- **`create_shingle_word`**: Splits text into words, creates k-word shingles, hashes each shingle using xxHash  
  - Example: `"hello world today"` with k=2 → `{"hello world", "world today"}`
- **`create_shingle_char`**: Same but for character-level shingles
- **Purpose**: Convert variable-length text into fixed sets of hash values for similarity comparison

---

## minHashing_rs.rs – Shingles to Signatures
Compresses shingle sets into compact MinHash signatures.

- **`generate_hash_coeffs`**: Creates random coefficients (a, b) for hash functions
- **`create_signature`**: Applies m hash functions to shingles, keeps minimum hash per function  
  - Transforms large shingle sets (~1000s of hashes) → small signatures (m values, e.g., 200)
- **Purpose**: Efficiently estimate Jaccard similarity without storing full shingle sets

---

## lsh_rs.rs – Finding Similar Documents
Uses Locality Sensitive Hashing to find similar document pairs/clusters efficiently.

- **`bucket_document`**: Splits signature into b bands, hashes each band, places doc in buckets  
  - Documents with identical band hashes → likely similar
- **`find_candidate_pairs`**: Extracts all pairs from buckets (for evaluation/testing)
- **`find_document_clusters`**: Uses Union-Find to merge documents that collide in any band  
  - Result: Groups of similar documents (clusters)
- **Purpose**: Avoid comparing all O(n²) pairs — only check documents that collide in LSH buckets

---
## 1.4 Analysis
### Testing parameters

| m_hashes | b_bands | k_shingle | total_lsh_pairs | total_ground_truth_pairs | tp   | fp   | tn        | fn | precision | recall   | f1_score | accuracy | avg_similarity_lsh_pairs | avg_similarity_gt_pairs | actual_collision_rate |
|-----------|----------|------------|-----------------|--------------------------|------|------|-----------|----|------------|----------|-----------|-----------|---------------------------|--------------------------|------------------------|
| 200       | 10       | 3          | 2138            | 1960                     | 1949 | 189  | 49992851  | 11 | 0.9116     | 0.994388 | 0.951196  | 0.999996  | 0.984538                  | 0.994884                 | 0.994388               |
| 200       | 20       | 3          | 2843            | 1540                     | 1540 | 1303 | 49992157  | 0  | 0.541681   | 1        | 0.702715  | 0.999974  | 0.904209                  | 0.99503                  | 1                      |
| 200       | 40       | 3          | 7011            | 1644                     | 1644 | 5367 | 49987989  | 0  | 0.234489   | 1        | 0.379896  | 0.999893  | 0.68604                   | 0.992327                 | 1                      |
| 200       | 50       | 3          | 10194           | 1580                     | 1580 | 8614 | 49984806  | 0  | 0.154993   | 1        | 0.268388  | 0.999828  | 0.569125                  | 0.99526                  | 1                      |
| 100       | 20       | 3          | 5153            | 1738                     | 1738 | 3415 | 49989847  | 0  | 0.337279   | 1        | 0.504426  | 0.999932  | 0.781691                  | 0.994365                 | 1                      |
| 200       | 20       | 3          | 3749            | 1998                     | 1998 | 1751 | 49991251  | 0  | 0.532942   | 1        | 0.695319  | 0.999965  | 0.89527                   | 0.996474                 | 1                      |
| 400       | 20       | 3          | 2097            | 1577                     | 1575 | 522  | 49992901  | 2  | 0.751073   | 0.998732 | 0.857376  | 0.99999   | 0.963506                  | 0.992304                 | 0.998732               |
| 200       | 20       | 2          | 3713            | 1577                     | 1577 | 2136 | 49991287  | 0  | 0.424724   | 1        | 0.596219  | 0.999957  | 0.881523                  | 0.990827                 | 1                      |
| 200       | 20       | 3          | 3044            | 1541                     | 1541 | 1503 | 49991956  | 0  | 0.506242   | 1        | 0.672192  | 0.99997   | 0.893106                  | 0.995237                 | 1                      |
| 200       | 20       | 4          | 3734            | 1695                     | 1695 | 2039 | 49941281  | 0  | 0.453937   | 1        | 0.624424  | 0.999959  | 0.853422                  | 0.995841                 | 1                      |
| 200       | 20       | 5          | 1908            | 1243                     | 1243 | 665  | 49753392  | 0  | 0.651468   | 1        | 0.788956  | 0.999987  | 0.911904                  | 0.995964                 | 1                      |

![alt text](image.png)

### Effects of LSH Parameter Changes

#### Number of Hashes (m)
- **Increase m:** Longer MinHash signatures → more accurate similarity estimates, higher computation and storage.  
- **Decrease m:** Faster computation, but collisions become noisier → less stable precision/recall.

#### Number of Bands (b)
- **Increase b:** More bands, fewer rows per band → lowers similarity threshold → higher recall, lower precision.  
- **Decrease b:** Fewer bands, more rows per band → raises similarity threshold → higher precision, lower recall.

#### Shingle Size (k)
- **Increase k:** Larger shingles → documents appear less similar → **fewer collisions, higher precision**.  
- **Decrease k:** Smaller shingles → more overlap captured → **more collisions, higher recall but more false positives**.



Parameter choice:
200 hashes, 10 bands, and 5-shingles.
This is because it gives a high-precision LSH (≈ Jaccard ≥ 0.9).
Small number of bands makes collisions stricter and larger shingles reduce noise from small overlaps.
200 hashes for speed over 400.

Results of chosen parameters
```
========== STARTING TEST ==========
File: enron-email-dataset/cleaned_emails.csv
Parameters:
  K-Shingle: 5
  MinHash Signatures (m): 200
  LSH Bands (b): 10
  LSH Rows (r): 20
  Jaccard Threshold: 0.90
  Max Bucket Size: 10000
  Est. Tipping Point: 0.891
===================================
Found 1217 LSH candidate pairs in 0.00s
Computing ground truth pairs (Jaccard similarity >= 0.90)...
Found 1083 ground truth pairs in 7.91s
Evaluating results...
Computing collision probability analysis...
Collision analysis completed in 0.00s
Evaluation completed in 0.00s

===== EVALUATION METRICS =====
True Positives (TP):  1075
False Positives (FP): 142
True Negatives (TN):  49734126
False Negatives (FN): 8
------------------------------
Ground Truth Similar Pairs: 1083
LSH Candidate Pairs:        1217
------------------------------
Precision: 0.8833 (88.33%)
Recall:    0.9926 (99.26%)
F1 Score:  0.9348
Accuracy:  1.0000 (100.00%)
==============================
```


### LSH S-Curve

In LSH, the chance that two items end up in the same bucket depends on how similar they are.  
Which follows an S-shaped curve where dissimilar pairs rarely collide, and very similar pairs almost always do.  
The point where the curve rises sharply is the tipping point.

Tipping Point: 

$$ 
t \approx (1/b)^{1/r}
 $$

b = band
r = rows per band
---

### For the chosen parameters:
- **m = 200**
- **b = 10**
- **r = 20**

$$ 
t = (1/10)^{1/20} \approx 0.891
 $$

---

## 3. Experimental Results
| Metric | Value |
|--------|-------|
| True Positives | 1,075 |
| False Positives | 142 |
| False Negatives | 8 |
| Precision | 88.33% |
| Recall | 99.26% |
| F1 Score | 0.9348 |
| LSH Candidates | 1,217 |
| Ground Truth Pairs | 1,083 |
| Avg LSH Similarity | 0.9845 |
| Collision Rate | 99.44% |




### S-Curve Validation
| Theoretical Prediction | Expected | Actual |
|------------------------|----------|--------|
| Tipping point vs threshold | 0.891 | ≈ 0.90|
| Recall at s≥0.90 | 60-100% | 99.26% |
| Precision (steep curve) | High | 88.33% |
| Avg similarity of LSH pairs | > 0.90 | 0.9845 |

The results closely follow the theoretical S-curve.  
The observed tipping point also matches the predicted so the LSH setup behaves as expected. 



### Result on full data set
```
Setting up...
Generated 200 hash coefficients in 0.00s
I/O (loading 517401 docs) finished in 1.57s
Starting MinHashing pipeline for 517401 documents...
MinHashing pipeline finished in 5.84s
Bucketing 515797 signatures...
LSH bucketing finished in 1.10s
Finding clusters finished in 0.54s
=====SUMMARY=====
DOCUMENT: enron-email-dataset/cleaned_emails.csv
K-Shingle (k): 5
MinHash Signatures (m): 200
LSH Bands (b): 10
LSH Rows (r): 20
---------------------------------
Est. Tipping Point: 0.891 (89%)
P(collision) at s=0.8: 0.1095 (11%)
---------------------------------

===== CLUSTER DETAILS =====
Total Clusters: 125570
Largest Cluster Size: 1696
Smallest Cluster Size: 2
Average Cluster Size: 3.38
Total Documents in Clusters: 424025

Top 10 Largest Clusters:
  Cluster #1: 1696 documents
  Cluster #2: 1374 documents
  Cluster #3: 1006 documents
  Cluster #4: 466 documents
  Cluster #5: 463 documents
  Cluster #6: 453 documents
  Cluster #7: 431 documents
  Cluster #8: 291 documents
  Cluster #9: 252 documents
  Cluster #10: 232 documents
---------------------------------
Total Time: 7.47s
```





# PCY results

```
Running PCY Algorithm
Min support: 0.01, Hash table size: 1000, Max itemset size: 3
--------------------------------------------------------------------------------
Found 116 frequent 1-itemsets
Bitmap has 895 frequent buckets out of 1000
Found 1126 frequent 2-itemsets
Found 1459 frequent 3-itemsets
--------------------------------------------------------------------------------

Frequent Itemsets Summary:
================================================================================

1-itemsets (116 total):
  {whole milk}: 0.4582 (45.82%)
  {other vegetables}: 0.3766 (37.66%)
  {rolls/buns}: 0.3497 (34.97%)
  {soda}: 0.3135 (31.35%)
  {yogurt}: 0.2830 (28.30%)
  {tropical fruit}: 0.2337 (23.37%)
  {root vegetables}: 0.2306 (23.06%)
  {bottled water}: 0.2137 (21.37%)
  {sausage}: 0.2060 (20.60%)
  {citrus fruit}: 0.1855 (18.55%)

2-itemsets (1126 total):
  {other vegetables, whole milk}: 0.1914 (19.14%)
  {rolls/buns, whole milk}: 0.1786 (17.86%)
  {soda, whole milk}: 0.1511 (15.11%)
  {whole milk, yogurt}: 0.1506 (15.06%)
  {other vegetables, rolls/buns}: 0.1467 (14.67%)
  {other vegetables, soda}: 0.1242 (12.42%)
  {other vegetables, yogurt}: 0.1203 (12.03%)
  {rolls/buns, soda}: 0.1198 (11.98%)
  {tropical fruit, whole milk}: 0.1165 (11.65%)
  {root vegetables, whole milk}: 0.1131 (11.31%)

3-itemsets (1459 total):
  {other vegetables, rolls/buns, whole milk}: 0.0821 (8.21%)
  {other vegetables, whole milk, yogurt}: 0.0718 (7.18%)
  {other vegetables, soda, whole milk}: 0.0693 (6.93%)
  {rolls/buns, whole milk, yogurt}: 0.0659 (6.59%)
  {rolls/buns, soda, whole milk}: 0.0652 (6.52%)
  {bottled water, other vegetables, whole milk}: 0.0562 (5.62%)
  {soda, whole milk, yogurt}: 0.0544 (5.44%)
  {other vegetables, rolls/buns, soda}: 0.0526 (5.26%)
  {other vegetables, rolls/buns, yogurt}: 0.0523 (5.23%)
  {other vegetables, tropical fruit, whole milk}: 0.0505 (5.05%)

========================================================================================================================

Generating association rules (min confidence: 0.2)...

Top 10 Association Rules (sorted by confidence):
========================================================================================================================
1. {domestic eggs, meat} => {whole milk}
   Confidence: 0.7843 (78.43%), Support: 0.0103 (1.03%), Lift: 1.7118

2. {chocolate, fruit/vegetable juice} => {whole milk}
   Confidence: 0.7500 (75.00%), Support: 0.0108 (1.08%), Lift: 1.6369

3. {hamburger meat, pip fruit} => {whole milk}
   Confidence: 0.7031 (70.31%), Support: 0.0115 (1.15%), Lift: 1.5346

4. {butter, cream cheese} => {whole milk}
   Confidence: 0.7000 (70.00%), Support: 0.0108 (1.08%), Lift: 1.5278

5. {ham, pastry} => {whole milk}
   Confidence: 0.6964 (69.64%), Support: 0.0100 (1.00%), Lift: 1.5200

6. {chocolate, pip fruit} => {whole milk}
   Confidence: 0.6933 (69.33%), Support: 0.0133 (1.33%), Lift: 1.5132

7. {brown bread, curd} => {whole milk}
   Confidence: 0.6795 (67.95%), Support: 0.0136 (1.36%), Lift: 1.4830

8. {domestic eggs, pastry} => {whole milk}
   Confidence: 0.6757 (67.57%), Support: 0.0192 (1.92%), Lift: 1.4747

9. {ham, yogurt} => {whole milk}
   Confidence: 0.6750 (67.50%), Support: 0.0139 (1.39%), Lift: 1.4732

10. {meat, tropical fruit} => {whole milk}
   Confidence: 0.6716 (67.16%), Support: 0.0115 (1.15%), Lift: 1.4659


Total rules found with confidence >= 0.2: 4002
```