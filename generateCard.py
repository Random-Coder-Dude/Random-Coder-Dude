import html
import json
import os
import urllib.request
from PIL import Image, ImageEnhance

USERNAME = os.getenv("GITHUB_USERNAME", "Random-Coder-Dude")
TOKEN = os.getenv("GITHUB_TOKEN", "")
AVATAR_PATH = "avatar.png"
OUT_SVG = "profile-card.svg"

# Ordered from darkest to brightest for dark-background rendering
ASCII_CHARS = " .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"


def image_to_ascii(path: str, cols: int = 44, rows: int = 26) -> list[str]:
    if not os.path.exists(path):
        return [
            "              .::--====--::.              ",
            "          .:=+*#%@@@@@@@@%#*+=:.          ",
            "        :=*%@@@#*+=-::::-=+*#@@@%*=       ",
            "      .+%@@#+-:.            .:-+%@@%+.    ",
            "     .*@@#=.                    .=#@@*.   ",
            "    .#@@+.    .:=+*######*+=:.    .+@@#.  ",
            "    +@@+    :*%@@@@@%%%%@@@@@%*:    +@@+  ",
            "   :@@%    +%@@%+-:.    .:-+%@@%+    %@@: ",
            "   =@@=   =@@@+.            .+@@@=   =@@= ",
            "   #@@:  :@@@+    .:----:.    +@@@:  :@@# ",
            "   %@@   =@@@    :+%@@@@%+:    @@@=   @@% ",
            "   %@@   =@@@    *@@@@@@@@*    @@@=   @@% ",
            "   #@@:  :@@@+   :+%@@@@%+:   +@@@:  :@@# ",
            "   =@@=   =@@@+.   .:--:.   .+@@@=   =@@= ",
            "   :@@%    +%@@%+-:.    .:-+%@@%+    %@@: ",
            "    +@@+    :*%@@@@@%%%%@@@@@%*:    +@@+  ",
            "    .#@@+.    .:=+*######*+=:.    .+@@#.  ",
            "     .*@@#=.                    .=#@@*.   ",
            "      .+%@@#+-:.            .:-+%@@%+.    ",
            "        :=*%@@@#*+=-::::-=+*#@@@%*=       ",
            "          .:=+*#%@@@@@@@@%#*+=:.          ",
            "              .::--====--::.              ",
        ]

    img = Image.open(path).convert("L")
    img = ImageEnhance.Contrast(img).enhance(1.35)
    img = img.resize((cols, rows), Image.Resampling.LANCZOS)

    lines = []
    scale = (len(ASCII_CHARS) - 1) / 255.0
    for y in range(rows):
        row_chars = []
        for x in range(cols):
            lum = img.getpixel((x, y))
            row_chars.append(ASCII_CHARS[int(lum * scale)])
        lines.append("".join(row_chars))
    return lines


