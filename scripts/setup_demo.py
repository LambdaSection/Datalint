"""Regenerate the small demo datasets stored in examples/."""

from pathlib import Path

import pandas as pd

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def create_demo_files():
    EXAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Creating demo files in {EXAMPLES_DIR} ...")

    # 1. Training Data (Clean)
    train_df = pd.DataFrame({
        'age': [25, 30, 35, 28, 32, 45, 22, 38, 41, 29],
        'income': [50000, 55000, 60000, 52000, 58000, 75000, 45000, 62000, 68000, 53000],
        'category': ['A', 'B', 'A', 'B', 'A', 'C', 'B', 'A', 'C', 'B']
    })
    train_df.to_csv(EXAMPLES_DIR / 'training_data.csv', index=False)
    print("OK  examples/training_data.csv")

    # 2. Good New Data (Similar distribution)
    good_df = pd.DataFrame({
        'age': [27, 31, 29, 33, 40],
        'income': [51000, 56000, 53000, 59000, 69000],
        'category': ['A', 'B', 'A', 'A', 'C']
    })
    good_df.to_csv(EXAMPLES_DIR / 'new_data_good.csv', index=False)
    print("OK  examples/new_data_good.csv")

    # 3. Bad New Data (Issues)
    bad_df = pd.DataFrame({
        'age': [27, -5, 29, 200, 33],  # Negative and extreme age
        'income': [51000, 9999999, 53000, 59000, None],  # Outlier and missing
        'category': ['A', 'X', 'A', 'Z', 'A']  # New categories
    })
    bad_df.to_csv(EXAMPLES_DIR / 'new_data_bad.csv', index=False)
    print("OK  examples/new_data_bad.csv")

    print("\nNext steps:")
    print("  datalint validate examples/training_data.csv")
    print("  datalint profile examples/training_data.csv --learn --output examples/training_data_profile.json")
    print("  datalint profile examples/new_data_good.csv --profile examples/training_data_profile.json")
    print("  datalint profile examples/new_data_bad.csv --profile examples/training_data_profile.json")


if __name__ == "__main__":
    create_demo_files()
