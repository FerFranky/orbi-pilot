from pathlib import Path
import os
import shutil
import subprocess
import sys


APP_NAME = "Orbi Pilot"
APP_VERSION = "1.1.0"
ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
RELEASES = ROOT / "releases"
CERT_PFX = ROOT / "certs" / "orbi-pilot-dev.pfx"
CERT_SUBJECT = "CN=Orbi Pilot Dev"
SCRIPTS = ROOT / "scripts"


def cert_password() -> str:
    password = os.environ.get("ORBI_CERT_PASSWORD")
    if not password:
        raise RuntimeError(
            "Define la variable de entorno ORBI_CERT_PASSWORD con la contrasena del certificado de firma."
        )
    return password


def run(command: list[str]) -> None:
    subprocess.run(command, cwd=ROOT, check=True)


def clean() -> None:
    for path in (DIST, BUILD):
        if path.exists():
            shutil.rmtree(path)
    RELEASES.mkdir(exist_ok=True)


def ensure_dev_certificate() -> None:
    if CERT_PFX.exists():
        return

    cert_dir = CERT_PFX.parent
    cert_dir.mkdir(exist_ok=True)
    run(
        [
            "pwsh",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SCRIPTS / "create_dev_cert.ps1"),
            "-Subject",
            CERT_SUBJECT,
            "-PfxPath",
            str(CERT_PFX),
            "-Password",
            cert_password(),
        ]
    )


def build_exe() -> None:
    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--windowed",
            "--name",
            APP_NAME,
            "--icon",
            str(ROOT / "assets" / "logo.ico"),
            "--add-data",
            f"{ROOT / 'assets'};assets",
            str(ROOT / "app.py"),
        ]
    )


def build_installer() -> None:
    candidates = [
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
        Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 6" / "ISCC.exe",
    ]
    iscc = next((candidate for candidate in candidates if candidate.exists()), None)
    if not iscc:
        searched = "\n".join(str(candidate) for candidate in candidates)
        raise FileNotFoundError(f"No se encontro ISCC. Rutas probadas:\n{searched}")

    run(
        [
            str(iscc),
            str(ROOT / "installer.iss"),
            f"/DAppVersion={APP_VERSION}",
        ]
    )


def sign_artifact(path: Path) -> None:
    if not CERT_PFX.exists():
        raise FileNotFoundError(f"No se encontro el certificado PFX en {CERT_PFX}")

    run(
        [
            "pwsh",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SCRIPTS / "sign_file.ps1"),
            "-PfxPath",
            str(CERT_PFX),
            "-Password",
            cert_password(),
            "-TargetPath",
            str(path),
        ]
    )


def sign_outputs() -> None:
    sign_artifact(DIST / APP_NAME / f"{APP_NAME}.exe")
    sign_artifact(RELEASES / "Orbi-Pilot-Setup.exe")


def main() -> None:
    clean()
    ensure_dev_certificate()
    build_exe()
    build_installer()
    sign_outputs()


if __name__ == "__main__":
    main()
