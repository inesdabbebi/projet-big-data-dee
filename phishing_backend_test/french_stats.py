from pyspark.sql import SparkSession, functions as F
spark = SparkSession.builder.master("local[2]").getOrCreate(); spark.sparkContext.setLogLevel("ERROR")
df = spark.read.parquet("/project/phish360_output/phish360_train.parquet")
t = F.lower(F.coalesce("web_text", F.lit("")))
fr = df.where(t.rlike(r"\b(vous|votre|connexion|mot de passe|compte)\b"))
print("french-looking rows by label:", {r["label"]: r["count"] for r in fr.groupBy("label").count().collect()})
bank = df.where(t.rlike(r"\b(banque|identifiant|espace client)\b"))
print("french bank vocabulary by label:", {r["label"]: r["count"] for r in bank.groupBy("label").count().collect()})