def fetch_github_stats(username: str, token: str) -> dict:
    stats = {
        "repos": 0,
        "stars": 0,
        "forks": 0,
        "followers": 0,
        "commits": 0,
        "prs": 0,
        "contributions": 0,
    }
    headers = {"User-Agent": "profile-card-generator"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        req = urllib.request.Request(f"https://github.com{username}", headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            user_data = json.loads(resp.read().decode())
            stats["repos"] = user_data.get("public_repos", 0)
            stats["followers"] = user_data.get("followers", 0)

        req_repos = urllib.request.Request(
            f"https://github.com{username}/repos?per_page=100&type=owner",
            headers=headers,
        )
        with urllib.request.urlopen(req_repos, timeout=10) as resp:
            repos = json.loads(resp.read().decode())
            stats["stars"] = sum(r.get("stargazers_count", 0) for r in repos)
            stats["forks"] = sum(r.get("forks_count", 0) for r in repos)

        if token:
            query = {
                "query": """
                query($login: String!) {
                  user(login: $login) {
                    contributionsCollection {
                      totalCommitContributions
                      totalPullRequestContributions
                      contributionCalendar { totalContributions }
                    }
                  }
                }
                """,
                "variables": {"login": username},
            }
            gql_req = urllib.request.Request(
                "https://github.com",
                data=json.dumps(query).encode(),
                headers={**headers, "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(gql_req, timeout=10) as resp:
                gql = json.loads(resp.read().decode())
                cc = gql["data"]["user"]["contributionsCollection"]
                stats["commits"] = cc["totalCommitContributions"]
                stats["prs"] = cc["totalPullRequestContributions"]
                stats["contributions"] = cc["contributionCalendar"]["totalContributions"]
    except Exception as exc:
        print(f"Warning: GitHub API fetch partial/failed: {exc}")

    return stats


def format_kv(key: str, value: str, total_width: int = 66) -> tuple[str, str, str]:
    prefix = f". {key}: "
    dots_len = max(2, total_width - len(prefix) - len(value))
    return prefix, "." * dots_len + " ", value


def build_svg(ascii_lines: list[str], stats: dict) -> str:
    width = 960
    height = 460
    left_x = 24
    right_x = 395
    char_w = 7.22  # monospace width at 12px

    # Right-column structure: ("header", text) | ("section", title) | ("kv", key, val) | ("blank", "")
    rows = [
        ("header", f"{USERNAME.lower()}@ryoku-dev"),
        ("kv", "OS", "NixOS / Arch Linux"),
        ("kv", "Host", "Ryoku-dev"),
        ("kv", "Shell", "zsh / nix-shell"),
        ("kv", "IDE", "Neovim"),
        ("blank", ""),
        ("kv", "Languages.Programming", "Kotlin, Java, C++, Python, Nix"),
        ("kv", "Languages.Data", "JSON, YAML, TOML, Markdown"),
        ("kv", "Graphics.And.Robotics", "Skiko (Skia), OpenGL, WPILib NT4"),
        ("kv", "Build.And.Tooling", "Gradle, jpackage, GitHub Actions"),
        ("blank", ""),
        ("section", "Focus"),
        ("kv", "Software.Robotics", "FRC Dashboards & Predictive Telemetry"),
        ("kv", "Software.Systems", "Linux Ricing, NixOS & Open Source Dev"),
        ("blank", ""),
        ("section", "GitHub Stats"),
        (
            "kv",
            "Repos",
            f"{stats['repos']}  |  Stars: {stats['stars']}  |  Forks: {stats['forks']}",
        ),
        (
            "kv",
            "Activity",
            f"Commits: {stats['commits']:,}  |  PRs: {stats['prs']:,}  |  Followers: {stats['followers']}",
        ),
        (
            "kv",
            "Contributions",
            f"{stats['contributions']:,} (past year)",
        ),
    ]

    svg_parts = [
        f'<svg xmlns="http://w3.org" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "  .mono { font-family: 'DejaVu Sans Mono', 'JetBrains Mono', 'Fira Code', Consolas, monospace; font-size: 12px; }",
        "  .ascii { fill: #cdd6f4; font-size: 11px; letter-spacing: 0.4px; }",
        "  .title { fill: #89b4fa; font-weight: bold; }",
        "  .section { fill: #cdd6f4; font-weight: bold; }",
        "  .key { fill: #89b4fa; }",
        "  .dots { fill: #45475a; }",
        "  .val { fill: #bac2de; }",
        "  .rule { stroke: #313244; stroke-width: 1; }",
        "</style>",
        f'<rect width="{width}" height="{height}" rx="12" fill="#181825" stroke="#313244" stroke-width="1.5"/>',
    ]

    # Render left ASCII block
    ascii_y = 32
    for line in ascii_lines:
        escaped = html.escape(line)
        svg_parts.append(
            f'<text x="{left_x}" y="{ascii_y}" class="mono ascii" xml:space="preserve">{escaped}</text>'
        )
        ascii_y += 15.5

    # Render right fastfetch info block
    y = 34
    col_chars = 72
    for item in rows:
        kind = item[0]
        if kind == "blank":
            y += 12
            continue
        if kind == "header":
            title = item[1]
            line_start = right_x + (len(title) + 2) * char_w
            line_end = width - 26
            svg_parts.append(f'<text x="{right_x}" y="{y}" class="mono title">{html.escape(title)}</text>')
            svg_parts.append(f'<line x1="{line_start:.1f}" y1="{y - 4}" x2="{line_end}" y2="{y - 4}" class="rule"/>')
            y += 22
        elif kind == "section":
            sec = item[1]
            line_start = right_x + (len(sec) + 2) * char_w
            line_end = width - 26
            svg_parts.append(f'<text x="{right_x}" y="{y}" class="mono section">{html.escape(sec)}</text>')
            svg_parts.append(f'<line x1="{line_start:.1f}" y1="{y - 4}" x2="{line_end}" y2="{y - 4}" class="rule"/>')
            y += 20
        elif kind == "kv":
            prefix, dots, val = format_kv(item[1], item[2], total_width=col_chars)
            svg_parts.append(
                f'<text x="{right_x}" y="{y}" class="mono" xml:space="preserve">'
                f'<tspan class="key">{html.escape(prefix)}</tspan>'
                f'<tspan class="dots">{html.escape(dots)}</tspan>'
                f'<tspan class="val">{html.escape(val)}</tspan>'
                f"</text>"
            )
            y += 19

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)


if __name__ == "__main__":
    art = image_to_ascii(AVATAR_PATH)
    gh_stats = fetch_github_stats(USERNAME, TOKEN)
    svg_content = build_svg(art, gh_stats)
    with open(OUT_SVG, "w", encoding="utf-8") as f:
        f.write(svg_content)
    print(f"Generated {OUT_SVG} successfully.")
