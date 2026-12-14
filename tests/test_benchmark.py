from launchlens.benchmark import BenchmarkRunner


class FakeClient:
    def __init__(self, model: str) -> None:
        self.model = model

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def complete(self, prompt: str, max_tokens: int | None = None):
        return object()


def test_benchmark_records_successes() -> None:
    result = BenchmarkRunner(lambda model: FakeClient(model)).run(
        ["model-a"], "pitch", 2
    )
    assert result[0].successful == 2
    assert result[0].failed == 0
    assert result[0].average_ms >= 0


def test_benchmark_records_failures() -> None:
    class FailingClient(FakeClient):
        def complete(self, prompt: str, max_tokens: int | None = None):
            raise RuntimeError("boom")

    result = BenchmarkRunner(lambda model: FailingClient(model)).run(
        ["model-a"], "pitch", 2
    )
    assert result[0].successful == 0
    assert result[0].failed == 2
    assert result[0].samples == ()
