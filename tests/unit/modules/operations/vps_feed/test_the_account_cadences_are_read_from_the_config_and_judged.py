"""`BOT-241` - the two account cadences reach the refresher from the config, each against its own floor.

The decision record of 2026-12-19 (D3) gives the owner's floors, 15 s on Futures and 30 s on Spot. The composition reads the
two keys and judges them; swapping the keys, ignoring the config or dropping the note for the log would otherwise pass
every other test, which builds its settings by hand."""

from __future__ import annotations

from Sagittarius_Elite_Warrior.src.config.config_keys import ConfigKeys
from Sagittarius_Elite_Warrior.src.modules.operations.composition.vps_feed_bindings import (
    with_account_intervals,
)
from Sagittarius_Elite_Warrior.src.modules.operations.contracts.vps_feed_settings import (
    ACCOUNT_DEFAULT_FUTURES_S,
    ACCOUNT_DEFAULT_SPOT_S,
    ACCOUNT_LOWEST_FUTURES_S,
    ACCOUNT_LOWEST_SPOT_S,
    VpsFeedSettings,
)
from Sagittarius_Elite_Warrior.src.support.binance_gateway.contracts.trading_venue import (
    TradingVenue,
)
from sagittarius_engine.infrastructure.config.dict_config import DictConfig

FUTURES_KEY = ConfigKeys.OPERATIONS_VPS_ACCOUNT_REFRESH_FUTURES_S.value
SPOT_KEY = ConfigKeys.OPERATIONS_VPS_ACCOUNT_REFRESH_SPOT_S.value


def _settings(values: dict[str, object]) -> VpsFeedSettings:
    return with_account_intervals(
        VpsFeedSettings.judged(120, 3.0, True), DictConfig(values)
    )


def test_each_market_takes_its_own_key_and_the_keys_are_not_crossed() -> None:
    settings = _settings({FUTURES_KEY: 200, SPOT_KEY: 90})

    assert settings.account_every_s(TradingVenue.FUTURES_TESTNET) == 200
    assert settings.account_every_s(TradingVenue.SPOT_TESTNET) == 90
    assert settings.notes == ()


def test_a_setting_below_its_floor_is_raised_to_it_and_says_so() -> None:
    settings = _settings({FUTURES_KEY: 5, SPOT_KEY: 10})

    assert settings.account_every_futures_s == ACCOUNT_LOWEST_FUTURES_S
    assert settings.account_every_spot_s == ACCOUNT_LOWEST_SPOT_S
    assert len(settings.notes) == 2


def test_a_setting_that_is_not_positive_falls_back_to_the_default_and_says_so() -> None:
    settings = _settings({FUTURES_KEY: 0, SPOT_KEY: -1})

    assert settings.account_every_futures_s == ACCOUNT_DEFAULT_FUTURES_S
    assert settings.account_every_spot_s == ACCOUNT_DEFAULT_SPOT_S
    assert len(settings.notes) == 2


def test_an_unset_key_uses_the_default_without_a_note() -> None:
    settings = _settings({})

    assert settings.account_every_futures_s == ACCOUNT_DEFAULT_FUTURES_S
    assert settings.account_every_spot_s == ACCOUNT_DEFAULT_SPOT_S
    assert settings.notes == ()
