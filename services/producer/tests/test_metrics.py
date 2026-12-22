from app import metrics


def test_compteurs_existent_et_s_incrementent():
    before = metrics.RECORDS.labels("t")._value.get()
    metrics.RECORDS.labels("t").inc(3)
    assert metrics.RECORDS.labels("t")._value.get() == before + 3
    metrics.FETCH_ERRORS.labels("s").inc()
    metrics.DELIVERY_ERRORS.labels("t").inc()
