import random
import shingling as galinggaling
import polars as pl
import time

INTEGER_MAX_VALUE = 2_147_483_647
p = 2_147_483_647

'''
TODO:
-[] How to make minHashing parallel so that the signature matrix works?
'''

# a = random.randint(1,p-1)
# b = random.randint(0,p-1)

# class HashFunction:
#     def __init__(self, p, a, b):
#         self.prime = p
#         self.a = a
#         self.b = b

#     def hash(self, s: int):
#         return (self.a * s + self.b) % self.prime


def create_hash_funtion(p: int = 2147483647):
    a = random.randint(1, p-1)
    b = random.randint(0, p-1)

    def h(s: int, p: int = 2147483647) -> int:
        return (a*s + b) % p
    return h

def generate_hash(n: int):
    list_of_hash: list = []
    for _ in range(n):
        list_of_hash.append(create_hash_funtion())
    return list_of_hash

def create_signature(shingles: set[int], hash_list: list) -> list[int]:
    m = len(hash_list)
    signature = [INTEGER_MAX_VALUE] * m

    for s in shingles: 
        for i in range(m):
            h = hash_list[i]
            hash_val = h(s)
            if hash_val < signature[i]:
                signature[i] = hash_val

    return signature

hash_list = generate_hash(3)

signature_matrix = []

df = pl.read_csv("enron-email-dataset/cleaned_emails_trunc.csv")
shingles_sample = galinggaling.create_shingle_word(df, 5, "cleaned_message")
start = time.time()
for s in shingles_sample:
    signature = create_signature(s, hash_list)
    signature_matrix.append(signature)
end = time.time() - start
print("signature time:", end)
print(signature_matrix)