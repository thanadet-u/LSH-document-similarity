import preprocess as pp
import time
import polars as pl

def main():

    start_load = time.time()
    df = pl.read_csv("enron-email-dataset/emails.csv")
    end_load = time.time() - start_load
    print("Loading took:", end_load)

    start_clean = time.time()
    df_clean = pp.clean(df)
    end_clean = time.time() - start_clean
    print("Cleaning took:", end_clean)

    pp.write(df_clean)
    print(df_clean.head())

if __name__ == "__main__":
    main()
