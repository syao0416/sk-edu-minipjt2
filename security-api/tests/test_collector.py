import io
import json
import zipfile

import httpx

from app.collector import download_result, latest_artifacts


def artifact(name, expired=False):
    return {"name": name, "expired": expired}


def test_uses_latest_attempt_of_each_service():
    artifacts = [
        artifact("scan-security-api-1"),
        artifact("scan-target-app-1"),
        artifact("scan-target-app-2"),
        artifact("scan-target-app-3"),
        artifact("scan-waf-1", expired=True),
        artifact("other"),
    ]
    latest = latest_artifacts(artifacts, attempt=2)
    assert {service: item["name"] for service, item in latest.items()} == {
        "security-api": "scan-security-api-1",
        "target-app": "scan-target-app-2",
    }


def make_client(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return httpx.Client(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, content=buffer.getvalue()))
    )


def test_reads_result_json_from_artifact():
    client = make_client({"bandit.json": "{}", "result.json": json.dumps({"passed": True})})
    assert download_result(client, {"archive_download_url": "https://example.com/zip"}) == {"passed": True}


def test_returns_none_without_result_json():
    client = make_client({"bandit.json": "{}"})
    assert download_result(client, {"archive_download_url": "https://example.com/zip"}) is None
