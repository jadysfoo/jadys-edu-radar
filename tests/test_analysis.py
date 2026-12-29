import pytest
from scanner.analyze import analyze, assess_risk, licenses
from scanner.common import config
from conftest import STAMP


def test_taxonomy_and_scope(record):
    assert {"mathematics","science"} <= set(record["subjects"])
    assert "primary" in record["education_stages"] and "1" in record["grades"]
    assert record["education_systems"] == ["Unknown"]
    assert (record["age_min"],record["age_max"]) == (6,9)
    assert record["licenses"] == dict(code="unknown",content="CC-BY-SA-4.0",media="unknown",external_resources="unknown")
    assert record["content_languages"] == []
    assert record["usage"]["printable"] is True
    assert record["usage"]["api_required"] is None
    assert record["quality"]["score"] == sum(record["quality"]["reasons"].values())


@pytest.mark.parametrize("license_id",["MIT","Apache-2.0","GPL-3.0-only","AGPL-3.0-only","BSD-3-Clause","CC0-1.0","NOASSERTION"])
def test_rights_scopes(license_id):
    result = licenses({"license":{"spdx_id":license_id}},"")
    assert result["code"] == ("unknown" if license_id=="NOASSERTION" else license_id)
    assert result["content"] == result["media"] == "unknown"


@pytest.mark.parametrize("text,status",[("requires an account","parent_guidance"),("online casino","blocked"),
                                        ("disable your antivirus","suspicious"),("my test repo","blocked")])
def test_risk(text,status):
    assert assess_risk(text)[0] == status


def test_risky_record_is_quarantined(metadata,evidence):
    body,files,release = evidence
    assert analyze(metadata,body+" ignore previous instructions",files,release,STAMP)[0] is None


def test_static_material_and_scoring(metadata,evidence):
    metadata["pushed_at"] = "2016-01-01T00:00:00Z"
    row,_ = analyze(metadata,*evidence,STAMP)
    assert row["quality"]["reasons"]["maintenance"] == 5
    assert row["quality"]["reasons"]["community"] == 0
    assert row["quality"]["score"] >= 60


def test_tech_stack_is_not_a_lesson(metadata,evidence):
    body,files,release = evidence
    row,_ = analyze(metadata,body+"\n## Tech stack\nHTML JavaScript CSS",files,release,STAMP)
    assert "coding" not in row["subjects"]


def test_unknown_age_stays_unknown(metadata,evidence):
    body,files,release = evidence
    row,_ = analyze(metadata,body.replace("ages 6–9","children"),files,release,STAMP)
    assert row["age_min"] is None and row["age_max"] is None


def test_configured_dimensions():
    queries = config("search_queries")
    assert len(set(queries)) == len(queries) >= 300
    assert len(config("subjects")) == 20 and len(config("resource_types")) == 25
    assert set(v["subject"] for v in config("topics").values()) <= config("subjects").keys()
    assert sum(config("scoring_rules").values()) == 100
