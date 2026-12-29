"""Refresh the data line in all three project readmes."""
import re
from .common import ROOT
from .storage import load


def main():
    manifest = load(ROOT/"data")
    values = (manifest["total_resources"],manifest["updated_at"])
    for filename, template in (("README.md","{} active resources · Updated {}"),
                               ("README.zh-CN.md","已收录 {} 项有效资源 · 最近更新 {}"),
                               ("README.zh-TW.md","已收錄 {} 項有效資源 · 最近更新 {}")):
        path = ROOT/filename
        text = path.read_text("utf8")
        text,count = re.subn(r"<!--snapshot-->.*?<!--/snapshot-->",
                             "<!--snapshot-->"+template.format(*values)+"<!--/snapshot-->",text,flags=re.S)
        if count != 1:
            raise ValueError(f"Missing snapshot marker in {filename}")
        path.write_text(text,encoding="utf8")


if __name__ == "__main__":
    main()
