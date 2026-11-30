
import json
from config import DATA_DIR

DEMO_DIR = DATA_DIR / "demo"
PROFESSOR_DIR = DATA_DIR / "professor"

WORKSPACE_DIRS = {
    "personal": DATA_DIR,
    "demo": DEMO_DIR,
    "professor": PROFESSOR_DIR
}

VALID_DATASETS = {
    "profile",
    "schedule",
    "tasks",
    "finances",
    "wellness",
    "travel"
}


def get_workspace_folder(mode="demo"):

    if mode not in WORKSPACE_DIRS:
        raise ValueError("Invalid operating mode.")

    return WORKSPACE_DIRS[mode]


def load_data(dataset, mode="demo"):

    if dataset not in VALID_DATASETS:
        raise ValueError("Invalid dataset requested.")

    folder = get_workspace_folder(mode)
    path = folder / f"{dataset}.json"

    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {dataset}"
        )

    with open(path, "r", encoding="utf-8-sig") as file:
        return json.load(file)


def get_source(dataset, mode="demo"):

    if dataset not in VALID_DATASETS:
        raise ValueError("Invalid dataset requested.")

    get_workspace_folder(mode)

    if mode == "personal":
        return f"data/{dataset}.json"

    return f"data/{mode}/{dataset}.json"


def verify_datasets(mode="demo"):

    print()
    print(f"Checking AIVA {mode.upper()} Mode")
    print("-" * 40)

    passed = 0

    for dataset in sorted(VALID_DATASETS):

        try:
            load_data(dataset, mode)
            print(f"[PASS] {dataset}.json")
            passed += 1

        except Exception as error:
            print(f"[FAIL] {dataset}.json: {error}")

    print(f"Verified: {passed}/{len(VALID_DATASETS)}")


if __name__ == "__main__":

    verify_datasets("demo")
    verify_datasets("personal")
    verify_datasets("professor")
