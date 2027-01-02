"""The daily read of a public list: when it reads, and what it outlives."""

from neutrino_hub.modules.ai.model_prices import PRICES_FAILED
from neutrino_hub.web.daily_read_sampler import PanelDailyReadSampler


def _sampler(*, refresh=lambda: "written", held=None) -> PanelDailyReadSampler:
    return PanelDailyReadSampler(name="lab", refresh=refresh, held=lambda: held)


def test_a_read_returns_what_the_list_s_own_read_ended_in():
    assert _sampler(refresh=lambda: "refused").read_once() == "refused"


def test_a_read_that_raises_is_a_failed_read_the_loop_outlives():
    def refresh():
        raise RuntimeError("boom")

    assert _sampler(refresh=refresh).read_once() == PRICES_FAILED


def test_the_first_read_waits_out_what_is_left_of_the_day():
    assert _sampler(held={"fetched_at": "2000-01-01T00:00:00Z"}).first_wait_s() == 0
    assert _sampler(held=None).first_wait_s() == 0
    assert _sampler(held={"fetched_at": "2999-01-01T00:00:00Z"}).first_wait_s() > 0
