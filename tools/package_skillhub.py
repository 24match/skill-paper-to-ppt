"""Build a SkillHub ZIP from the Codex source tree without publishing it."""
import argparse
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

import yaml


ROOT = Path(__file__).resolve().parents[1]
# The existing SkillHub listing has a different identifier from the Codex skill.
SKILLHUB_SLUG = "skill-paper-to-ppt"
SKILLHUB_TITLE = "论文一键转换ppt小助手"
FILES = ("SKILL.md", "requirements.txt", "agents/openai.yaml", "assets/config.yaml",
         "references/**/*.md", "scripts/*.py", "scripts/*.ps1")


def skillhub_document(version):
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8-sig")
    _, header, body = text.split("---\n", 2)
    src = yaml.safe_load(header)
    ui = yaml.safe_load((ROOT / "agents/openai.yaml").read_text(encoding="utf-8"))["interface"]
    fields = {
        "name": src["name"],
        "slug": SKILLHUB_SLUG,
        "version": version,
        "displayName": SKILLHUB_TITLE,
        "summary": ui["short_description"],
        "description": src["description"],
        "tags": ["论文转PPT", "毕业答辩", "开题报告", "学术汇报", "PowerPoint"],
        "homepage": "https://github.com/24match/skill-paper-to-ppt",
    }
    if src.get("license"):
        fields["license"] = src["license"]
    # SkillHub CLI reads single-line scalars and inline arrays.
    data = "".join(f"{k}: {json.dumps(v, ensure_ascii=False)}\n" for k, v in fields.items())
    note = ("\n如果安装目录中所有文件都在同一层，读取下方资料和运行脚本时，"
            "请在技能根目录按文件名查找，省略 references/、references/scenarios/、"
            "scripts/ 和 assets/ 等前缀。\n")
    body = body.replace("## 按任务读取资料\n", "## 按任务读取资料\n" + note, 1)
    return fields["slug"], f"---\n{data}---\n{body}".encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="Release number, e.g. 1.0.0")
    parser.add_argument("--output", type=Path, default=ROOT.parent / "skillhub-release")
    args = parser.parse_args()
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", args.version):
        parser.error("Expected a stable version such as 1.0.0")
    slug, document = skillhub_document(args.version)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or not 2 <= len(slug) <= 128:
        parser.error("Invalid slug")
    files = {}
    for pattern in FILES:
        for path in sorted(ROOT.glob(pattern)):
            if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
                raise ValueError(f"Unexpected link: {path}")
            key = path.relative_to(ROOT).as_posix()
            files[key] = document if key == "SKILL.md" else path.read_bytes()
    for name in ("requirements.txt", "assets/config.yaml", "scripts/build_deck.py"):
        if name not in files:
            raise FileNotFoundError(name)
    args.output.mkdir(parents=True, exist_ok=True)
    if len({Path(key).name.casefold() for key in files}) != len(files):
        raise ValueError("Duplicate filenames would conflict in a flattened SkillHub download")
    archive = args.output / f"{slug}-{args.version}.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        for name, content in files.items():
            z.writestr(name, content)
    print(f"{archive} ({len(files)} files)")


if __name__ == "__main__":
    main()
