from app.main import health_check, root

def test_health_check_function():
    result = health_check()
    assert result["status"] == "healthy"
    assert "hardware" in result
    assert result["hardware"]["device"] in ["cpu", "cuda"]
    assert "version" in result

def test_root_endpoint_function():
    result = root()
    assert "docs_url" in result
    assert "health_url" in result
