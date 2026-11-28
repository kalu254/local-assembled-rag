from rag import main


def test_default_floor_is_the_m4_rule_value():
    # Rule: smallest value excluding the whole off-topic class of calibration_m4 (0.616 max).
    assert main.MIN_SCORE == 0.62
