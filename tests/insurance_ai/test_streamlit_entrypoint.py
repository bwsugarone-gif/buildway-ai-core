from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_root_streamlit_app_does_not_import_stock_ai():
    source = (REPO_ROOT / "streamlit_app.py").read_text(encoding="utf-8")

    assert "apps.stock_ai" not in source


def test_root_streamlit_app_imports_group_training_app():
    source = (REPO_ROOT / "streamlit_app.py").read_text(encoding="utf-8")

    assert "from apps.insurance_ai.app import main" in source


def test_legacy_group_training_directory_does_not_exist():
    legacy_dir = "streamlit_" + "group_training"

    assert not (REPO_ROOT / "apps" / legacy_dir).exists()


def test_legacy_group_training_launch_path_is_absent():
    legacy_path = "apps/" + "streamlit_" + "group_training/app.py"
    text_files = [
        path
        for path in REPO_ROOT.rglob("*")
        if path.is_file()
        and ".git" not in path.parts
        and "__pycache__" not in path.parts
        and path.suffix.lower() in {".py", ".md", ".txt", ".toml", ".yml", ".yaml", ".json"}
    ]

    offenders = [path for path in text_files if legacy_path in path.read_text(encoding="utf-8", errors="ignore")]

    assert offenders == []


def test_group_training_app_exports_main():
    from apps.insurance_ai.app import main

    assert callable(main)
