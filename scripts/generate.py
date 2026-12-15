import ipaddress
import re
from pathlib import Path
from urllib.request import urlopen, Request

ROOT = Path(__file__).resolve().parents[1]
LISTS = ROOT / "lists"
CUSTOM = ROOT / "custom"

LISTS.mkdir(exist_ok=True)
CUSTOM.mkdir(exist_ok=True)

SOURCES = {
    "itdog": (
        "https://raw.githubusercontent.com/"
        "itdoginfo/allow-domains/main/Russia/inside-raw.lst"
    ),
    "telegram": (
        "https://core.telegram.org/resources/cidr.txt"
    ),
}


def validate(value):
    value = value.strip().lower()

    if not value:
        return None

    # Ignore unsupported TLD rules, e.g. .ua
    if value.startswith("."):
        return None

    # Ignore reverse DNS zones
    if value.endswith((".in-addr.arpa", ".ip6.arpa")):
        return None

    # Validate IP addresses and CIDR
    try:
        return str(
            ipaddress.ip_network(value, strict=False)
        )
    except ValueError:
        pass

    # Validate domain names
    domain_pattern = (
        r"(?:[a-z0-9](?:[a-z0-9-]{0,61}"
        r"[a-z0-9])?\.)+[a-z0-9-]+"
    )

    if re.fullmatch(domain_pattern, value):
        return value

    return None


def parse(content):
    result = set()
    rejected = 0

    for line in content.splitlines():
        line = line.split("#", 1)[0].strip()

        if not line:
            continue

        value = validate(line)

        if value:
            result.add(value)
        else:
            rejected += 1
            print(f"Skipped invalid entry: {line}")

    print(f"Valid: {len(result)}, skipped: {rejected}")

    return result


def download(name, url):
    print(f"\nDownloading {name}: {url}")

    request = Request(
        url,
        headers={
            "User-Agent": "GLInet-Split-Tunneling/1.0"
        }
    )

    with urlopen(request, timeout=60) as response:
        content = response.read().decode("utf-8-sig")

    result = parse(content)

    if not result:
        raise RuntimeError(f"Empty source: {name}")

    return result


def read_custom(filename):
    path = CUSTOM / filename

    if not path.exists():
        return set()

    print(f"\nReading custom file: {filename}")

    return parse(
        path.read_text(encoding="utf-8-sig")
    )


def write(filename, entries):
    path = LISTS / filename
    temporary = path.with_suffix(".tmp")

    temporary.write_text(
        "\n".join(sorted(entries)) + "\n",
        encoding="utf-8"
    )

    temporary.replace(path)

    print(f"{filename}: {len(entries)} entries")


# Download external sources
itdog = download("ITDog", SOURCES["itdog"])
telegram = download("Telegram", SOURCES["telegram"])

# Read custom lists
custom_domains = read_custom("domains.txt")
custom_networks = read_custom("networks.txt")
excluded = read_custom("exclude.txt")

# Merge and deduplicate
vpn_list = (
    itdog
    | telegram
    | custom_domains
    | custom_networks
) - excluded

if not vpn_list:
    raise RuntimeError("Final VPN list is empty")

# Generate output files
write("itdog-domains.txt", itdog)
write("telegram-networks.txt", telegram)
write("vpn.txt", vpn_list)

print("\nGeneration completed successfully")
print(f"ITDog:           {len(itdog)}")
print(f"Telegram:        {len(telegram)}")
print(f"Custom domains:  {len(custom_domains)}")
print(f"Custom networks: {len(custom_networks)}")
print(f"Excluded:        {len(excluded)}")
print(f"Total VPN rules: {len(vpn_list)}")
