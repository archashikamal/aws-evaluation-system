"""Build build/lambda.zip for AWS Lambda (Python 3.12, x86_64).

Usage (from backend/):  python build_lambda.py

Dependencies are downloaded as Linux wheels, so the zip works on Lambda even if you
build it on Windows or macOS. boto3 is left out because Lambda already includes it.
"""
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
BUILD = ROOT / "build"
PACKAGE = BUILD / "package"
ZIP_PATH = BUILD / "lambda.zip"

# Not needed inside Lambda (boto3 is preinstalled; uvicorn is only for local runs)
SKIP = ("boto3", "uvicorn")


def main():
    shutil.rmtree(BUILD, ignore_errors=True)
    PACKAGE.mkdir(parents=True)

    # requirements.txt minus the packages we skip
    lines = [l.strip() for l in (ROOT / "requirements.txt").read_text().splitlines() if l.strip()]
    needed = [l for l in lines if not l.lower().startswith(SKIP)]
    reqs = BUILD / "lambda-requirements.txt"
    reqs.write_text("\n".join(needed))

    # Install Linux wheels for the Lambda runtime
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(reqs), "--target", str(PACKAGE),
         "--platform", "manylinux2014_x86_64", "--implementation", "cp",
         "--python-version", "3.12", "--only-binary=:all:", "--upgrade", "--quiet"],
        check=True,
    )

    # Our own code
    shutil.copytree(ROOT / "app", PACKAGE / "app", ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("lambda_handler.py", "seed.py"):
        shutil.copy(ROOT / name, PACKAGE / name)

    # Zip it (never include .env or the local database)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in PACKAGE.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                zf.write(path, path.relative_to(PACKAGE))

    size_mb = ZIP_PATH.stat().st_size / 1024 / 1024
    print(f"Built {ZIP_PATH} ({size_mb:.1f} MB)")
    if size_mb > 50:
        print("WARNING: over 50 MB. Upload via S3 instead of directly to Lambda.")


if __name__ == "__main__":
    main()
