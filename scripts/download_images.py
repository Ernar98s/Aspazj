import argparse
import hashlib
import json
import logging
import mimetypes
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
}

thread_local = threading.local()


def build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)
    retry = Retry(
        total=5,
        backoff_factor=1.0,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "HEAD", "OPTIONS"),
        raise_on_status=False,
        respect_retry_after_header=True,
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=20, pool_maxsize=20)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def get_session() -> requests.Session:
    session = getattr(thread_local, "session", None)
    if session is None:
        session = build_session()
        thread_local.session = session
    return session


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-zA-Z0-9а-яА-ЯёЁ]+", "-", value)
    value = re.sub(r"-{2,}", "-", value)
    return value.strip("-") or "item"


def choose_extension(url: str, content_type: str | None) -> str:
    parsed = urlparse(url)
    suffix = Path(parsed.path).suffix.lower()
    if suffix in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg"}:
        return suffix
    if content_type:
        guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
        if guessed:
            return ".jpg" if guessed == ".jpe" else guessed
    return ".jpg"


def hash_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def download_file(session: requests.Session, url: str) -> tuple[bytes, str | None]:
    response = session.get(url, timeout=30)
    response.raise_for_status()
    return response.content, response.headers.get("Content-Type")


def load_existing_manifest(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def process_one(entry: tuple[int, str, str], items: list[dict[str, object]], images_dir_str: str) -> tuple[int, str, str, dict]:
    index, kind, url = entry
    session = get_session()
    content, content_type = download_file(session, url)
    content_hash = hash_bytes(content)

    item = items[index]
    base_name = item.get("article") or item.get("title") or f"product-{index + 1}"
    file_stem = slugify(str(base_name))
    extension = choose_extension(url, content_type)
    file_name = f"{file_stem}-{content_hash[:10]}{extension}"
    relative_path = str(Path(images_dir_str) / file_name)
    absolute_path = Path(relative_path)
    absolute_path.parent.mkdir(parents=True, exist_ok=True)
    if not absolute_path.exists():
        absolute_path.write_bytes(content)

    return index, kind, url, {
        "local_path": relative_path,
        "sha256": content_hash,
        "kind": kind,
        "content_type": content_type,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-json", default="output/products.json")
    parser.add_argument("--images-dir", default="images/products")
    parser.add_argument("--manifest", default="images/manifest.json")
    parser.add_argument("--output-json", default="output/products.with_local_images.json")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--save-every", type=int, default=100)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    input_path = Path(args.input_json)
    images_dir = Path(args.images_dir)
    manifest_path = Path(args.manifest)
    output_json_path = Path(args.output_json)

    images_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    items = json.loads(input_path.read_text(encoding="utf-8"))
    manifest: dict[str, dict] = load_existing_manifest(manifest_path)

    all_urls: list[tuple[int, str, str]] = []
    for index, item in enumerate(items):
        main_url = (item.get("image_url") or "").strip()
        if main_url:
            all_urls.append((index, "main", main_url))
        for extra_url in item.get("additional_image_urls") or []:
            if extra_url:
                all_urls.append((index, "additional", extra_url))

    queued: list[tuple[int, str, str]] = []
    for entry in all_urls:
        _, _, url = entry
        existing = manifest.get(url)
        if existing and existing.get("local_path"):
            continue
        queued.append(entry)

    total = len(all_urls)
    logging.info("Images queued: %s, remaining to download: %s", total, len(queued))

    for item in items:
        item["local_image_path"] = item.get("local_image_path")
        item["local_additional_image_paths"] = item.get("local_additional_image_paths", [])

    for index, kind, url in all_urls:
        existing = manifest.get(url)
        if existing and existing.get("local_path"):
            if kind == "main":
                items[index]["local_image_path"] = existing["local_path"]
            elif existing["local_path"] not in items[index]["local_additional_image_paths"]:
                items[index]["local_additional_image_paths"].append(existing["local_path"])

    completed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {
            executor.submit(process_one, entry, items, args.images_dir): entry
            for entry in queued
        }
        for future in as_completed(futures):
            index, kind, url = futures[future]
            try:
                result_index, result_kind, result_url, meta = future.result()
                manifest[result_url] = meta
                if result_kind == "main":
                    items[result_index]["local_image_path"] = meta["local_path"]
                elif meta["local_path"] not in items[result_index]["local_additional_image_paths"]:
                    items[result_index]["local_additional_image_paths"].append(meta["local_path"])
            except Exception as error:  # noqa: BLE001
                logging.warning("Failed to download %s: %s", url, error)
                manifest[url] = {
                    "local_path": None,
                    "sha256": None,
                    "kind": kind,
                    "error": str(error),
                }
            completed += 1
            if completed % args.save_every == 0 or completed == len(queued):
                logging.info("Downloaded %s/%s remaining images", completed, len(queued))
                manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
                output_json_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    output_json_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    logging.info("Saved manifest to %s", manifest_path)
    logging.info("Saved dataset with local paths to %s", output_json_path)


if __name__ == "__main__":
    main()
