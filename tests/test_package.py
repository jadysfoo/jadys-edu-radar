import json
import re
from pathlib import Path
import yaml
from jsonschema import Draft202012Validator
from scanner.common import ROOT


def test_skill_structure():
    skill=ROOT/"skills"/"edu-radar"
    text=(skill/"SKILL.md").read_text("utf8")
    _,front,body=text.split("---",2)
    fields=yaml.safe_load(front)
    assert fields["name"]==skill.name and 1<=len(fields["description"])<=1024
    for path in re.findall(r"\]\((references/[^)]+)\)",body):
        assert (skill/path).is_file()


def test_workflows():
    for name in ("daily-scan","weekly-validation","tests"):
        workflow=yaml.load((ROOT/".github"/"workflows"/f"{name}.yml").read_bytes(),Loader=yaml.BaseLoader)
        assert "on" in workflow and workflow["jobs"]
        if name!="tests":
            assert "workflow_dispatch" in workflow["on"] and workflow["on"]["schedule"]
            assert workflow["concurrency"]["group"]=="edu-radar-catalog"
        else:
            assert workflow["permissions"]["contents"]=="read"


def test_schemas_and_json():
    for path in (ROOT/"schemas").glob("*.json"):
        Draft202012Validator.check_schema(json.loads(path.read_bytes()))
    for path in (ROOT/"config").glob("*.json"):
        assert json.loads(path.read_bytes())


def test_no_site_and_no_private_state():
    for directory in ("web","frontend","website"):
        assert not (ROOT/directory).exists()
    assert not list((ROOT/"data").rglob("library.json"))
