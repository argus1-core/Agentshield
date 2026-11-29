import pytest
from agentshield.firewall.circuit import CircuitBreaker

def test_circuit_breaker_loop_detection(tmp_path):
    db_file = str(tmp_path / "test_telem.db")
    cb = CircuitBreaker(max_budget_usd=1.0, max_identical_prompts=3, telemetry_db=db_file)
    
    prompt_hash = "abc123repeat"
    
    # 3 allowed
    for _ in range(3):
        is_safe, err = cb.check_pre_flight(prompt_hash)
        assert is_safe is True
        cb.record_request_start(prompt_hash)
        
    # 4th trips loop detector
    is_safe, err = cb.check_pre_flight(prompt_hash)
    assert is_safe is False
    assert "infinite loop" in err.lower()
    assert cb.is_tripped is True
