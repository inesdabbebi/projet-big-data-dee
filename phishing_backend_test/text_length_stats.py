"""Text length and language by class in the Phish360 training data (diagnostic)."""
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.master("local[2]").appName("len").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")
df = spark.read.parquet("/project/phish360_output/phish360_train.parquet")
print(df.columns)
label = next(c for c in ["label", "is_phishing", "target"] if c in df.columns)
t = F.coalesce(F.col("web_text"), F.lit(""))
d = df.withColumn("n", F.length(t)).withColumn("lower", F.lower(t))
print(d.groupBy(label).agg(F.count("*").alias("rows"),
                           F.expr("percentile_approx(n, 0.25)").alias("p25"),
                           F.expr("percentile_approx(n, 0.5)").alias("median"),
                           F.expr("percentile_approx(n, 0.75)").alias("p75")).toPandas())
for lo, hi in [(0, 300), (300, 1000), (1000, 3000), (3000, 10**9)]:
    sub = d.filter((F.col("n") >= lo) & (F.col("n") < hi))
    r = sub.groupBy(label).count().toPandas().set_index(label)["count"].to_dict()
    tot = sum(r.values()) or 1
    print(f"length {lo}-{hi}: rows={tot}, share phishing={r.get(1, 0) / tot:.2f}")
fr = d.filter(F.col("lower").rlike(r"\b(vous|votre|bienvenue|connexion|accueil)\b"))
print("French-looking rows:", fr.count(), "of", d.count())
