import polars as pl
import time

SENDER_RE = r"(?m)^From:\s*(.*)"
TO_RE = r"(?m)^To:\s*(.*)"
SUBJECT_RE = r"(?m)^Subject:\s*(.*)"

def clean(df: pl.DataFrame) -> pl.DataFrame :

    df = df.with_columns(
        # Split header and body 
        pl.col("message").str.replace_all("\r", "").str.splitn("\n\n", n=2).alias("parts")
    ).with_columns( 
        pl.col("parts").struct.field("field_0").alias("header"),
        pl.col("parts").struct.field("field_1").fill_null("").str.strip_chars().alias("body")

    ).with_columns(
        # Extract sender, to, subject from header
        pl.col("header").str.extract(SENDER_RE, 1).fill_null("").alias("sender"),
        pl.col("header").str.extract(TO_RE, 1).fill_null("").alias("to"),
        pl.col("header").str.extract(SUBJECT_RE, 1).fill_null("").alias("subject")
    ).with_columns(
        pl.concat_str(
            [pl.col("sender"), pl.col("to"), pl.col("subject"), pl.col("body")],
            separator=" "
        ) # clean
        .str.to_lowercase()
        .str.replace_all(r"[^a-z\s]", "")
        .str.replace_all(r"\s+", " ")
        .str.strip_chars()
        .alias("cleaned_message")
    ).drop("file", "message", "parts", "header", "body", "sender", "to", "subject")

    return df

def write(df: pl.DataFrame) -> None:
    df.write_csv("enron-email-dataset/cleaned_emails.csv")
