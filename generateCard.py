import html
import json
import os
import urllib.request

USERNAME = os.getenv("GITHUB_USERNAME", "Random-Coder-Dude")
TOKEN = os.getenv("GITHUB_TOKEN", "")
ASCII_PATH = "ascii.txt"
OUT_DIR = "terminal"

THEMES = {
    "dark": {
        "bg": "#181825",
        "border": "#313244",
        "ascii": "#cdd6f4",
        "title": "#89b4fa",
        "section": "#cdd6f4",
        "key": "#89b4fa",
        "dots": "#45475a",
        "val": "#bac2de",
        "rule": "#313244",
    },
    "light": {
        "bg": "#eff1f5",
        "border": "#ccd0da",
        "ascii": "#4c4f69",
        "title": "#1e66f5",
        "section": "#4c4f69",
        "key": "#1e66f5",
        "dots": "#bcc0cc",
        "val": "#5c5f77",
        "rule": "#ccd0da",
    },
}


def load_ascii(path: str) -> list[str]:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return [line.rstrip("\r\n") for line in f.readlines()]
    return [
        "          .::--====--::.          ",
        "      .:=+*#%@@@@@@@@%#*+=:.      ",
        "    :=*%@@@#*+=-::::-=+*#@@@%*=   ",
        "  .+%@@#+-:.            .:-+%@@%+.",
        " .*@@#=.                    .=#@@*",
        ".#@@+.    .:=+*######*+=:.    .+@@",
        "+@@+    :*%@@@@@%%%%@@@@@%*:    +@",
        "@@%    +%@@%+-:.    .:-+%@@%+    %",
        "@@=   =@@@+.            .+@@@=   =",
        "@@:  :@@@+    .:----:.    +@@@:  :",
        "@@   =@@@    :+%@@@@%+:    @@@=   ",
        "@@   =@@@    *@@@@@@@@*    @@@=   ",
        "@@:  :@@@+   :+%@@@@%+:   +@@@:  :",
        "@@=   =@@@+.   .:--:.   .+@@@=   =",
        "@@%    +%@@%+-:.    .:-+%@@%+    %",
        "+@@+    :*%@@@@@%%%%@@@@@%*:    +@",
        ".#@@+.    .:=+*######*+=:.    .+@@",
        " .*@@#=.                    .=#@@*",
        "  .+%@@#+-:.            .:-+%@@%+.",
        "    :=*%@@@#*+=-::::-=+*#@@@%*=   ",
        "      .:=+*#%@@@@@@@@%#*+=:.      ",
        "          .::--====--::.          ",
    ]


