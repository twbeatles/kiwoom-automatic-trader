"""
Kiwoom Pro Algo-Trader Config v4.5
REST API 기반 + 확장 기능 설정
"""

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Set


def _resolve_base_path() -> Path:
    """설정·거래내역·로그의 기준 폴더.

    onefile exe에서 ``__file__``은 종료 시 삭제되는 임시 폴더를 가리킨다.
    exe를 옮기거나 새로 빌드해도 유지되도록 사용자 폴더를 쓴다.
    """
    if getattr(sys, "frozen", False):
        root = os.environ.get("LOCALAPPDATA") or str(Path.home())
        path = Path(root) / "KiwoomTrader"
        path.mkdir(parents=True, exist_ok=True)
        return path
    return Path(__file__).resolve().parents[2]


_BASE_PATH = _resolve_base_path()


def _default_market_intelligence_config() -> Dict[str, Any]:
    return {
        "enabled": True,
        "providers": {
            "news": True,
            "dart": True,
            "datalab": True,
            "macro": True,
        },
        "refresh_sec": {
            "news": 60,
            "dart": 60,
            "datalab": 60,
            "macro": 300,
        },
        "briefing_time": "08:50",
        "alert_channels": {
            "ui": True,
            "telegram": True,
        },
        "source_policy": {
            "core_sources": ["news", "dart"],
            "fail_on_core_error": True,
            "allow_partial_for_entry": False,
            "strict_entry_guard": False,
        },
        "scoring": {
            "news_block_threshold": -60,
            "news_boost_threshold": 60,
            "macro_block_threshold": -40,
            "headline_velocity_threshold": 5,
            "theme_heat_threshold": 60,
            "min_relevance_score": 0.4,
            "weights": {
                "keyword_frequency": 50,
                "datalab_change": 30,
                "ranking_intersection": 20,
            },
        },
        "soft_scale": {
            "enabled": True,
            "base_multiplier": 1.0,
            "positive_news_multiplier": 1.15,
            "theme_heat_multiplier": 1.10,
            "risk_on_multiplier": 1.05,
            "max_multiplier": 1.25,
        },
        "position_defense": {
            "enabled": True,
            "reduce_ratio": 0.5,
            "tighten_ts_start_scale": 0.5,
            "tighten_ts_stop_scale": 0.5,
            "allow_force_exit_on_high_risk_dart": True,
        },
        "portfolio_budget": {
            "enabled": True,
            "risk_off_scale": 0.7,
            "aggregate_negative_news_threshold": -80,
            "aggregate_negative_scale": 0.85,
        },
        "candidate_universe": {
            "enabled": True,
            "max_candidates": 20,
            "refresh_sec": 60,
            "promotion_news_score": 70,
            "promotion_theme_score": 70,
            "promotion_requires_dual_source": True,
            "active_ttl_sec": 900,
        },
        "replay": {
            "event_file": str(_BASE_PATH / "data" / "market_intelligence_events.jsonl"),
            "prefer_payload": True,
        },
        "ai": {
            "enabled": False,
            "provider": "gemini",
            "model": "gemini-2.5-flash-lite",
            "fallback_model": "gpt-5-mini",
            "daily_budget_krw": 1000,
            "max_calls_per_day": 30,
            "max_calls_per_symbol": 3,
            "min_score_to_call": 60,
            "apply_to_policy": True,
            "min_confidence_for_policy": 0.8,
            "allow_force_exit": False,
        },
        "macro_series": ["VIXCLS", "DGS10"],
    }


def _default_market_intel_state() -> Dict[str, Any]:
    return {
        "status": "idle",
        "updated_at": None,
        "news_score": 0.0,
        "news_sentiment": "neutral",
        "news_headlines": [],
        "headline_velocity": 0,
        "relevance_score": 0.0,
        "dart_events": [],
        "dart_risk_level": "normal",
        "dart_block_until": None,
        "event_type": "",
        "event_severity": "low",
        "action_policy": "allow",
        "size_multiplier": 1.0,
        "exit_policy": "none",
        "portfolio_budget_scale": 1.0,
        "theme_score": 0.0,
        "theme_keywords": [],
        "macro_regime": "neutral",
        "briefing_summary": "",
        "sources": {
            "news": {"status": "idle", "updated_at": None, "count": 0, "error": ""},
            "dart": {"status": "idle", "updated_at": None, "count": 0, "error": ""},
            "datalab": {
                "status": "idle",
                "updated_at": None,
                "value": 0.0,
                "error": "",
            },
            "macro": {"status": "idle", "updated_at": None, "summary": "", "error": ""},
            "ai": {"status": "idle", "updated_at": None, "error": ""},
        },
        "source_health": "",
        "seen_event_ids": [],
        "last_event_id": "",
        "last_position_action_event_id": "",
        "intel_updated_at": None,
        "intel_status": "idle",
        "intel_error": "",
        "last_alert": "",
        "ai_summary": {},
    }


