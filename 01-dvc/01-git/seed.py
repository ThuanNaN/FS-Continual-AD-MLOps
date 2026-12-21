"""Write a sample payload to sample.txt for Git and DVC version checks."""
import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a revision string to sample.txt.")
    parser.add_argument("value", help="Text value to record in sample.txt")
    args = parser.parse_args()
    Path("sample.txt").write_text(f"{args.value}\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
