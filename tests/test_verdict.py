from mrnotes.verdict import movie_verdict

P, N = "긍정", "부정"


def test_fewer_than_three_reviews_is_not_enough():
    assert movie_verdict([P, P])["verdict"] == "평가 부족"
    assert movie_verdict([])["verdict"] == "평가 부족"


def test_seventy_percent_positive_is_well_received():
    assert movie_verdict([P] * 7 + [N] * 3)["verdict"] == "호평"


def test_thirty_percent_positive_is_poorly_received():
    assert movie_verdict([P] * 3 + [N] * 7)["verdict"] == "혹평"


def test_between_thresholds_is_mixed():
    assert movie_verdict([P, P, N, N])["verdict"] == "호불호"


def test_counts_and_ratio_are_reported():
    v = movie_verdict([P, P, N])
    assert v["total"] == 4 and v["positive"] == 2 and v["negative"] == 1
    assert v["positive_ratio"] == 0.667


def test_empty_ratio_is_zero_not_error():
    assert movie_verdict([])["positive_ratio"] == 0.0