@dataclass
class TradingConfig:
    """실시간 트레이딩 설정 (UI와 로직 분리용)"""

    # 기본 설정
    codes: List[str] = field(default_factory=list)
    betting_ratio: float = 10.0

    # 전략 파라미터
    k_value: float = 0.5
    loss_cut: float = 2.0
    ts_start: float = 3.0
    ts_stop: float = 1.5

    # 지표 사용 여부 및 설정
    use_rsi: bool = True
    rsi_period: int = 14
    rsi_upper: int = 70
    rsi_lower: int = 30

    use_stoch_rsi: bool = False
    stoch_upper: int = 80
    stoch_lower: int = 20

    use_macd: bool = True
    use_bb: bool = False
    bb_k: float = 2.0

    use_volume: bool = True
    volume_mult: float = 1.5

    # 리스크 관리
    max_holdings: int = 5
    use_risk_mgmt: bool = True
    max_daily_loss: float = 3.0
    daily_loss_basis: str = "total_equity"
    sync_history_flush_on_exit: bool = True

    # v4.3 신규 전략
    use_mtf: bool = False
    use_gap: bool = False
    use_dynamic_sizing: bool = False
    use_atr_stop: bool = False
    atr_mult: float = 2.0
    use_chandelier_exit: bool = False
    chandelier_mult: float = 2.5

    use_liquidity: bool = False
    min_avg_value: int = 10  # 억 단위

    use_spread: bool = False
    max_spread: float = 0.5

    use_market_limit: bool = False
    market_limit: int = 70

    use_sector_limit: bool = False
    sector_limit: int = 30

    use_partial_profit: bool = False

    # 추가 필드 (v4.3 대응)
    use_dmi: bool = False
    adx_threshold: int = 25

    use_ma: bool = False
    ma_short: int = 5
    ma_long: int = 20

    use_split: bool = False
    split_count: int = 3
    split_percent: float = 0.5

    use_time_strategy: bool = False
    use_entry_scoring: bool = False
    entry_score_threshold: int = 60

    # 확장 전략팩/포트폴리오/백테스트 (v5.0)
    strategy_pack: Dict[str, Any] = field(
        default_factory=lambda: {
            "primary_strategy": "volatility_breakout",
            "entry_filters": ["rsi", "volume", "macd"],
            "exit_overlays": ["trailing_stop", "atr_stop"],
            "risk_overlays": [
                "max_holdings",
                "daily_loss_limit",
                "news_risk_guard",
                "disclosure_event_guard",
                "macro_regime_guard",
                "intel_fresh_guard",
            ],
        }
    )
    strategy_params: Dict[str, Any] = field(default_factory=dict)
    portfolio_mode: str = "single_strategy"
    short_enabled: bool = False
    asset_scope: str = "kr_stock_live"
    backtest_config: Dict[str, Any] = field(
        default_factory=lambda: {
            "timeframe": "1d",
            "lookback_days": 365,
            "commission_bps": 5.0,
            "slippage_bps": 3.0,
        }
    )
    feature_flags: Dict[str, bool] = field(
        default_factory=lambda: {
            "use_modular_strategy_pack": True,
            "enable_backtest": True,
            "enable_external_data": True,
        }
    )
    market_intelligence: Dict[str, Any] = field(
        default_factory=_default_market_intelligence_config
    )

    # 실행 정책/추가 리스크 옵션 (기존 UI/설정과 정합)
    execution_mode: str = "signal_only"
    execution_policy: str = "market"
    allow_plaintext_secret_fallback: bool = False
    use_atr_sizing: bool = False
    risk_percent: float = 1.0
    use_breakout_confirm: bool = False
    breakout_ticks: int = 3
    use_cooldown: bool = False
    cooldown_min: int = 10
    use_time_stop: bool = False
    time_stop_min: int = 120

    # 시장 충격/VI/레짐/실행건전성 가드 (v4)
    use_shock_guard: bool = True
    shock_1m_pct: float = 1.5
    shock_5m_pct: float = 2.8
    shock_cooldown_min: int = 10

    use_vi_guard: bool = True
    vi_cooldown_min: int = 7
    vi_proxy_1m_pct: float = 4.0
    vi_proxy_spread_pct: float = 1.2

    use_regime_sizing: bool = True
    regime_elevated_atr_pct: float = 2.5
    regime_extreme_atr_pct: float = 4.0
    regime_size_scale_elevated: float = 0.7
    regime_size_scale_extreme: float = 0.4

    use_liquidity_stress_guard: bool = True
    stress_spread_pct: float = 1.0
    stress_min_value_ratio: float = 0.35

    use_slippage_guard: bool = True
    max_slippage_bps: float = 15.0
    slippage_window_trades: int = 20

    use_order_health_guard: bool = True
    order_health_fail_count: int = 5
    order_health_window_sec: int = 60
    order_health_cooldown_sec: int = 180


