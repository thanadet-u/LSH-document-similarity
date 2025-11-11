import csv
from collections import defaultdict
from itertools import combinations
import sys

class PCYAlgorithm:
    
    def __init__(self, min_support, table_size, max_itemset_size):
        self.min_support = min_support
        self.table_size = table_size
        self.max_itemset_size = max_itemset_size
        self.transactions = []
        self.num_transactions = 0
        self.frequent_itemsets = {}  # k -> list of frequent k-itemsets with support
        
    def load_data(self, filename):
        baskets = defaultdict(set)
        
        with open(filename, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                member = row['Member_number'].strip()
                item = row['itemDescription'].strip()
                baskets[member].add(item)
        
        self.transactions = list(baskets.values())
        self.num_transactions = len(self.transactions)
        print(f"Loaded {self.num_transactions} transactions")
        
    def hash_pair(self, item1, item2):
        return (hash((item1, item2)) % self.table_size)
    
    def find_frequent_1_itemsets(self):
        item_counts = defaultdict(int)
        
        for transaction in self.transactions:
            for item in transaction:
                item_counts[item] += 1
        
        min_count = self.min_support * self.num_transactions
        frequent_1 = {}
        
        for item, count in item_counts.items():
            if count >= min_count:
                frequent_1[frozenset([item])] = count
        
        print(f"Found {len(frequent_1)} frequent 1-itemsets")
        return frequent_1
    
    def find_frequent_2_itemsets(self, frequent_1):
        # First pass: Build hash table
        hash_table = [0] * self.table_size
        frequent_items = set(item for itemset in frequent_1.keys() for item in itemset)
        
        for transaction in self.transactions:
            # Only consider frequent items
            items = [item for item in transaction if item in frequent_items]
            # Hash all pairs
            for item1, item2 in combinations(sorted(items), 2):
                bucket = self.hash_pair(item1, item2)
                hash_table[bucket] += 1
        
        # Create bitmap of frequent buckets
        min_count = self.min_support * self.num_transactions
        frequent_buckets = set(i for i, count in enumerate(hash_table) if count >= min_count)
        print(f"Bitmap has {len(frequent_buckets)} frequent buckets out of {self.table_size}")
        
        # Second pass: Count pairs that hash to frequent buckets
        pair_counts = defaultdict(int)
        
        for transaction in self.transactions:
            items = sorted([item for item in transaction if item in frequent_items])
            for item1, item2 in combinations(items, 2):
                bucket = self.hash_pair(item1, item2)
                # Only count if bucket is frequent (PCY optimization)
                if bucket in frequent_buckets:
                    pair_counts[frozenset([item1, item2])] += 1
        
        # Filter by minimum support
        frequent_2 = {pair: count for pair, count in pair_counts.items() 
                      if count >= min_count}
        
        print(f"Found {len(frequent_2)} frequent 2-itemsets")
        return frequent_2
    
    def find_frequent_k_itemsets(self, frequent_k_minus_1):
        k = len(next(iter(frequent_k_minus_1.keys())))
        
        # Generate candidate k-itemsets
        candidates = set()
        itemsets_list = list(frequent_k_minus_1.keys())
        
        for i in range(len(itemsets_list)):
            for j in range(i + 1, len(itemsets_list)):
                union = itemsets_list[i] | itemsets_list[j]
                if len(union) == k + 1:
                    # Check if all k-subsets are frequent (pruning)
                    all_subsets_frequent = True
                    for subset in combinations(union, k):
                        if frozenset(subset) not in frequent_k_minus_1:
                            all_subsets_frequent = False
                            break
                    
                    if all_subsets_frequent:
                        candidates.add(union)
        
        # Count candidates in transactions
        candidate_counts = defaultdict(int)
        
        for transaction in self.transactions:
            trans_set = set(transaction)
            for candidate in candidates:
                if candidate.issubset(trans_set):
                    candidate_counts[candidate] += 1
        
        # Filter by minimum support
        min_count = self.min_support * self.num_transactions
        frequent_k = {itemset: count for itemset, count in candidate_counts.items() 
                      if count >= min_count}
        
        print(f"Found {len(frequent_k)} frequent {k+1}-itemsets")
        return frequent_k
    
    def run(self):
        print(f"\nRunning PCY Algorithm")
        print(f"Min support: {self.min_support}, Hash table size: {self.table_size}, Max itemset size: {self.max_itemset_size}")
        print("-" * 80)
        
        # Find frequent 1-itemsets
        frequent_1 = self.find_frequent_1_itemsets()
        self.frequent_itemsets[1] = frequent_1
        
        if self.max_itemset_size < 2:
            return self.frequent_itemsets
        
        # Find frequent 2-itemsets using PCY
        frequent_2 = self.find_frequent_2_itemsets(frequent_1)
        self.frequent_itemsets[2] = frequent_2
        
        if not frequent_2 or self.max_itemset_size < 3:
            return self.frequent_itemsets
        
        # Find larger itemsets
        k = 2
        frequent_k = frequent_2
        
        while frequent_k and k < self.max_itemset_size:
            k += 1
            frequent_k = self.find_frequent_k_itemsets(frequent_k)
            if frequent_k:
                self.frequent_itemsets[k] = frequent_k
        
        print("-" * 80)
        return self.frequent_itemsets


class AssociationRuleMiner:
    
    def __init__(self, frequent_itemsets, num_transactions, min_confidence):
        self.frequent_itemsets = frequent_itemsets
        self.num_transactions = num_transactions
        self.min_confidence = min_confidence
        self.support_map = {}  # Map itemset to support
        
        # Build support map
        for k, itemsets in frequent_itemsets.items():
            for itemset, count in itemsets.items():
                self.support_map[itemset] = count / num_transactions
    
    def generate_rules(self):
        rules = []
        
        # For each frequent itemset of size >= 2
        for k in range(2, max(self.frequent_itemsets.keys()) + 1):
            if k not in self.frequent_itemsets:
                continue
                
            for itemset in self.frequent_itemsets[k]:
                itemset_support = self.support_map[itemset]
                itemset_count = self.frequent_itemsets[k][itemset]
                
                # Generate rules efficiently: only single-item consequents first
                # Then use those to generate larger consequents if needed
                for consequent in itemset:
                    consequent_set = frozenset([consequent])
                    antecedent_set = itemset - consequent_set
                    
                    # Check if antecedent is frequent
                    ant_len = len(antecedent_set)
                    if ant_len not in self.frequent_itemsets or antecedent_set not in self.frequent_itemsets[ant_len]:
                        continue
                    
                    # Calculate confidence: support(itemset) / support(antecedent)
                    antecedent_count = self.frequent_itemsets[ant_len][antecedent_set]
                    confidence = itemset_count / antecedent_count
                    
                    # Calculate lift: confidence / support(consequent)
                    consequent_support = self.support_map[consequent_set]
                    lift = confidence / consequent_support
                    
                    if confidence >= self.min_confidence:
                        rules.append((
                            antecedent_set,
                            consequent_set,
                            confidence,
                            itemset_support,
                            lift
                        ))
        
        return rules
    
    def get_top_rules(self, n=10):
        rules = self.generate_rules()
        # Sort by confidence (descending), then lift (descending), then support (descending)
        rules.sort(key=lambda x: (-x[2], -x[4], -x[3]))
        return rules[:n]
    
    def print_rules(self, rules):
        print(f"\nTop {len(rules)} Association Rules (sorted by confidence):")
        print("=" * 120)
        
        for i, (left, right, conf, supp, lift) in enumerate(rules, 1):
            left_str = "{" + ", ".join(sorted(left)) + "}"
            right_str = "{" + ", ".join(sorted(right)) + "}"
            print(f"{i}. {left_str} => {right_str}")
            print(f"   Confidence: {conf:.4f} ({conf*100:.2f}%), Support: {supp:.4f} ({supp*100:.2f}%), Lift: {lift:.4f}")
            print()


def main():
    
    MIN_SUPPORT = 0.01  
    TABLE_SIZE = 1000  
    MAX_ITEMSET_SIZE = 3  
    MIN_CONFIDENCE = 0.2  
    TOP_N_RULES = 10
    
    pcy = PCYAlgorithm(MIN_SUPPORT, TABLE_SIZE, MAX_ITEMSET_SIZE)
    pcy.load_data('groceries-dataset/Groceries_dataset.csv')
    frequent_itemsets = pcy.run()
    
    print("\nFrequent Itemsets Summary:")
    print("=" * 80)
    for k in sorted(frequent_itemsets.keys()):
        print(f"\n{k}-itemsets ({len(frequent_itemsets[k])} total):")
        # Show top 10 by support
        items = sorted(frequent_itemsets[k].items(), key=lambda x: -x[1])[:10]
        for itemset, count in items:
            support = count / pcy.num_transactions
            items_str = "{" + ", ".join(sorted(itemset)) + "}"
            print(f"  {items_str}: {support:.4f} ({support*100:.2f}%)")
    
    # Generate association rules
    print("\n" + "=" * 120)
    miner = AssociationRuleMiner(frequent_itemsets, pcy.num_transactions, MIN_CONFIDENCE)
    
    print(f"\nGenerating association rules (min confidence: {MIN_CONFIDENCE})...")
    top_rules = miner.get_top_rules(TOP_N_RULES)
    miner.print_rules(top_rules)
    
    total_rules = len(miner.generate_rules())
    print(f"\nTotal rules found with confidence >= {MIN_CONFIDENCE}: {total_rules}")
    

if __name__ == "__main__":
    main()
