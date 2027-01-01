from scanner.github_client import GitHub, OversizeMetadata


def test_large_recursive_tree_falls_back_to_root(metadata,monkeypatch):
    client = GitHub()
    def request(path):
        if path.endswith("?recursive=1"):
            raise OversizeMetadata()
        if "/git/trees/" in path:
            return {"tree":[{"type":"blob","path":"lesson.pdf"}]}
        return {}
    monkeypatch.setattr(client,"get",request)
    assert client.evidence(metadata)[1] == ["lesson.pdf"]