class Config:
    """프로그램 설정 상수"""

    # =========================================================================
    # REST API 설정
    # =========================================================================
    KIWOOM_LIVE_REST_API_BASE_URL = "https://api.kiwoom.com"
    KIWOOM_MOCK_REST_API_BASE_URL = "https://mockapi.kiwoom.com"
    KIWOOM_LIVE_WEBSOCKET_URL = "wss://api.kiwoom.com:10000/api/dostk/websocket"
    KIWOOM_MOCK_WEBSOCKET_URL = "wss://mockapi.kiwoom.com:10000/api/dostk/websocket"
    REST_API_BASE_URL = KIWOOM_LIVE_REST_API_BASE_URL
    WEBSOCKET_URL = KIWOOM_LIVE_WEBSOCKET_URL

    # 인증 설정
    DEFAULT_APP_KEY = ""
    DEFAULT_SECRET_KEY = ""
    TOKEN_CACHE_FILE = "kiwoom_token_cache.json"
    DEFAULT_ALLOW_PLAINTEXT_SECRET_FALLBACK = False

    # API 요청 제한
    API_RATE_LIMIT = 5
    API_REQUEST_TIMEOUT = 10
    API_MAX_RETRIES = 3
    API_RETRY_DELAY = 1

    # =========================================================================
    # 기본값
    # =========================================================================
    DEFAULT_CODES = "005930,000660,042700,005380"
    DEFAULT_BETTING_RATIO = 10.0
    DEFAULT_K_VALUE = 0.5
    DEFAULT_TS_START = 3.0
    DEFAULT_TS_STOP = 1.5
    DEFAULT_LOSS_CUT = 2.0

    # =========================================================================
    # RSI 설정
    # =========================================================================
    DEFAULT_RSI_PERIOD = 14
    DEFAULT_RSI_UPPER = 70
    DEFAULT_RSI_LOWER = 30
    DEFAULT_USE_RSI = True

    # =========================================================================
    # 스토캐스틱 RSI 설정 (v4.3 신규)
    # =========================================================================
    DEFAULT_STOCH_RSI_PERIOD = 14
    DEFAULT_STOCH_K_PERIOD = 3
    DEFAULT_STOCH_D_PERIOD = 3
    DEFAULT_STOCH_UPPER = 80
    DEFAULT_STOCH_LOWER = 20
    DEFAULT_USE_STOCH_RSI = False

    # =========================================================================
    # MACD 설정
    # =========================================================================
    DEFAULT_MACD_FAST = 12
    DEFAULT_MACD_SLOW = 26
    DEFAULT_MACD_SIGNAL = 9
    DEFAULT_USE_MACD = True

    # =========================================================================
    # 볼린저 밴드 설정
    # =========================================================================
    DEFAULT_BB_PERIOD = 20
    DEFAULT_BB_STD = 2.0
    DEFAULT_USE_BB = False

    # =========================================================================
    # ATR 설정
    # =========================================================================
    DEFAULT_ATR_PERIOD = 14
    DEFAULT_ATR_MULTIPLIER = 2.0
    DEFAULT_USE_ATR = False
    DEFAULT_USE_ATR_STOP = False  # ATR 손절 (v4.3 신규)

    # =========================================================================
    # DMI/ADX 설정
    # =========================================================================
    DEFAULT_DMI_PERIOD = 14
    DEFAULT_ADX_THRESHOLD = 25
    DEFAULT_USE_DMI = False

    # =========================================================================
    # 거래량 설정
    # =========================================================================
    DEFAULT_VOLUME_MULTIPLIER = 1.5
    DEFAULT_VOLUME_PERIOD = 20
    DEFAULT_USE_VOLUME = True

    # =========================================================================
    # 유동성/스프레드 필터 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_LIQUIDITY = False
    DEFAULT_MIN_AVG_VALUE = 1_000_000_000  # 10억 (20일 평균 거래대금)
    DEFAULT_USE_SPREAD = False
    DEFAULT_MAX_SPREAD_PCT = 0.5

    # =========================================================================
    # 리스크 관리
    # =========================================================================
    DEFAULT_MAX_DAILY_LOSS = 3.0
    DEFAULT_MAX_HOLDINGS = 5
    DEFAULT_USE_RISK_MGMT = True
    DEFAULT_DAILY_LOSS_BASIS = "total_equity"
    DAILY_LOSS_BASIS_OPTIONS = ["total_equity", "available_amount"]
    DEFAULT_SYNC_HISTORY_FLUSH_ON_EXIT = True

    # =========================================================================
    # 진입 점수 시스템 (v4.3 확장)
    # =========================================================================
    ENTRY_SCORE_THRESHOLD = 60
    USE_ENTRY_SCORING = False
    ENTRY_WEIGHTS = {
        "target_break": 20,
        "ma_filter": 15,
        "rsi_optimal": 20,
        "macd_golden": 20,
        "volume_confirm": 15,
        "bb_position": 10,
    }

    # =========================================================================
    # 실거래 보호 가드
    # =========================================================================
    LIVE_GUARD_ENABLED = True
    LIVE_GUARD_PHRASE = "실거래 시작"
    LIVE_GUARD_TIMEOUT_SEC = 15

    # =========================================================================
    # 단계별 익절 설정 (v4.3 확장)
    # =========================================================================
    PARTIAL_TAKE_PROFIT = [
        {"rate": 3.0, "sell_ratio": 30},
        {"rate": 5.0, "sell_ratio": 30},
        {"rate": 8.0, "sell_ratio": 20},
    ]
    DEFAULT_USE_PARTIAL_PROFIT = False

    # =========================================================================
    # 갭 분석 설정 (v4.3 신규)
    # =========================================================================
    GAP_THRESHOLD = 2.0  # 갭 판단 기준 (%)
    DEFAULT_USE_GAP = False

    # =========================================================================
    # MTF 분석 설정 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_MTF = False
    MTF_DAILY_PERIOD = 20
    MTF_MINUTE_PERIOD = 10

    # =========================================================================
    # 동적 포지션 사이징 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_DYNAMIC_SIZING = False
    DYNAMIC_SIZE_MIN_RATIO = 0.5  # 최소 축소율
    DYNAMIC_SIZE_MAX_RATIO = 1.5  # 최대 확대율

    # =========================================================================
    # 시장 분산 설정 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_MARKET_LIMIT = False
    DEFAULT_MARKET_LIMIT = 70  # 한 시장 최대 비중 (%)

    # =========================================================================
    # 섹터 제한 설정 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_SECTOR_LIMIT = False
    DEFAULT_SECTOR_LIMIT = 30  # 한 섹터 최대 비중 (%)

    # 섹터 코드 (참고용)
    SECTOR_CODES = {
        "음식료품": "001",
        "섬유의복": "002",
        "종이목재": "003",
        "화학": "004",
        "의약품": "005",
        "비금속광물": "006",
        "철강금속": "007",
        "기계": "008",
        "전기전자": "009",
        "의료정밀": "010",
        "운수장비": "011",
        "유통업": "012",
        "전기가스업": "013",
        "건설업": "014",
        "운수창고업": "015",
        "통신업": "016",
        "금융업": "017",
        "은행": "018",
        "증권": "019",
        "보험": "020",
        "서비스업": "021",
        "제조업": "022",
    }

    # =========================================================================
    # 이동평균 크로스오버 설정
    # =========================================================================
    DEFAULT_MA_SHORT = 5
    DEFAULT_MA_LONG = 20
    DEFAULT_USE_MA = False

    # =========================================================================
    # 시간대별 전략 설정
    # =========================================================================
    TIME_STRATEGY_AGGRESSIVE = {"start": "09:00", "end": "09:30", "k_mult": 1.4}
    TIME_STRATEGY_NORMAL = {"start": "09:30", "end": "14:30", "k_mult": 1.0}
    TIME_STRATEGY_CONSERVATIVE = {"start": "14:30", "end": "15:20", "k_mult": 0.6}
    DEFAULT_USE_TIME_STRATEGY = False

    # =========================================================================
    # 분할 주문 설정
    # =========================================================================
    DEFAULT_SPLIT_COUNT = 3
    DEFAULT_SPLIT_PERCENT = 0.5
    DEFAULT_USE_SPLIT = False

    # =========================================================================
    # 돌파 확인/쿨다운/시간청산 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_BREAKOUT_CONFIRM = False
    DEFAULT_BREAKOUT_TICKS = 3
    DEFAULT_USE_COOLDOWN = False
    DEFAULT_COOLDOWN_MINUTES = 10
    DEFAULT_USE_TIME_STOP = False
    DEFAULT_MAX_HOLD_MINUTES = 120

    # =========================================================================
    # ATR 포지션 사이징
    # =========================================================================
    DEFAULT_RISK_PERCENT = 1.0
    DEFAULT_USE_ATR_SIZING = False

    # =========================================================================
    # 급변동/VI/레짐/실행건전성 가드 (v4)
    # =========================================================================
    DEFAULT_USE_SHOCK_GUARD = True
    DEFAULT_SHOCK_1M_PCT = 1.5
    DEFAULT_SHOCK_5M_PCT = 2.8
    DEFAULT_SHOCK_COOLDOWN_MIN = 10

    DEFAULT_USE_VI_GUARD = True
    DEFAULT_VI_COOLDOWN_MIN = 7
    DEFAULT_VI_PROXY_1M_PCT = 4.0
    DEFAULT_VI_PROXY_SPREAD_PCT = 1.2

    DEFAULT_USE_REGIME_SIZING = True
    DEFAULT_REGIME_ELEVATED_ATR_PCT = 2.5
    DEFAULT_REGIME_EXTREME_ATR_PCT = 4.0
    DEFAULT_REGIME_SIZE_SCALE_ELEVATED = 0.7
    DEFAULT_REGIME_SIZE_SCALE_EXTREME = 0.4

    DEFAULT_USE_LIQUIDITY_STRESS_GUARD = True
    DEFAULT_STRESS_SPREAD_PCT = 1.0
    DEFAULT_STRESS_MIN_VALUE_RATIO = 0.35

    DEFAULT_USE_SLIPPAGE_GUARD = True
    DEFAULT_MAX_SLIPPAGE_BPS = 15.0
    DEFAULT_SLIPPAGE_WINDOW_TRADES = 20

    DEFAULT_USE_ORDER_HEALTH_GUARD = True
    DEFAULT_ORDER_HEALTH_FAIL_COUNT = 5
    DEFAULT_ORDER_HEALTH_WINDOW_SEC = 60
    DEFAULT_ORDER_HEALTH_COOLDOWN_SEC = 180

    # =========================================================================
    # 사운드 알림 설정 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_SOUND = False
    SOUND_USE_CUSTOM = False  # True: 커스텀 비프음, False: 시스템 사운드
    SOUND_EVENTS = {
        "buy": True,
        "sell": True,
        "profit": True,
        "loss": True,
        "error": True,
    }

    # =========================================================================
    # 다중 프로필 설정 (v4.3 신규)
    # =========================================================================
    PROFILES_DIR = "data"
    DEFAULT_PROFILE = None

    # =========================================================================
    # 테마 설정 (v4.3 신규)
    # =========================================================================
    DEFAULT_THEME = "dark"  # 'dark' or 'light'
    # Theme mode: 'auto' follows the OS (srtgo Theme.AUTO borrow),
    # 'dark'/'light' pin a theme. Saved alongside 'theme' with parity.
    DEFAULT_UI_THEME_MODE = "auto"
    UI_THEME_MODES = ("auto", "dark", "light")
    DEFAULT_UI_FONT_SCALE = 1.0  # Accessibility font scaling (WCAG 1.4.4)
    UI_FONT_SCALE_MIN = 0.85
    UI_FONT_SCALE_MAX = 1.5
    # Menu/content density: 'compact' (legacy metrics) or 'comfortable'
    # (roomier touch targets for HiDPI/high-scale displays).
    DEFAULT_UI_DENSITY = "compact"
    UI_DENSITIES = ("compact", "comfortable")

    # =========================================================================
    # 키보드 단축키 설정 (v4.3 신규)
    # =========================================================================
    SHORTCUTS = {
        "connect": "Ctrl+L",
        # Ctrl+S는 Windows 저장 키라 매매 시작에 쓰지 않는다
        "start_trading": "Ctrl+Shift+R",
        "save_settings": "Ctrl+S",
        "stop_trading": "Ctrl+Q",
        "emergency_stop": "Ctrl+Shift+X",
        "refresh": "F5",
        "export_csv": "Ctrl+E",
        "open_profile_manager": "Ctrl+P",
        "open_presets": "Ctrl+Shift+P",
        "toggle_theme": "Ctrl+T",
        "show_help": "F1",
        "search_stock": "Ctrl+F",
        "manual_order": "Ctrl+O",
        "ui_zoom_in": "Ctrl+=",
        "ui_zoom_out": "Ctrl+-",
    }

    # =========================================================================
    # 예약 매매 설정 (v4.3 신규)
    # =========================================================================
    DEFAULT_USE_SCHEDULE = False
    DEFAULT_SCHEDULE_START = "09:00"
    DEFAULT_SCHEDULE_END = "15:19"

    # =========================================================================
    # 시스템 설정 (v4.4 신규)
    # =========================================================================
    DEFAULT_AUTO_START = False
    DEFAULT_MINIMIZE_TO_TRAY = True

    # =========================================================================
    # 텔레그램 설정
    # =========================================================================
    DEFAULT_TELEGRAM_BOT_TOKEN = ""
    DEFAULT_TELEGRAM_CHAT_ID = ""
    DEFAULT_USE_TELEGRAM = False

    # =========================================================================
    # 시간 설정
    # =========================================================================
    MARKET_CLOSE_HOUR = 15
    MARKET_CLOSE_MINUTE = 19
    NO_ENTRY_HOUR = 15

    # =========================================================================
    # 파일 경로
    # =========================================================================
    BASE_DIR = str(_BASE_PATH)
    DATA_DIR = str(_BASE_PATH / "data")
    SETTINGS_FILE = str(_BASE_PATH / "kiwoom_settings.json")
    PRESETS_FILE = str(_BASE_PATH / "kiwoom_presets.json")
    TRADE_HISTORY_FILE = str(_BASE_PATH / "kiwoom_trade_history.json")
    LOG_DIR = str(_BASE_PATH / "logs")

    # =========================================================================
    # 메모리 관리
    # =========================================================================
    MAX_LOG_LINES = 500
    MAX_PRICE_HISTORY = 100
    UI_REFRESH_INTERVAL_MS = 100
    DECISION_CACHE_MS = 100
    POSITION_SYNC_DEBOUNCE_MS = 200
    POSITION_SYNC_MAX_RETRIES = 5
    POSITION_SYNC_BACKOFF_MAX_MS = 5000
    # 활성 pending이 있으면서 포지션 동기화가 연속으로 "성공-빈"일 때
    # 미체결 조회(ka10075)로 주문 실재를 재확인하는 임계 횟수 (ISSUE-001)
    PENDING_RECONCILE_EMPTY_SYNCS = 3
    LOG_DEDUP_SEC = 30
    TABLE_BATCH_LIMIT = 200
    ORDER_REJECT_COOLDOWN_SEC = 10
    # 지정가 미체결 자동취소 타임아웃(초). 0이면 비활성(기본값).
    STALE_LIMIT_ORDER_CANCEL_SEC = 0
    EXTERNAL_FLOW_REFRESH_SEC = 10
    EXTERNAL_FLOW_STALE_SEC = 30
    EXTERNAL_FLOW_ON_DEMAND_DEBOUNCE_SEC = 5
    MARKET_INTEL_REFRESH_SEC = 60
    MARKET_INTEL_MACRO_REFRESH_SEC = 300
    MARKET_INTEL_STALE_SEC = 180
    MARKET_INTEL_ALERT_DEDUP_SEC = 600
    MARKET_INTEL_BRIEFING_TIME = "08:50"
    MARKET_INTELLIGENCE_EVENTS_FILE = str(
        _BASE_PATH / "data" / "market_intelligence_events.jsonl"
    )
    MARKET_INTELLIGENCE_DECISION_AUDIT_FILE = str(
        _BASE_PATH / "data" / "decision_audit.jsonl"
    )
    ORDER_LIFECYCLE_EVENTS_FILE = str(
        _BASE_PATH / "data" / "order_lifecycle_events.jsonl"
    )

    # =========================================================================
    # 기본 프리셋 정의
    # =========================================================================
    DEFAULT_PRESETS = {
        "aggressive": {
            "name": "공격적",
            "description": "높은 수익을 추구하지만 리스크도 높음",
            "k": 0.6,
            "ts_start": 2.0,
            "ts_stop": 1.0,
            "loss": 3.0,
            "betting": 15.0,
            "rsi_upper": 75,
            "max_holdings": 7,
        },
        "normal": {
            "name": "표준",
            "description": "균형 잡힌 수익과 리스크 관리",
            "k": 0.5,
            "ts_start": 3.0,
            "ts_stop": 1.5,
            "loss": 2.0,
            "betting": 10.0,
            "rsi_upper": 70,
            "max_holdings": 5,
        },
        "conservative": {
            "name": "보수적",
            "description": "안정적인 수익, 낮은 리스크",
            "k": 0.4,
            "ts_start": 4.0,
            "ts_stop": 2.0,
            "loss": 1.5,
            "betting": 5.0,
            "rsi_upper": 65,
            "max_holdings": 3,
        },
        "scalping": {
            "name": "스캘핑",
            "description": "빠른 진입/청산, 소량 다회전",
            "k": 0.3,
            "ts_start": 1.5,
            "ts_stop": 0.8,
            "loss": 1.0,
            "betting": 5.0,
            "rsi_upper": 65,
            "max_holdings": 3,
        },
    }

    # =========================================================================
    # 툴팁 설명
    # =========================================================================
    TOOLTIPS = {
        "codes": "감시할 종목 코드를 콤마(,)로 구분하여 입력합니다.\n예: 005930,000660,042700",
        "betting": "총 예수금 대비 종목당 투자 비율입니다.\n권장: 5% ~ 20%",
        "k_value": "변동성 돌파 전략의 K 계수\n목표가 = 시가 + (전일 변동폭 × K값)\n권장: 0.3 ~ 0.5",
        "ts_start": "트레일링 스톱 발동 수익률\n권장: 3% ~ 10%",
        "ts_stop": "고점 대비 하락 허용폭\n권장: 1% ~ 3%",
        "loss_cut": "절대 손절 기준\n권장: 2% ~ 5%",
        "rsi": "과매수 판단 기준 RSI\n권장: 65 ~ 75",
        "max_holdings": "동시 보유 가능 최대 종목 수\n권장: 3 ~ 7개",
        "stoch_rsi": "스토캐스틱 RSI - RSI의 스토캐스틱\n과매수/과매도를 더 민감하게 감지",
        "mtf": "다중 시간프레임 - 일봉과 분봉 추세 일치시 진입",
        "gap": "갭 분석 - 갭 상승/하락에 따라 K값 조정",
        "dynamic_sizing": "동적 사이징 - 연속 손실시 투자금 축소",
        "atr_stop": "ATR 손절 - 변동성 기반 동적 손절선",
        "liquidity": "유동성 필터 - 20일 평균 거래대금 기준",
        "spread": "스프레드 필터 - 호가 스프레드가 낮을 때만 진입",
        "breakout_confirm": "돌파 확인 - 목표가 돌파 후 N틱 유지 시 진입",
        "cooldown": "쿨다운 - 매도 후 일정 시간 재진입 제한",
        "time_stop": "시간 청산 - 보유 시간이 기준을 넘으면 청산",
        "shock_guard": "시장 급등/급락 쇼크 감지 시 신규 진입 차단",
        "vi_guard": "VI/거래정지 추정 구간에서 신규 진입 차단",
        "regime_sizing": "변동성 레짐에 따라 포지션 크기 자동 축소",
        "liquidity_stress": "스프레드/거래대금 스트레스 구간 진입 차단",
        "slippage_guard": "최근 체결 슬리피지가 높을 때 신규 진입 차단",
        "order_health_guard": "주문 실패 급증 시 세션 단위 신규 진입 차단",
    }

    # =========================================================================
    # 도움말 콘텐츠
    # =========================================================================
    HELP_CONTENT = {
        "quick_start": """
## 빠른 시작 가이드

### 1단계: API/알림 설정
1. 키움증권 REST API 신청
2. [API/알림] 탭에서 앱 키 / 시크릿 키 입력
3. 상단의 [API 연결] 버튼 클릭

### 2단계: 종목 선택
- [핵심 설정]에서 종목 코드를 콤마로 구분하여 입력
- 또는 조건검색 결과 적용
- 즐겨찾기 저장/불러오기 활용

### 3단계: 핵심 수치 확인
- 초보자는 한 종목 투자 비중을 작게 시작
- 목표가 민감도(K), 이익 보호 시작, 추적 손절 폭, 최대 손절률만 먼저 확인
- 세부 조건은 [상세 설정]에서 천천히 조정

### 4단계: 매매 시작
상단의 [자동매매 시작] 버튼 클릭

### ⌨ 단축키
- Ctrl+Shift+R: 매매 시작
- Ctrl+S: 설정 저장
- Ctrl+Q: 매매 중지
- Ctrl+Shift+X: 긴급 청산
- Ctrl+P: 프로필 관리
- Ctrl+Shift+P: 프리셋 관리
- F5: 새로고침
        """,
        "strategy": """
## 전략 설명

### 기본 전략: 변동성 돌파
- 목표가 = 시가 + (전일 변동폭 × K값)
- 현재가가 목표가 돌파 시 매수

### 어디서 조정하나요?
- 핵심 수치: [핵심 설정]
- 세부 진입/청산 조건: [상세 설정]
- 뉴스/공시/AI: [인텔리전스 설정]

### 보조 지표
- **RSI (14)**: 과매수(70+) 시 진입 보류
- **MACD**: 골든크로스 확인
- **볼린저밴드**: 하단 이탈 시 진입
- **스토캐스틱 RSI**: 더 민감한 과매수/과매도 감지

### 리스크 관리
- **트레일링 스톱**: 고점 추적 청산
- **ATR 손절**: 변동성 기반 동적 손절
- **동적 사이징**: 연속손실 시 투자금 축소
- **섹터 분산**: 동일 업종 과집중 방지

### 진입 점수 시스템
여러 지표를 종합하여 점수화 (60점 이상 진입)
        """,
        "faq": """
## 자주 묻는 질문

**Q: 15시 이후에도 매수가 되나요?**
A: 아니요, 15시 이후에는 신규 매수가 중지됩니다.

**Q: 손실이 발생하면 어떻게 되나요?**
A: 설정된 손절률 또는 ATR 손절에 따라 자동으로 매도됩니다.

**Q: 긴급 청산은 어떻게 하나요?**
A: 긴급청산 버튼 또는 Ctrl+Shift+X 단축키

**Q: 프로필은 어떻게 저장하나요?**
A: 도구 메뉴 > 프로필 관리에서 저장/불러오기

**Q: 뉴스/공시 설정은 어디서 하나요?**
A: 메인 탭의 [인텔리전스 설정]에서 조정합니다.

**Q: 테마 변경은 어떻게 하나요?**
A: 보기 메뉴 > 테마 전환 또는 Ctrl+T
        """,
    }

    SETTINGS_SCHEMA_VERSION = 7
    # =========================================================================
    # 전략팩/백테스트/실행 정책 (v5.0)
    # =========================================================================
    DEFAULT_STRATEGY_PACK = {
        "primary_strategy": "volatility_breakout",
        "entry_filters": ["rsi", "volume", "macd"],
        "exit_overlays": ["trailing_stop", "atr_stop"],
        "risk_overlays": [
            "max_holdings",
            "daily_loss_limit",
            "news_risk_guard",
            "disclosure_event_guard",
            "macro_regime_guard",
            "intel_fresh_guard",
        ],
    }
    DEFAULT_STRATEGY_PARAMS: Dict[str, Any] = {}
    DEFAULT_PORTFOLIO_MODE = "single_strategy"
    DEFAULT_SHORT_ENABLED = False
    DEFAULT_ASSET_SCOPE = "kr_stock_live"
    DEFAULT_BACKTEST_CONFIG = {
        "timeframe": "1d",
        "lookback_days": 365,
        "commission_bps": 5.0,
        "slippage_bps": 3.0,
    }
    FEATURE_FLAGS = {
        "use_modular_strategy_pack": True,
        "enable_backtest": True,
        "enable_external_data": True,
    }
    DEFAULT_MARKET_INTELLIGENCE_CONFIG = _default_market_intelligence_config()
    DEFAULT_MARKET_INTEL_STATE = _default_market_intel_state()
    MARKET_INTELLIGENCE_HIGH_RISK_KEYWORDS = {
        "유상증자",
        "전환사채",
        "cb",
        "bw",
        "신주인수권부사채",
        "감사의견",
        "거래정지",
        "횡령",
        "배임",
        "실적정정",
    }
    MARKET_INTELLIGENCE_POSITIVE_KEYWORDS = {
        "수주",
        "계약",
        "실적 개선",
        "가이던스 상향",
        "자사주",
        "배당 확대",
        "신제품",
        "파트너십",
    }
    MARKET_INTELLIGENCE_NEGATIVE_KEYWORDS = {
        "유상증자",
        "전환사채",
        "bw",
        "신주인수권부사채",
        "실적 하향",
        "감사의견",
        "거래정지",
        "소송",
        "횡령",
        "배임",
        "리콜",
    }
    MARKET_INTELLIGENCE_EVENT_KEYWORDS: Dict[str, Set[str]] = {
        "funding": {"유상증자", "전환사채", "cb", "bw", "신주인수권부사채"},
        "governance": {"감사의견", "횡령", "배임", "소송"},
        "earnings": {"실적", "가이던스", "실적정정", "실적 하향", "실적 개선"},
        "contract": {"수주", "계약", "파트너십"},
        "halt": {"거래정지", "매매거래정지", "정지"},
        "correction": {"정정", "정정공시", "실적정정"},
    }
    DEFAULT_EXECUTION_POLICY = "market"
    DEFAULT_EXECUTION_MODE = "signal_only"
    EXECUTION_MODES = {"signal_only", "live"}
    STRATEGY_CAPABILITIES: Dict[str, Dict[str, bool]] = {
        "volatility_breakout": {
            "live_supported": True,
            "requires_external_data": False,
        },
        "time_series_momentum": {
            "live_supported": True,
            "requires_external_data": False,
        },
        "cross_sectional_momentum": {
            "live_supported": False,
            "requires_external_data": False,
        },
        "ma_channel_trend": {"live_supported": True, "requires_external_data": False},
        "orb_donchian_breakout": {
            "live_supported": True,
            "requires_external_data": False,
        },
        "pairs_trading_cointegration": {
            "live_supported": False,
            "requires_external_data": False,
        },
        "stat_arb_residual": {"live_supported": False, "requires_external_data": False},
        "rsi_bollinger_reversion": {
            "live_supported": True,
            "requires_external_data": False,
        },
        "dmi_trend_strength": {"live_supported": True, "requires_external_data": False},
        "ff5_factor_ls": {"live_supported": False, "requires_external_data": False},
        "quality_value_lowvol": {
            "live_supported": False,
            "requires_external_data": False,
        },
        "investor_program_flow": {
            "live_supported": True,
            "requires_external_data": True,
        },
        "volatility_targeting_overlay": {
            "live_supported": False,
            "requires_external_data": False,
        },
        "risk_parity_portfolio": {
            "live_supported": False,
            "requires_external_data": False,
        },
        "execution_algo_twap_vwap_pov": {
            "live_supported": False,
            "requires_external_data": False,
        },
        "market_making_spread": {
            "live_supported": False,
            "requires_external_data": False,
        },
    }
    AUTOTRADING_UNSUPPORTED_STRATEGIES: Set[str] = {
        "pairs_trading_cointegration",
        "stat_arb_residual",
        "ff5_factor_ls",
    }