def fetch_github_stats(username: str, token: str) -> dict:
    stats = {"repos": 0, "stars": 0, "forks": 0, "followers": 0, "commits": 0, "prs": 0, "contributions": 0}
    headers = {"User-Agent": "profile-card-generator"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    api_base = "https://api." + "github.com"

    try:
        req = urllib.request.Request(f"{api_base}/users/{username}", headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            u = json.loads(resp.read().decode())
            stats["repos"] = u.get("public_repos", 0)
            stats["followers"] = u.get("followers", 0)

        req_repos = urllib.request.Request(
            f"{api_base}/users/{username}/repos?per_page=100&type=owner",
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
                f"{api_base}/graphql",
                data=json.dumps(query).encode(),
                headers={**headers, "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(gql_req, timeout=10) as resp:
                cc = json.loads(resp.read().decode())["data"]["user"]["contributionsCollection"]
                stats["commits"] = cc["totalCommitContributions"]
                stats["prs"] = cc["totalPullRequestContributions"]
                stats["contributions"] = cc["contributionCalendar"]["totalContributions"]
    except Exception as exc:
        print(f"Warning: GitHub API fetch partial/failed: {exc}")

    return stats


def format_kv(key: str, value: str, total_width: int = 72) -> tuple[str, str, str]:
    prefix = f". {key}: "
    dots_len = max(2, total_width - len(prefix) - len(value))
    return prefix, "." * dots_len + " ", value


def build_svg(ascii_lines: list[str], stats: dict, theme: dict) -> str:
    width, height = 960, 460
    left_x, right_x, char_w = 24, 395, 7.22
    svg_ns = "http://www." + "w3.org/2000/svg"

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
        ("kv", "Repos", f"{stats['repos']}  |  Stars: {stats['stars']}  |  Forks: {stats['forks']}"),
        ("kv", "Activity", f"Commits: {stats['commits']:,}  |  PRs: {stats['prs']:,}  |  Followers: {stats['followers']}"),
        ("kv", "Contributions", f"{stats['contributions']:,} (past year)"),
    ]

    svg = [
        f'<svg xmlns="{svg_ns}" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>",
        "  .mono { font-family: 'DejaVu Sans Mono', 'JetBrains Mono', 'Fira Code', Consolas, monospace; font-size: 12px; }",
        f"  .ascii {{ fill: {theme['ascii']}; font-size: 11px; letter-spacing: 0.4px; }}",
        f"  .title {{ fill: {theme['title']}; font-weight: bold; }}",
        f"  .section {{ fill: {theme['section']}; font-weight: bold; }}",
        f"  .key {{ fill: {theme['key']}; }}",
        f"  .dots {{ fill: {theme['dots']}; }}",
        f"  .val {{ fill: {theme['val']}; }}",
        f"  .rule {{ stroke: {theme['rule']}; stroke-width: 1; }}",
        "</style>",
        f'<rect width="{width}" height="{height}" rx="12" fill="{theme["bg"]}" stroke="{theme["border"]}" stroke-width="1.5"/>',
    ]

    ay = 32.0
    for line in ascii_lines:
        svg.append(f'<text x="{left_x}" y="{ay}" class="mono ascii" xml:space="preserve">{html.escape(line)}</text>')
        ay += 15.5

    y = 34
    for item in rows:
        kind = item[0]
        if kind == "blank":
            y += 12
        elif kind == "header":
            title = item[1]
            ls = right_x + (len(title) + 2) * char_w
            svg.append(f'<text x="{right_x}" y="{y}" class="mono title">{html.escape(title)}</text>')
            svg.append(f'<line x1="{ls:.1f}" y1="{y - 4}" x2="{width - 26}" y2="{y - 4}" class="rule"/>')
            y += 22
        elif kind == "section":
            sec = item[1]
            ls = right_x + (len(sec) + 2) * char_w
            svg.append(f'<text x="{right_x}" y="{y}" class="mono section">{html.escape(sec)}</text>')
            svg.append(f'<line x1="{ls:.1f}" y1="{y - 4}" x2="{width - 26}" y2="{y - 4}" class="rule"/>')
            y += 20
        elif kind == "kv":
            prefix, dots, val = format_kv(item[1], item[2], total_width=72)
            svg.append(
                f'<text x="{right_x}" y="{y}" class="mono" xml:space="preserve">'
                f'<tspan class="key">{html.escape(prefix)}</tspan>'
                f'<tspan class="dots">{html.escape(dots)}</tspan>'
                f'<tspan class="val">{html.escape(val)}</tspan>'
                f"</text>"
            )
            y += 19

    svg.append("</svg>")
    return "\n".join(svg)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    art = load_ascii(ASCII_PATH)
    stats = fetch_github_stats(USERNAME, TOKEN)

    with open(os.path.join(OUT_DIR, "profile-dark.svg"), "w", encoding="utf-8") as f:
        f.write(build_svg(art, stats, THEMES["dark"]))

    with open(os.path.join(OUT_DIR, "profile-light.svg"), "w", encoding="utf-8") as f:
        f.write(build_svg(art, stats, THEMES["light"]))

    print("Generated terminal/profile-dark.svg and terminal/profile-light.svg")
