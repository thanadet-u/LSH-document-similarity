import polars as pl
from tqdm import tqdm
import re
import time
import xxhash
import multiprocessing
import functools

'''
TODO:
-[x] Compression
-[] np array
-[] Make parallel
'''

def shingling(text: str, k: int) -> set:
    shingling_set: set = set()
    for i in range(len(text) - k + 1):
        shingling_set.add(xxhash.xxh3_64_intdigest(text[i:i+k]))
    return shingling_set

def shingling_word(text: str, k: int) -> set:    
    shingling_set: set = set()
    word_list = re.findall(r'\w+', text)
    for i in range(len(word_list) - k + 1):
        shing = (''.join(word_list[i:i+k]))
        shingling_set.add(xxhash.xxh3_64_intdigest(shing))
    return shingling_set


def create_shingle(df: pl.DataFrame, k: int, column_name: str) -> list[set]:
    shingling_list = []
    for text in tqdm(df[column_name], desc="Shingling rows"):
        temp = shingling(text, k) 
        shingling_list.append(list(temp))
    return shingling_list

def create_shingle_word(df: pl.DataFrame, k: int, column_name: str) -> list[set]:
    shingling_list = []
    for text in tqdm(df[column_name], desc="Shingling rows"):
        temp = shingling_word(text, k) 
        shingling_list.append(list(temp))
    return shingling_list



============
df = pl.read_csv("enron-email-dataset/cleaned_emails_trunc.csv")
start = time.time()
shingle_sample = create_shingle_word(df, 5, "cleaned_message")
end = time.time() - start

sum = 0
for i in shingle_sample:
    # print(i)
    sum = sum + len(i)

print("\n============ShingleWords===============\n")
print(len(shingle_sample)," Rows done in",end,"seconds")
print("sum:", sum)

