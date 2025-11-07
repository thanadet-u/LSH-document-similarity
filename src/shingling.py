import polars as pl
from tqdm import tqdm
import re
import time

'''
TODO:
-[] Compression
-[] Make parallel
'''

def shingling(text: str, k: int) -> set:
    shingling_set: set = set()
    for i in range(len(text) - k + 1):
        shingling_set.add(text[i:i+k])
    return shingling_set

def shingling_word(text: str, k: int) -> set:    
    shingling_set: set = set()
    word_list = re.findall(r'\w+', text)
    for i in range(len(word_list) - k + 1):
        shingling_set.add(''.join(word_list[i:i+k]))
    return shingling_set


# def create_shingle_2(df: pl.DataFrame, k: int, column_name: str) -> list[set]:
#     track = 0
#     shingling_list = [shingling(text, k, track) for text in df[column_name]]
#     return shingling_list


def create_shingle(df: pl.DataFrame, k: int, column_name: str) -> list[set]:
    temp_list = []
    for text in tqdm(df[column_name], desc="Shingling rows"):
        temp = shingling(text, k) 
        temp_list.append(list(temp)[:5])
    return temp_list

def create_shingle_word(df: pl.DataFrame, k: int, column_name: str) -> list[set]:
    temp_list = []
    for text in tqdm(df[column_name], desc="Shingling rows"):
        temp = shingling_word(text, k) 
        temp_list.append(list(temp)[:5])
    return temp_list

df = pl.read_csv("enron-email-dataset/cleaned_emails.csv")
start = time.time()
shingle_sample = create_shingle(df, 5, "cleaned_message")
end = time.time() - start

for i in shingle_sample:
    print(i)

print("\n============ShingleChars===============\n")
print(len(shingle_sample)," Rows done in",end,"seconds")
