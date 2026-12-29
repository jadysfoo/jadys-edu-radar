import sys
from pathlib import Path
import pytest
from scanner.analyze import analyze

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills"/"edu-radar"/"scripts"))
STAMP = "2026-12-29T01:00:00Z"


@pytest.fixture
def metadata():
    # Deliberately synthetic, confined to tests.
    return dict(id=123,name="lesson-fixture",full_name="fixture/lesson-fixture",
                description="Elementary school math worksheets for kids learning geometry.",
                topics=["math"],owner={"login":"fixture"},html_url="https://github.com/fixture/lesson-fixture",
                homepage=None,license=None,language="Python",stargazers_count=0,forks_count=0,open_issues_count=0,
                created_at=STAMP,pushed_at=STAMP,updated_at=STAMP,default_branch="main")


@pytest.fixture
def evidence():
    return ("An elementary school math and science lesson for ages 6–9. Printable geometry worksheets. "
            "Grade 1. Content is licensed under CC BY-SA 4.0. "*6,
            ["README.md","lessons/shapes.pdf","lessons/measurement.pdf","lessons/angles.pdf"],{})


@pytest.fixture
def record(metadata,evidence):
    result,reason = analyze(metadata,*evidence,STAMP)
    assert reason == "accepted"
    return result
