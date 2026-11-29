import json

from launchlens.benchmark import BenchmarkResult
from launchlens.schemas import GeneratedArtifact
from launchlens.ui import emit_json


def test_json_output_is_parseable(capsys) -> None:
    emit_json(
        GeneratedArtifact(
            artifact_type="pitch",
            source="demo",
            model="test",
            content="hello",
            files_analyzed=1,
            lines_analyzed=2,
            elapsed_ms=4,
        )
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload["artifact_type"] == "pitch"
    assert payload["files_analyzed"] == 1


def test_benchmark_json_output_is_parseable(capsys) -> None:
    emit_json(
        [
            BenchmarkResult(
                model="test-model",
                rounds=2,
                successful=2,
                failed=0,
                average_ms=10.0,
                median_ms=10.0,
                p95_ms=12.0,
                samples=(9.0, 11.0),
            )
        ]
    )
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["model"] == "test-model"
    assert payload[0]["successful"] == 2
