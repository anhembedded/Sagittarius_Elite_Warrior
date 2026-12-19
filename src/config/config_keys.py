from enum import Enum


class ConfigKeys(str, Enum):
    """
    @brief Enumeration for application configuration keys to avoid magic strings.
    """

    #: `EPIC-025` PR 1.5a — what the Welcome screen says the application is.
    #: Here rather than as a constant in a widget because the shell shows it
    #: and the shell may not import the legacy tree, where `_WINDOW_TITLE`
    #: lives; `tests/unit/architecture/test_app_version_matches_pyproject.py`
    #: keeps the version honest against `pyproject.toml`.
    APP_NAME = "app.name"
    APP_VERSION = "app.version"
    BINANCE_RATE_LIMIT_DELAY_MS = "binance.rate_limit_delay_ms"
    DATABASE_DIR = "database.dir"
    # There is no key for the *market data* venue (`EPIC-021A` made endpoint
    # resolution a function of the venue, `binance_endpoints.py`). A screen that
    # acts on a trading venue reads that venue's own market (`BUG-172`) and one
    # that acts on none reads the public mainnet (`DEFAULT_MARKET_DATA_VENUE`);
    # `exchange.market_data_venue` is retired, and only
    # `retired_data_source_setting.py` still names it, to label legacy candles.
    #: `EPIC-021F` — where an order would be sent, independent of where chart
    #: data comes from (ADR §2). Defaults to `TradingVenue.DISABLED` — trading is
    #: opt-in, never on by config omission. Values are `TradingVenue` members.
    EXCHANGE_TRADING_VENUE = "exchange.trading_venue"
    #: `EPIC-028A` — the set of venues live at once (ADR D4), a JSON list
    #: of `TradingVenue` values in priority order. Wins over the scalar
    #: `EXCHANGE_TRADING_VENUE` whenever present; a config holding only the
    #: scalar still reads as a one-element set (`"disabled"` as empty).
    EXCHANGE_TRADING_VENUES = "exchange.trading_venues"
    LOG_FORMAT = "LOG_FORMAT"
    LOG_LEVEL = "log.level"
    LOG_CONSOLE_ENABLED = "log.console.enabled"
    LOG_VIEWER_ENABLED = "log.viewer.enabled"
    LOG_VIEWER_HOST = "log.viewer.host"
    LOG_VIEWER_PORT = "log.viewer.port"
    LOG_VIEWER_MODULE = "log.viewer.module"

    # Interactive shell (`presentation/cli/interactive_shell.py`) — the
    # command routing table (`{cmd_name: {"help": ..., ...}}`) that drives
    # both `default()`'s dispatch and `do_help()`'s listing.
    CLI_COMMANDS = "CLI_COMMANDS"

    # Chart Configuration
    CHART_CARD_MAX_ZOOM_OUT_CANDLES = "CHART_CARD_MAX_ZOOM_OUT_CANDLES"

    # Backtest Configuration
    BACKTEST_LOG_MAX_ENTRIES = "backtest.log_max_entries"
    BACKTEST_CHART_OPENGL_ENABLED = "backtest.chart.opengl_enabled"
    BACKTEST_CHART_CACHED_INTERACTION_ENABLED = (
        "backtest.chart.cached_interaction_enabled"
    )
    #: Safety cap on how many candles the Backtest chart loads. It exists
    #: only to bound memory: per-frame pan cost is flat in history size
    #: (viewport windowing draws ~200 bars regardless), so this should stay
    #: large enough to cover a whole backtested range. A chart shorter than
    #: the run leaves trade markers sitting over empty space.
    BACKTEST_CHART_KLINES_FETCH_LIMIT = "backtest.chart.klines_fetch_limit"
    #: Which concrete View the Backtest screen is built with, chosen once at
    #: bootstrap (`EPIC-013F`). A View is never swapped while the app runs —
    #: the Presenter is not built to survive that — so this is read exactly
    #: once, when the router registers the screen. Values are the members of
    #: `screens.backtest.view_factory.BacktestViewKey`.
    BACKTEST_VIEW = "backtest.view"
    #: `BOT-115B` — where "Save report" writes by default, mirroring
    #: `DATABASE_DIR`'s own `config.get(...) or <cwd>/<name>` fallback shape.
    BACKTEST_REPORTS_DIR = "backtest.reports_dir"

    # Market Data Hub / KLine Inspector
    #: `BOT-112D` — where "Export" writes by default, mirroring
    #: `BACKTEST_REPORTS_DIR`'s own `config.get(...) or <cwd>/<name>` fallback shape.
    MARKET_DATA_EXPORTS_DIR = "market_data.exports_dir"

    # Developer mode — enables extra UI instrumentation (e.g. click logging)
    DEV_MODE = "dev.mode"

    # `EPIC-021G` — live trading. `TRADING_ENABLED`'s saved value is
    # intentionally NEVER read into `TradingSessionState` at boot (see that
    # class's own docstring) — it exists here only so the safe default is
    # documented in `app_config.json`, the same reason
    # `EXCHANGE_TRADING_VENUE` got one (`EPIC-021F`).
    TRADING_ENABLED = "trading.enabled"
    #: Blocks a live order once this many have been sent this session —
    #: the one limit that stops a runaway signal loop outright.
    TRADING_MAX_ORDERS_PER_SESSION = "trading.max_orders_per_session"
    #: `EPIC-029B` — where bots are stored, one JSON file each. Unset means
    #: `<repo root>/state/bots`; the sanity tier points it at a temporary
    #: directory so a test boot never rewrites a real bot (PR #318 review).
    BOTS_STATE_DIR = "bots.state_dir"
    #: `EPIC-026L` — the account-level loss cap: the day's loss, summed over this host's bots, at
    #: which every bot is stopped and none starts again until the owner acknowledges
    #: (`bot loss-cap-ack`). Written as an amount and its quote asset, `"500 USDT"`. The figure is
    #: the owner's and has no default: empty means the cap is off, and the pre-flight says so. A
    #: set value that cannot be read stops the host from starting (`parse_loss_cap_figure`).
    BOTS_ACCOUNT_LOSS_CAP = "bots.account_loss_cap"
    #: Blocks a single order whose notional exceeds this many USDT.
    TRADING_MAX_NOTIONAL_PER_ORDER_USDT = "trading.max_notional_per_order_usdt"
    #: Blocks a new order on a symbol that already has this many open
    #: positions — 1 enforces the One-way-mode assumption (ADR §6).
    TRADING_MAX_POSITIONS_PER_SYMBOL = "trading.max_positions_per_symbol"
    #: Blocks a second order on the same symbol sent sooner than this many
    #: seconds after the previous one — the same class of problem
    #: `_MIN_ZONE_BARS` (`BUG-077`) already exists to prevent.
    TRADING_MIN_ORDER_INTERVAL_SECONDS = "trading.min_order_interval_seconds"
    #: `EPIC-029` ADR O1 — the most any bot's owner budget may declare
    #: (`OwnerBudgetCaps`): open orders at once, the shortest gap between two
    #: of its orders, and its order rate. Approved by the user on 2026-10-03.
    TRADING_BOT_LIMITS_MAX_OPEN_ORDERS = "trading.bot_limits.max_open_orders"
    TRADING_BOT_LIMITS_MIN_ORDER_SPACING_MS = "trading.bot_limits.min_order_spacing_ms"
    TRADING_BOT_LIMITS_MAX_ORDERS_PER_MINUTE = (
        "trading.bot_limits.max_orders_per_minute"
    )
    #: The one symbol `MarketTickEventHandler`'s live strategy path reacts
    #: to — every tick for any other symbol is ignored (`EPIC-021G` §6.x:
    #: mixing candles from two symbols through one `StrategyEngine`'s
    #: indicators would corrupt their state). Multi-symbol live trading is
    #: `EPIC-021I`'s screen, not this task's scope.
    TRADING_LIVE_SYMBOL = "trading.live_symbol"
    #: Which `StrategyRegistry` key the live tick path evaluates. Empty
    #: string (the default) means "no live strategy configured" —
    #: `MarketTickEventHandler` then stays the inert logger it always was.
    TRADING_LIVE_STRATEGY_KEY = "trading.live_strategy_key"
    #: `EPIC-022F` — the parameter values for `TRADING_LIVE_STRATEGY_KEY`'s
    #: strategy, as a JSON object string (`{"fast_period": 12}`). A JSON
    #: blob rather than one config key per parameter because the parameter
    #: SET is declared by each strategy's own `setup()` and differs per
    #: strategy — a fixed key list could not describe six strategies, and
    #: would go stale the moment a seventh declares a new input. Empty
    #: string (the default) means "every declared default", which is what
    #: `build_engine(params=None)` already does.
    TRADING_LIVE_STRATEGY_PARAMS = "trading.live_strategy_params"
    #: `BOT-063` — every indicator script's saved parameter values (Tools →
    #: Indicator parameters…, the Market mode since `EPIC-033P` deleted the
    #: Dev Board; the stored key keeps its old name so saved values survive), as one JSON object keyed by script key
    #: (`{"ema_20": {"period": 25}, "macd_full": {"fast_period": 10}}`) —
    #: same "one blob, not one key per field" reasoning as
    #: `TRADING_LIVE_STRATEGY_PARAMS` just above, except keyed by script
    #: since several scripts can be enabled and edited at once, unlike the
    #: one live strategy. Empty string (the default) means "every script
    #: uses its own declared defaults".
    DASHBOARD_INDICATOR_SCRIPT_PARAMS = "dashboard.indicator_script_params"
    #: The one `TimeFrame` `MarketTickEventHandler`'s live strategy path
    #: reacts to — every tick for any other interval is ignored, the same
    #: reason `TRADING_LIVE_SYMBOL` filters by symbol (`BUG-085`: mixing
    #: candles from two intervals through one `StrategyEngine`'s indicators
    #: would corrupt their state exactly like mixing symbols does). Empty
    #: string (the default) means "no live interval configured" — it must
    #: NOT default to some guessed interval, since a wrong guess is a wrong
    #: strategy. `EPIC-021I`'s `TimeframePicker` sets this.
    TRADING_LIVE_INTERVAL = "trading.live_interval"
    #: `BUG-084` — was a hardcoded `20.0` inside `LiveTradingCoordinator`,
    #: paired with `TRADING_MAX_NOTIONAL_PER_ORDER_USDT`'s 500 USDT cap,
    #: left a usable-balance window of roughly 500-2,500 USDT with no
    #: account outside it able to place a single order (including Futures
    #: Testnet's own 15,000 USDT default balance) — and no visible reason
    #: why. A percentage of current equity, same semantics as
    #: `PositionSizingType.PERCENT_OF_EQUITY`.
    TRADING_LIVE_SIZING_PERCENT = "trading.live_sizing_percent"
    #: `BUG-084` — was a hardcoded `1.0` alongside `TRADING_LIVE_SIZING_PERCENT`.
    TRADING_LIVE_LEVERAGE = "trading.live_leverage"
    #: `BUG-117` — how often `PositionRefreshService` re-polls
    #: `GetOpenPositionsQuery` to keep the Positions table's mark
    #: price/unrealized PnL from going stale between exchange-driven
    #: `ACCOUNT_UPDATE` events. Clamped at read time to
    #: `_MIN_POSITION_REFRESH_INTERVAL_SECONDS`
    #: (`binance_bot_module.py`) — a value below that floor is silently
    #: raised to it, with a one-line log saying so, rather than let a
    #: misconfigured near-zero interval spend this account's Binance
    #: request-weight budget (default 2400/min) on nothing else.
    TRADING_POSITION_REFRESH_INTERVAL_SECONDS = (
        "trading.position_refresh_interval_seconds"
    )
    #: `EPIC-047H` - how often the host reads again the exchange facts of each bot with exposure, for the
    #: VPS tab (seconds; 0 = never). Below `REFRESH_INTERVAL_LOWEST_S` it is raised to it. A read-only
    #: refresh at `RequestPriority.ROUTINE`, inside `OPERATIONS_VPS_FACTS_WEIGHT_CEILING_PCT`.
    OPERATIONS_VPS_FACTS_REFRESH_INTERVAL_S = "operations.vps_facts_refresh_interval_s"
    #: `EPIC-047H` - the share of the venue's per-minute request weight everything the host reads for the
    #: VPS tab may spend (percent). Above `CEILING_HIGHEST_PCT` it is lowered to it, so no setting reaches
    #: the 70 % soft line the exit reserve starts at.
    OPERATIONS_VPS_FACTS_WEIGHT_CEILING_PCT = "operations.vps_facts_weight_ceiling_pct"
    #: `BOT-241` - how often the host reads again the account of each Futures venue it has a bot on, bots at rest
    #: included, for the VPS tab (seconds). Below `ACCOUNT_LOWEST_FUTURES_S` it is raised to it. A read-only
    #: refresh at `RequestPriority.ROUTINE`, inside `OPERATIONS_VPS_FACTS_WEIGHT_CEILING_PCT`.
    OPERATIONS_VPS_ACCOUNT_REFRESH_FUTURES_S = (
        "operations.vps_account_refresh_futures_s"
    )
    #: `BOT-241` - the same for a Spot venue, whose account read weighs more (below `ACCOUNT_LOWEST_SPOT_S` it is raised).
    OPERATIONS_VPS_ACCOUNT_REFRESH_SPOT_S = "operations.vps_account_refresh_spot_s"
    #: `EPIC-047H` - whether the host writes the market-data file (forming candles, last and mark price)
    #: for the VPS tab. Off: the tab says "not published by the host".
    OPERATIONS_VPS_MARKET_RECORDER_ENABLED = "operations.vps_market_recorder_enabled"
    #: `EPIC-047H` - whether this process runs the VPS feed at all (recorder, refresher, both files). On
    #: for the headless host; the GUI entry point turns it off for its run, so a desktop never spends
    #: weight on its own IP for files nothing on it reads.
    OPERATIONS_VPS_FEED_ENABLED = "operations.vps_feed_enabled"
    #: `EPIC-047F` - whether the host keeps each bot's own INFO+ log lines in bounded files for the VPS tab
    #: (`state/bot-logs/`). On by default: bounded, owner-only, a line that may hold a secret is dropped whole.
    OPERATIONS_VPS_LOG_ENABLED = "operations.vps_log_enabled"

    # `BOT-018` — Telegram notification channel. Since `EPIC-036C1` these two keys are only what
    # an older install still holds: `TelegramConfigMigration` moves them into the secret store at
    # boot and clears them, and the Telegram alert channel reads the store, never these keys.
    NOTIFICATIONS_TELEGRAM_BOT_TOKEN = "notifications.telegram.bot_token"  # noqa: S105 - config key name, not a secret value
    NOTIFICATIONS_TELEGRAM_CHAT_ID = "notifications.telegram.chat_id"
