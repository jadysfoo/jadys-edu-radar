import json
import pytest
from conftest import STAMP
from fetch_data import Catalog
from library import changes
from search import search
from scanner.github_client import RateLimit
from scanner.main import scan
from scanner.storage import load, read, records, validate


class FakeGitHub:
    def __init__(self,meta,evidence):
        self.meta,self.text=meta,evidence
        self.calls=0
        self.remaining={}
        self.evidence_calls=0

    def search(self,query,page,size):
        return dict(items=[self.meta,self.meta],total_count=1,incomplete_results=False)

    def repo(self,identity):
        return self.meta

    def evidence(self,meta):
        self.evidence_calls+=1
        return self.text


@pytest.fixture
def catalog(tmp_path,metadata,evidence):
    client=FakeGitHub(metadata,evidence)
    manifest=scan(client,tmp_path,1,10,timestamp=STAMP)
    return tmp_path,client,manifest


def test_atomic_incremental_and_subscription(catalog):
    root,client,first=catalog
    assert first["total_resources"] == 1
    assert read(root,first["latest_update"])["added"] == 1
    assert read(root,first["recommendations"])["daily"] == ["123"]
    duplicate=scan(client,root,1,10,timestamp="2026-12-30T01:00:00Z")
    assert client.evidence_calls == 1
    assert read(root,duplicate["latest_update"])["added_ids"] == []
    reader=Catalog(root)
    items,more=search(reader,{"subjects":["mathematics"],"age":7})
    assert [r["id"] for r in items] == ["123"] and not more
    assert search(reader,{"age":10}) == ([],False)
    assert changes(reader,{"filters":{},"since":first["updated_at"]}) == {"added_ids":[],"updated_ids":[]}
    validate(root,duplicate)


def test_fatal_error_preserves_manifest(catalog):
    root,client,first=catalog
    prior=(root/"manifest.json").read_bytes()
    def fail(*args):
        raise RuntimeError("injected transport failure")
    client.search=fail
    with pytest.raises(RuntimeError):
        scan(client,root,1,10,timestamp="2026-12-30T01:00:00Z")
    assert (root/"manifest.json").read_bytes()==prior
    validate(root,first)


def test_partial_rate_limit_resumes(tmp_path,metadata,evidence):
    client=FakeGitHub(metadata,evidence)
    client.repo=lambda _: (_ for _ in ()).throw(RateLimit("resume later"))
    partial=scan(client,tmp_path,1,5,timestamp=STAMP)
    report=read(tmp_path,partial["latest_update"])
    assert report["rate_limited"] and report["pending"]==1 and not report["scan_complete"]
    client.repo=lambda _: metadata
    second=scan(client,tmp_path,0,5,timestamp="2026-12-30T01:00:00Z")
    assert second["total_resources"]==1


def test_weekly_outage_keeps_record_and_recovers(catalog):
    root,client,first=catalog
    client.repo=lambda _: None
    gone=scan(client,root,0,2,True,"2026-12-30T01:00:00Z")
    assert gone["total_resources"]==0
    assert records(root,gone)["123"]["status"]=="temporarily_unavailable"
    client.repo=lambda _:client.meta
    back=scan(client,root,0,2,True,"2026-12-31T01:00:00Z")
    assert back["total_resources"]==1 and not read(root,back["latest_update"])["added_ids"]


def test_tampering_detected(catalog):
    root,client,first=catalog
    (root/first["statistics"]).write_bytes(b"{}")
    with pytest.raises(ValueError,match="Integrity"):
        validate(root,first)
