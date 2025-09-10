# analyze_ab.py
import sys
import os
import math
import pandas as pd
import matplotlib.pyplot as plt

def read_csv_try(path):
    try:
        return pd.read_csv(path, encoding='utf-8')
    except Exception:
        return pd.read_csv(path, sep='\t', encoding='utf-8')

def two_sided_binomial_p(n, k, p0=0.5):
    # exact two-sided binomial test (sums probabilities as or more extreme)
    obs_diff = abs(k - n*p0)
    pval = 0.0
    for i in range(n+1):
        if abs(i - n*p0) >= obs_diff - 1e-12:
            pval += math.comb(n, i) * (p0**i) * ((1-p0)**(n-i))
    return pval

def main(csv_path="ab_log.csv"):
    if not os.path.exists(csv_path):
        print("CSV not found:", csv_path)
        return

    df = read_csv_try(csv_path)
    df.columns = [c.strip() for c in df.columns]

    if 'variant' not in df.columns:
        print("CSV missing 'variant' column. Columns:", df.columns.tolist())
        return

    df['variant'] = df['variant'].astype(str).str.strip().str.upper()

    raw_total = len(df)
    raw_counts = df['variant'].value_counts().to_dict()

    # unique-by-email if possible
    if 'email' in df.columns:
        df['email_norm'] = df['email'].astype(str).str.strip().str.lower()
        df_unique = df.drop_duplicates(subset=['email_norm'], keep='first').copy()
        unique_by = 'email'
    else:
        df['user_id_norm'] = df['user_id'].astype(str).str.strip().str.lower()
        df_unique = df.drop_duplicates(subset=['user_id_norm'], keep='first').copy()
        unique_by = 'user_id'

    unique_total = len(df_unique)
    unique_counts = df_unique['variant'].value_counts().to_dict()

    # binomial p-values
    p_raw = two_sided_binomial_p(raw_total, raw_counts.get('A',0)) if raw_total>0 else None
    p_unique = two_sided_binomial_p(unique_total, unique_counts.get('A',0)) if unique_total>0 else None

    # print summary
    print("=== Analysis summary ===")
    print("CSV file:", csv_path)
    print("Raw total rows:", raw_total, " Raw counts:", raw_counts)
    print("Unique by", unique_by, "total:", unique_total, " Unique counts:", unique_counts)
    print()
    print("Binomial test (expected p=0.5):")
    print(f" raw: A_count={raw_counts.get('A',0)}, p-value={p_raw:.6f}")
    print(f" unique: A_count={unique_counts.get('A',0)}, p-value={p_unique:.6f}")
    print()
    if unique_total < 40:
        print("==> NOTE: unique users < 40 — collect more users to meet assignment requirement.")
    print()
    # save a bar chart for unique counts
    variants = ['A','B']
    vals = [unique_counts.get('A',0), unique_counts.get('B',0)]
    plt.figure(figsize=(6,4))
    plt.bar(variants, vals)
    plt.title("Unique users per Variant (A vs B)")
    plt.ylabel("Count of unique users")
    png_name = os.path.join(os.path.dirname(csv_path), "variant_counts.png")
    plt.tight_layout()
    plt.savefig(png_name)
    plt.show()
    print("Saved bar chart:", png_name)
    print("\nInterpretation guidance:")
    if p_unique is not None:
        if p_unique <= 0.05:
            print(" p <= 0.05 → Reject H0: assignment between A/B shows a statistically significant difference.")
        else:
            print(" p > 0.05 → Fail to Reject H0: no statistical evidence of imbalance between A and B (randomization looks fine).")
    print("\nNext steps: (1) If unique < 40 → collect more users. (2) If you want conversion test later → log impressions too.")

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv)>1 else "ab_log.csv"
    main(path)
