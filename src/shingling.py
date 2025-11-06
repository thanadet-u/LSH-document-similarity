import polars as pl
from tqdm import tqdm

def shingling(text: str, k: int) -> set:
    shingling_set: set = set()
    for i in range(len(text) - k + 1):
        shingling_set.add(text[i:i+k])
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

df = pl.read_csv("enron-email-dataset/cleaned_emails.csv")
l = create_shingle(df, 5, "cleaned_message")

for i in l:
    print(i)

print("\n===========================\n")
print(len(l)," Rows")
