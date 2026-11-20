"""evals.py
"""

import argparse
import json
import logging
from pathlib import Path
import pandas as pd
from src.graph import get_graph

logger = logging.getLogger(__name__)


def main(file_dir: str) -> dict[str, float]:
    logger.info("Started eval computation.")

    graph = get_graph()
    if not graph:
        raise RuntimeError("Graph does not load.")

    eval_path = Path(file_dir) / "eval_df.csv"
    test_df = pd.read_csv(eval_path)

    total_to_flagged = test_df["is_flag"].sum()
    total_absent = test_df["is_absent"].sum()

    correctly_flagged_absent = 0
    correctly_flagged = 0
    total_flagged = 0

    for _, row in test_df.iterrows():
        result = graph.invoke(
            {
                "request": "Evaluate the document against the checklist",
                "compliance_checklist": [row["checklist"]],
                "document": row["document"],
                "revision_count": 0,
            }
        )

        decision = 1 if str(result["decision"]).lower() == "flag" else 0

        if decision == 1:
            total_flagged += 1
            if row["is_absent"] == 1:
                correctly_flagged_absent += 1
            if row["is_flag"] == 1:
                correctly_flagged += 1

    logger.info("Completed evaluating evals df")

    precision = correctly_flagged_absent / total_flagged if total_flagged > 0 else 0.0
    recall = correctly_flagged / total_to_flagged if total_to_flagged > 0 else 0.0
    abstention_rate = correctly_flagged_absent / total_absent if total_absent > 0 else 0.0

    logger.info("Computed eval metrics")

    return {
        "precision": precision,
        "recall": recall,
        "abstention_rate": abstention_rate,
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser()
    parser.add_argument("file_dir", nargs="?", default="data",
    help="File directory containing eval_df.csv")
    args = parser.parse_args()

    results = main(args.file_dir)

    with open("evals_result.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
