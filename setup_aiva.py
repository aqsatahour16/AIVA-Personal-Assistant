
import json
import shutil
import getpass

from pathlib import Path

from auth import (
    owner_exists,
    initialize_owner,
    login,
    logout,
    create_professor_access
)

from data_loader import (
    WORKSPACE_DIRS,
    VALID_DATASETS,
    load_data
)

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "tests" / "fixtures" / "demo"


def setup_datasets():

    print("\nSetting up fictional workspaces...")

    for dataset in VALID_DATASETS:

        source = FIXTURES / f"{dataset}.json"

        if not source.is_file():
            raise FileNotFoundError(
                f"Missing fixture: {dataset}.json"
            )

        json.loads(
            source.read_text(encoding="utf-8-sig")
        )

    for mode, folder in WORKSPACE_DIRS.items():

        folder.mkdir(parents=True, exist_ok=True)

        for dataset in sorted(VALID_DATASETS):

            source = FIXTURES / f"{dataset}.json"
            target = folder / f"{dataset}.json"

            if target.exists():

                print(
                    f"[PRESERVED] {mode}/{dataset}.json"
                )

            else:

                with target.open("xb") as output:

                    output.write(source.read_bytes())

                print(
                    f"[CREATED] {mode}/{dataset}.json"
                )

    total = 0

    for mode in WORKSPACE_DIRS:

        for dataset in VALID_DATASETS:

            load_data(dataset, mode)
            total += 1

    print(f"\n[PASS] {total}/18 datasets verified.")


def read_new_password(label):

    while True:

        password = getpass.getpass(
            f"Create {label} password: "
        )

        if not 12 <= len(password) <= 256:

            print(
                "Password must contain "
                "12 to 256 characters."
            )

            continue

        confirmation = getpass.getpass(
            "Confirm password: "
        )

        if password != confirmation:

            print("Passwords do not match.")
            continue

        return password


def setup_accounts():

    if owner_exists():

        print("\n[SAFE] Existing owner account preserved.")
        print("Manage professor access through Settings.")
        return

    print("\nCreate your local owner account.")

    password = read_new_password("owner")

    initialize_owner(password)

    print("[SUCCESS] Owner account created.")

    choice = input(
        "Create Professor Mode access? (y/n): "
    ).strip().lower()

    if choice not in {"y", "yes"}:
        return

    professor_password = read_new_password(
        "professor"
    )

    if professor_password == password:

        print(
            "Use a different professor password. "
            "You can configure it later in Settings."
        )

        return

    session = login("owner", password)

    if session.get("status") != "authenticated":

        print("Account verification failed.")
        return

    token = session["session_token"]

    try:

        result = create_professor_access(
            token,
            professor_password,
            valid_days=15
        )

        print("[SUCCESS] Professor account created.")
        print("Username: professor")
        print("Expires:", result["expires_at"])

    finally:

        logout(token)


def main():

    print("=" * 55)
    print("AIVA - First-time Installation")
    print("Be the DIVA, leave the rest to AIVA.")
    print("=" * 55)

    setup_datasets()
    setup_accounts()

    print("\nInstallation setup complete.")
    print("Start Ollama before launching AIVA.")
    print("Launch: python -m streamlit run app.py")
    print("Open: http://127.0.0.1:8501")
    print("Existing records have been preserved.")


if __name__ == "__main__":
    main()
