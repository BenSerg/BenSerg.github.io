import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import sleep


ROOT = Path(__file__).resolve().parents[1]
PDF_NAME = "sergey-bendryshev-resume.pdf"


def find_browser(explicit: str | None) -> str:
    candidates = [explicit] if explicit else []
    if not explicit:
        if os.name == "nt":
            for variable in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
                if directory := os.environ.get(variable):
                    candidates.extend([
                        str(Path(directory) / "Microsoft/Edge/Application/msedge.exe"),
                        str(Path(directory) / "Google/Chrome/Application/chrome.exe"),
                    ])
        elif sys.platform == "darwin":
            candidates.extend([
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            ])
        candidates.extend(["msedge", "microsoft-edge", "chrome", "google-chrome", "chromium", "chromium-browser"])

    for candidate in candidates:
        if browser := shutil.which(candidate):
            return browser
    raise FileNotFoundError("Установите Edge или Chrome либо укажите путь через --browser.")


def render_pdf(browser: str, source: Path, output: Path, revision: bytes) -> bool:
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="resume-browser-") as profile:
        with TemporaryDirectory(prefix=".resume-pdf-", dir=output.parent) as staging:
            rendered = Path(staging) / "resume.pdf"
            result = subprocess.run(
                [
                    browser,
                    "--headless",
                    "--disable-gpu",
                    "--disable-extensions",
                    "--no-first-run",
                    "--disable-background-networking",
                    "--no-pdf-header-footer",
                    "--timeout=15000",
                    f"--user-data-dir={profile}",
                    f"--print-to-pdf={rendered}",
                    source.as_uri(),
                ],
                capture_output=True,
                timeout=45,
            )
            if result.returncode or not rendered.is_file():
                raise RuntimeError(f"Браузер не создал PDF (код завершения {result.returncode}).")
            data = rendered.read_bytes()
            if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
                raise RuntimeError("Браузер создал неполный PDF.")
            if source.read_bytes() != revision:
                return False
            rendered.replace(output)

    print(f"PDF обновлён: {output}", flush=True)
    return True


def watch_html(browser: str, source: Path, output: Path) -> None:
    last_export = None
    print(f"Слежу за изменениями: {source}", flush=True)
    while True:
        try:
            revision = source.read_bytes()
            if revision != last_export or not output.is_file():
                if render_pdf(browser, source, output, revision):
                    last_export = revision
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            print(f"Ошибка сборки PDF: {error}", file=sys.stderr, flush=True)
            sleep(3)
        sleep(1)


def main() -> int:
    parser = argparse.ArgumentParser(description="Собрать PDF из HTML-резюме в Edge или Chrome.")
    parser.add_argument("--source", type=Path, default=ROOT / "index.html")
    parser.add_argument("--output", type=Path, default=ROOT / PDF_NAME)
    parser.add_argument("--browser", help="Путь к Edge или Chrome")
    parser.add_argument("--watch", action="store_true", help="Пересобирать PDF после каждого сохранения HTML")
    args = parser.parse_args()
    source, output = args.source.resolve(), args.output.resolve()
    if source == output:
        parser.error("HTML и PDF должны иметь разные пути.")

    try:
        browser = find_browser(args.browser)
        if args.watch:
            watch_html(browser, source, output)
        elif not render_pdf(browser, source, output, source.read_bytes()):
            raise RuntimeError("HTML изменился во время сборки. Запустите сборку ещё раз.")
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f"Ошибка сборки PDF: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
