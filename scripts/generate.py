import json
import ipaddress
import re
from pathlib import Path
from urllib.request import urlopen

BASE_URL = (
    "https://github.com/lib4u/"
    "amnezia-tunneling-ru/releases/download/latest/"
)

ROOT = Path(__file__).resolve().parents[1]
LISTS = ROOT / "lists"
CUSTOM = ROOT / "custom"

LISTS.mkdir(exist_ok=True)
CUSTOM.mkdir(exist_ok=True)


def validate(value):
    value = value.strip().lower()

    if not value:
        return None

    try:
        return str(ipaddress.ip_network(value, strict=False))
    except ValueError:
        pass

    if re.fullmatch(
        r"(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z0-9-]+",
        value
    ):
        return value

    return None


def download(filename):
    url = BASE_URL + filename

    print(f"Downloading: {url}")

    with urlopen(url, timeout=60) as response:
        data = json.load(response)

    result = set()

    for item in data:
        value = validate(item.get("hostname", ""))

        if value:
            result.add(value)

    if not result:
        raise RuntimeError(f"Empty source: {filename}")

    return result


def read_custom(filename):
    path = CUSTOM / filename

    if not path.exists():
        return set()

    result = set()

    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()

        if not line:
            continue

        value = validate(line)

        if not value:
            raise ValueError(f"Invalid entry in {filename}: {line}")

        result.add(value)

    return result


def write(filename, entries):
    path = LISTS / filename

    path.write_text(
        "\n".join(sorted(entries)) + "\n",
        encoding="utf-8"
    )

    print(f"{filename}: {len(entries)} entries")


domains = download("amnezia.json")
ip_lite = download("amnezia-ip-lite.json")
ip_full = download("amnezia-ip.json")

star_citizen = read_custom("star-citizen.txt")
personal = read_custom("exclusions.txt")

write("ru-domains.txt", domains)
write("ru-ip-lite.txt", ip_lite)
write("ru-ip-full.txt", ip_full)

write(
    "exclusions-lite.txt",
    domains | ip_lite | star_citizen | personal
)

write(
    "exclusions-full.txt",
    domains | ip_full | star_citizen | personal
)
