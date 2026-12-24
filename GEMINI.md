# Kiwoom Pro Algo-Trader - Gemini AI 가이드

> 키움증권 REST API 기반 자동매매 프로그램 (v4.5)
>
> **최종 업데이트**: 2026-12-24

---

## 빠른 이해

이 프로젝트는 현재 **엔트리 래퍼 + 앱 패키지 분할 구조**입니다.

- 실행 진입점: `키움증권 자동매매.py`
- 실구현 클래스: `app/core/window.py`의 `KiwoomProTrader`
- 기능 모듈: `app/features/*`
- 호환 모듈: `app/main_window.py`, `app/mixins/*.py`, `config.py`, `strategy_manager.py`
- 전략 오케스트레이션: `strategies/manager.py`
- 전략 세부 책임: `strategies/manager_mixins/*.py`
- 다이얼로그 구현: `dialogs/*.py`
- 다이얼로그 호환 import: `ui_dialogs.py`
- 타입 보조: `app/mixins/_typing.py`의 `TraderMixinBase`
- 설정 구현: `app/configuration/base.py`
- 공용 지원: `app/support/widgets.py`, `app/support/worker.py`
- 주문 라우팅 지원: `app/support/execution_policy.py`
- 백테스트 UI 실행 adapter: `app/support/backtest_runner.py`
- API 모드 라우팅: `api/endpoints.py`
- UI 텍스트/콤보 표시값 헬퍼: `app/support/ui_text.py`
- 실행 모드: 기본 `signal_only`, 실주문은 `live`
- 주문/신호 감사 로그: `data/order_lifecycle_events.jsonl`

---

## 코드베이스 맵

```text
app/core/window.py
  - __init__
  - _connect_config_signals
  - signals: sig_log, sig_execution, sig_order_execution, sig_update_table

app/features/ui_build/
  - UI shell, 백테스트 UI, 설정/시장/데이터 탭 구성

app/mixins/market_data_tabs.py
  - 차트/호가/조건검색/순위조회

app/mixins/system_shell.py
  - 로깅, 메뉴, 트레이, 단축키, 종료

app/mixins/api_account.py
  - API 연결, 계좌 갱신, 실거래 확인 가드

app/features/trading_session/
  - 시작/중지, 유니버스 초기화, 긴급청산, 취소 우선 종료 정리

app/features/order_sync/
  - 주문 상태 추적, 체결 동기화

app/features/execution/
  - 매수/매도 실행 및 콜백

app/features/market_intelligence/
  - 뉴스/공시/검색트렌드/매크로 수집, 브리핑, 경보, 인텔리전스 탭

app/features/persistence/
  - 거래내역, 통계, 설정 저장/복원

app/features/diagnostics/
  - 시스템 진단 테이블과 상세 패널

app/features/dialogs/
  - 수동주문/즐겨찾기/프리셋·프로필·예약/설정스냅샷 (SRP 4분할)

app/mixins/dialogs_profiles.py
  - 위 4종 믹스인 composite facade (import·patch seam 호환)

app/mixins/_typing.py
  - pyright용 type-only Qt mixin 베이스

app/configuration/base.py
  - Config / TradingConfig canonical 구현

strategies/manager.py
  - StrategyManager canonical 조립/orchestration

strategies/manager_mixins/
  - _typing / evaluation / indicators / market_intelligence / portfolio_risk / signal_filters

app/support/backtest_runner.py
  - CSV/JSONL 입력을 이벤트 드리븐 백테스트 엔진으로 연결

dialogs/
  - 프리셋 / 도움말 / 종목검색 / 수동주문 / 프로필 / 예약 다이얼로그 구현

ui_dialogs.py
  - dialogs 패키지 호환 re-export
```

---

## 핵심 도메인 포인트

1. 실거래 안전장치
- `start_trading()`에서 실전 모드 시 확인 문구/타임아웃 가드 적용
- 관련 상수: `Config.LIVE_GUARD_*`
- 거래 시작 전 preflight 로그로 실행 모드, API 모드, 계좌, WebSocket, 인텔리전스 strict, 미체결 조회 지원 여부를 확인
- `execution_mode="signal_only"`에서는 자동/수동/분할 주문이 브로커 주문 API를 호출하지 않고 감사 로그만 기록

2. 전략 데이터 정합성
- `universe`에 `prev_high`, `prev_low`, `daily_prices`, `minute_prices` 유지
- 목표가는 전일 변동폭 기반

3. 진입점수 설정화
- 하드코딩 상수 대신 `TradingConfig.use_entry_scoring`, `TradingConfig.entry_score_threshold` 사용

4. 주문 안전성
- 실행 이벤트는 `is_running` 상태 가드 하에서만 신규 주문 검토
- `stop_trading()`은 bounded cleanup worker로 활성 주문 취소 요청을 먼저 보내고, 실패/미확인 주문은 `sync_failed`로 남겨 예약 현금을 보존
- 정상 취소는 주문 건강도 degrade로 기록하지 않고, 거부/실패만 health failure로 기록
- 유니버스 밖 수동 매수는 기본 차단, 유니버스 밖 수동 매도는 `external_positions` 가능수량 검증 후 허용

---

## 개발 시 권장 절차

1. 기능 수정 위치 확인
- UI면 `ui_build.py`
- 주문/체결이면 `execution_engine.py`, `order_sync.py`
- 설정/영속성은 `persistence_settings.py`

2. 변경 후 최소 검증

```bash
pyright .
python -c "import py_compile, pathlib; py_compile.compile('키움증권 자동매매.py', doraise=True); [py_compile.compile(str(p), doraise=True) for p in pathlib.Path('app').rglob('*.py')]"
python tools/refactor_verify.py
python -m pytest -q tests/unit
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py tests/unit
```

3. 설정 키 변경 시
- `_save_settings`
- `_load_settings`
- `_get_current_settings`
- `_apply_settings`
동시에 반영

---

## 실행/빌드

```bash
# 개발 실행
python "키움증권 자동매매.py"

# 빌드
pyinstaller --clean KiwoomTrader.spec
```

출력(ONEFILE):
- `dist/KiwoomTrader_v4.5.exe`

---

## 설정 파일

| 파일 | 용도 |
|------|------|
| `kiwoom_settings.json` | 사용자 설정 저장 |
| `kiwoom_presets.json` | 프리셋 저장(필요 시 생성) |
| `kiwoom_token_cache_live.json` | 실전 인증 토큰 캐시 |
| `kiwoom_token_cache_mock.json` | 모의 인증 토큰 캐시 |
| `data/*.json` | 프로필 데이터 |
| `data/market_intelligence_events.jsonl` | 시장 인텔리전스 이벤트 로그 |
| `data/decision_audit.jsonl` | 시장 인텔리전스 결정 감사 로그 |
| `data/order_lifecycle_events.jsonl` | 주문 생명주기 및 신호 전용 주문 감사 로그 |
| `data/dart_corp_codes.json` | OpenDART 종목코드 캐시 |

---

## 2026-12-24 UI/UX 전면 점검·개선 (v4.6.0)

- 손익 색: 상승·수익·매수=빨강, 하락·손실·매도=파랑 (`app/support/theme.py` `up`/`down`). 초록·노랑은 시스템 상태 전용
- 실거래 판정은 `app/support/session_mode.py` `is_mock_session()`만 사용
- 표는 `app/support/components/tables.py` `setup_table`/`set_cell`, 차트·호가는 `market_view.py`, 주문 티켓은 `ui_build/order_ticket.py`
- 미체결 조회·개별 취소는 `ui_build/open_orders.py` (`fetch_open_orders()`는 조회 실패 시 None)
- 단축키: 매매 시작 `Ctrl+Shift+R`, 설정 저장 `Ctrl+S`
- 빌드한 exe의 런타임 파일 위치는 `%LOCALAPPDATA%\KiwoomTrader` (`Config.BASE_DIR`)
- 상세: `docs/UI_UX_AUDIT_AND_PLAN.md`
- 검증: 단위 테스트 419 passed, `pyright .` 0 errors, `ruff check`, `refactor_verify` 통과

---

## 2026-10-08 상세 패널 스크롤 보존 및 주기적 갱신 안정화 (#5)

1. 상세 패널 스크롤 초기화 방지
- UI 플러시 타이머(`UI_REFRESH_INTERVAL_MS = 100`)에 의한 주기적 갱신 시 `QPlainTextEdit.setPlainText()`가 스크롤 위치를 0으로 강제 초기화하던 현상 해결.
- `app/support/widgets.py`의 `update_plain_text_panel(panel, new_text, preserve_scroll=True)` 도입: 내용 동일 시 no-op 차단, 내용 변경 시 `verticalScrollBar.value()` 보존 및 복원.
- 종목 변경 시(`code_changed=True`)에는 새 종목 정보이므로 상단(0)부터 자연스럽게 표시.

2. 진단/인텔리전스 패널 렌더링 최적화
- `DiagnosticsMixin`: 1회 렌더링당 기본 정보와 드릴다운 정보로 2회 연속 `setPlainText`를 호출하던 비효율을 1회 통합 텍스트 구성 및 `update_plain_text_panel` 호출로 일원화.
- `MarketIntelViewsMixin`: 행 선택 추적 안전성 보강 및 상세/리플레이 패널 전반에 스크롤 보존 갱신 적용.

3. 검증 기준
- `tests/unit/test_detail_panel_scroll_preserve.py` 신규 단위 테스트 7개 추가.
- 전체 386개 단위 테스트 통과, `pyright .` 0 errors, `refactor_verify.py` 전체 일치 통과.

---

## 2026-05-17 실행 안전장치/패키징/문서 동기화


1. 실행 모드
- 기본값은 `signal_only`입니다.
- 자동매매, 수동 주문, 분할 주문 모두 이 모드에서는 REST 주문 API를 호출하지 않습니다.
- 주문 payload, 전략명, 종목, 수량, 가격, 사유는 `data/order_lifecycle_events.jsonl`에 기록됩니다.
- 실제 주문은 상세 설정에서 `live`로 전환하고 기존 실거래 보호 확인을 통과해야 합니다.

2. 시장 인텔리전스
- freshness/source 누락, stale, refreshing, error는 기본 경고 허용입니다.
- `market_intelligence.source_policy.strict_entry_guard=true`이면 해당 상태를 신규 진입 차단으로 처리합니다.
- `block_entry`, 고위험 DART, `force_exit` 정책은 strict 여부와 무관하게 유지됩니다.

3. WebSocket/REST/저장
- WebSocket callback은 Qt main-thread dispatcher signal을 경유합니다.
- REST 숫자 파싱은 빈 문자열, 콤마 숫자, 부호, 누락 필드를 안전하게 처리합니다.
- 거래 내역 저장과 설정 파일 저장은 모두 atomic write(`tmp` → `os.replace`)이며 실패 시 Worker error로 전파됩니다.
- 미체결 주문 조회는 `ka10075` 기반 `get_open_orders()` adapter로 구현되어 `supported`로 동작합니다. 파싱 실패 시 빈 리스트로 안전하게 처리합니다.
- 모든 REST 요청 헤더에 `api-id`, `cont-yn`을 자동 주입하고 국내주식 주문 엔드포인트 `/api/dostk/ordr` 및 표준 TR 코드(`kt10000`~`kt10003`, `ka10075`)를 사용합니다.
- 순위는 `ka10030`/`ka10027` (`/api/dostk/rkinfo`), 기관/프로그램은 `ka10045`/`ka90013` (`/api/dostk/mrkcond`), 업종현재가는 `ka20001` (`/api/dostk/sect`)를 사용합니다.
- 조건검색은 REST가 아니라 WebSocket `CNSRLST`(ka10171)/`CNSRREQ`(ka10172)입니다. 장시작시간 REST TR은 없습니다.

4. 보안/의존성/패키징
- keyring 실패 시 평문 secret fallback은 opt-in입니다(모의투자 포함). `allow_plaintext_secret_fallback=True`일 때만 평문 저장을 허용한다.
- `requirements.txt`는 런타임, `requirements-dev.txt`는 개발/검증 의존성입니다.
- `KiwoomTrader.spec`는 `icon.png`를 앱 아이콘으로 연결하고, 런타임 JSON/JSONL 산출물은 번들하지 않습니다.

5. 최신 검증 기준
```bash
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py "키움증권 자동매매.py"
python -m pytest tests\unit --override-ini addopts= --tb=short
python -m pyright .
python tools\refactor_verify.py
```
- 현재 기준 `tests/unit` 전체 191개 테스트 통과
- 문법 컴파일 검증 통과
- `pyright .` 0 errors
- refactor verification 통과

---

## 2026-04-29 실행 안전장치/백테스트 UI/패키징 동기화

1. 시장 인텔리전스 가드
- 기본 `risk_overlays`에 뉴스/공시/매크로/신선도 가드가 포함됩니다.
- 현재 기본 정책은 상단 2026-05-17 섹션처럼 freshness/source 이슈를 경고 허용으로 완화하고, strict entry guard에서만 fail-closed를 사용합니다.

2. API/토큰 모드 분리
- `api/endpoints.py`가 live/mock REST/WebSocket URL과 token cache suffix를 단일 기준으로 제공합니다.
- REST/WS 클라이언트는 auth에서 선택된 endpoint를 기본 사용하고 테스트 override를 허용합니다.

3. 주문/수동주문
- `stop_trading()`은 취소 성공/상태 확인된 주문만 로컬 pending과 reserved cash에서 정리합니다.
- 취소 실패 또는 미확인 주문은 `sync_failed`로 남깁니다.
- 유니버스 밖 수동 매수는 차단하고, 유니버스 밖 수동 매도는 `external_positions` 보유 수량 검증을 통과해야 합니다.

4. 백테스트 UI
- 상세 설정의 백테스트 영역은 CSV bar 파일과 선택 JSONL 인텔리전스 이벤트 파일을 Worker로 실행합니다.
- 결과 표시는 `BacktestResult.metrics`, `trades`, `equity_curve` 범위로 제한됩니다.

5. 최신 검증 기준
```bash
python -m pytest -q tests/unit
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py tests/unit
pyright .
```
- 현재 기준 `tests/unit` 전체 172개 테스트 통과
- 문법 컴파일 검증 통과
- `pyright .` 0 errors

---

## 2026-04-12 API 모드/외부보유/종료 정합성

1. API 모드 라우팅
- `api/endpoints.py`가 live/mock REST/WebSocket 엔드포인트와 토큰 캐시 파일을 분리합니다.
- `KiwoomAuth`, `KiwoomRESTClient`, `KiwoomWebSocketClient`는 이 라우팅 결과를 공유합니다.

2. 외부 보유/수동 매도
- 유니버스 외 계좌 보유는 `external_positions`에 읽기 전용 상태로 추적됩니다.
- 진단 표, 상세 패널, 수동 매도 가능수량 검증은 `universe`와 `external_positions`를 함께 참조합니다.
- 시간청산/긴급청산도 현재는 외부 보유 종목을 포함해 대상을 수집합니다.

3. 종료/재연결 정리
- `stop_trading()`와 긴급청산은 활성 주문 취소를 먼저 시도하고 성공/상태 확인된 pending/manual pending/reserved cash만 정리합니다.
- API 재연결/연결 해제 시 Telegram notifier는 `_stop_telegram_notifier()`로 중지 후 교체됩니다.
- `KiwoomTrader.spec`는 `api.endpoints`와 `app.support.backtest_runner` explicit hiddenimport를 포함합니다.

---

## 2026-03-25 문서/리플레이/운영 가이드 동기화

1. 현재 canonical 설정 스키마는 `settings_version = 7` 입니다.
2. `TradingConfig.market_intelligence`는 `source_policy`, `soft_scale`, `position_defense`, `portfolio_budget`, `candidate_universe`, `replay`를 포함합니다.
3. 메인 UI는 `🎯 핵심 설정`, `🛠 상세 설정`, `🧠 인텔리전스 설정`, `🧠 인텔리전스 현황`, `📼 인텔리전스 리플레이`, `🔐 API/알림` 구조이며, 감사 로그는 `data/decision_audit.jsonl`에 기록됩니다.
4. 운영 문서:
   - `REAL_API_PREPARATION_GUIDE.md`
   - `PROJECT_STRUCTURE_ANALYSIS.md`
5. 최신 검증 결과는 상단 `2026-04-29 실행 안전장치/백테스트 UI/패키징 동기화` 섹션을 기준으로 확인합니다.

6. 구현 정합성 메모
- `분할 매수`는 현재 `use_split=True` + `execution_policy=limit` 조건에서 실제 child 지정가 주문까지 연결됩니다.
- 전략팩의 SHORT 방향 전략(`pairs_trading_cointegration`, `stat_arb_residual`, `ff5_factor_ls`)은 현재 실주문이 아니라 백테스트/시뮬레이션 범위로 취급해야 합니다.
- 문서 정합성 점검 시 `QApplication + KiwoomProTrader()` 오프스크린 UI 생성 스모크 테스트와 백테스트 runner 단위 테스트를 함께 보는 편이 안전합니다.

---

## 2026-04-08 주문/예약/구조 동기화

1. `start_trading(from_schedule=False) -> bool` 로 예약 시작 상태머신을 정리했습니다.
2. 수동 주문은 실계좌에서 주문마다 `_confirm_live_trading_guard()` 를 다시 통과하고, 6자리 숫자 코드/지정가 1원 이상/매도 가능수량 검증을 강제합니다.
3. `strategies/manager.py` 는 현재 orchestration 레이어이고 실제 전략 구현 책임은 `strategies/manager_mixins/` 로 분리되었습니다. 루트 `strategy_manager.py` 는 호환 facade입니다.
4. `ui_dialogs.py` 는 호환 re-export 레이어이고 실제 다이얼로그는 `dialogs/` 패키지에 있습니다.
5. `KiwoomTrader.spec` 는 `api.endpoints`, `dialogs`, `strategies` 하위 모듈을 explicit import + `collect_submodules(...)` 로 함께 수집합니다.
6. 최신 검증 기준:
   - `python -m pytest -q tests/unit`
   - `python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py tests/unit`
7. 당시 작업 기준 `tests/unit` 전체 120개 테스트 통과, 문법 컴파일 검증 통과입니다.

---

## 2026-03-24 시장 인텔리전스 동기화

1. 현재 canonical 설정 스키마는 `settings_version = 7` 입니다.
2. `TradingConfig.market_intelligence`와 `universe[code]["market_intel"]`가 현재 시장 인텔리전스 상태의 기준 필드입니다.
3. 신규 provider:
   - `data/providers/news_provider.py`
   - `data/providers/naver_trend_provider.py`
   - `data/providers/ai_provider.py`
4. 전략/전략팩/백테스트는 다음 guard/filter를 공유합니다.
   - `news_risk_guard`
   - `disclosure_event_guard`
   - `macro_regime_guard`
   - `theme_heat_filter`
   - `intel_fresh_guard`
5. 패키징은 `KiwoomTrader.spec`의 explicit hiddenimports + `collect_submodules('app')`, `collect_submodules('data.providers')`로 동기화됩니다.
6. 이벤트 로그는 `data/market_intelligence_events.jsonl`, 감사 로그는 `data/decision_audit.jsonl`를 사용합니다.
7. 최신 검증 결과는 상단 `2026-03-25 문서/리플레이/운영 가이드 동기화` 섹션을 기준으로 확인합니다.

---

## 주의사항

1. `키움증권 자동매매.py`에 비즈니스 로직을 다시 붙이지 않습니다.
2. 믹스인 간 책임을 넘나드는 수정은 최소화합니다.
3. 메서드/시그널/설정키 누락 여부는 `tools/refactor_verify.py`로 확인합니다.
4. 새 믹스인은 `TraderMixinBase` 상속 패턴을 유지해 런타임 MRO와 pyright 정합성을 함께 보장합니다.
5. 실거래 가드 및 주문 중복 방지 로직은 유지합니다.

---

## 2026-03-09 정적 분석/문서 동기화

1. 정적 분석 기준
- 루트 `pyrightconfig.json`을 추적하며 `pythonVersion = 3.10` 기준으로 repo 전체를 검사합니다.
- cache 디렉터리만 제외하고 테스트/도구 폴더도 포함합니다.

2. 동적 믹스인 타입 안정화
- `app/mixins/_typing.py`의 `TraderMixinBase`로 동적 UI 속성과 `QMainWindow` 성격을 type-check 단계에서만 부여합니다.
- 런타임 동작을 바꾸지 않고 pyright 오류를 줄이는 것이 목적입니다.

3. 최신 검증 결과
```bash
pyright .
python -m pytest -q tests/unit
```
- 결과: `0 errors, 0 warnings` (2026-03-09 당시 환경)
- 결과: `83 passed` (2026-03-09)

4. 패키징/무시 규칙 동기화
- `KiwoomTrader.spec` hiddenimports에 `app.mixins._typing`이 포함됩니다.
- `.gitignore`는 `pyrightconfig.json`을 예외로 유지합니다.
- 현재 워크스페이스에서 `pyright .`를 다시 실행하려면 `PySide6`, `requests`, `websockets`, `urllib3`, `keyring` 로컬 의존성이 필요합니다.

---

## 2026-02-18 추가 업데이트

### 1) 구조 동기화 포인트
- `app/support/execution_policy.py`가 주문 실행 정책(`market`/`limit`) 라우팅을 담당합니다.
- 전략/연구 확장 경로가 실제 패키지로 존재합니다:
  - `strategies/`
  - `backtest/`
  - `portfolio/`
  - `data/providers/` (`kiwoom`, `dart`, `macro`, `csv`, `news`, `naver_trend`, `ai`)
- `tools/perf_smoke.py`로 전략 평가 성능 스모크 테스트를 수행할 수 있습니다.

### 2) 설정 스키마 기준
- 현재 canonical 스키마는 `settings_version = 7` 입니다.
- `settings_version < 7` 파일은 로드 시 v4 가드 키, 실행 모드, 보안 fallback, `market_intelligence` 블록이 자동 보강됩니다.

### 3) 테스트 기준
```bash
pytest -q tests/unit
```
- 테스트 건수는 지속 증가하므로, 최신 결과는 하단 `2026-03-05 v4 Guard 동기화` 섹션을 기준으로 확인합니다.

---

## 2026-02-19 안정성 동기화 보강

### 1) 매매 시작/동기화 정책
- `start_trading()`은 유니버스 초기화 직후 `get_positions()` 스냅샷 동기화가 성공해야 시작됩니다.
- 포지션 동기화 재시도 초과 시 종목 상태가 `sync_failed`로 전환되며 해당 종목 자동주문이 차단됩니다.

### 2) 리스크/손익 기준
- 일일 손실 제한은 누적 세션 손익이 아니라 `daily_realized_profit / daily_initial_deposit` 기준으로 계산됩니다.
- 날짜 변경 시 일일 손익/기준 예수금이 롤오버됩니다.

### 3) 경로/환경 정합성
- `Config.BASE_DIR` 기반 절대경로로 설정/로그/거래내역/프리셋 파일 위치를 고정했습니다.
- `KiwoomAuth` 토큰 캐시 기본 경로도 `BASE_DIR` 기준으로 동기화되었습니다.

### 4) 최신 테스트 기준
```bash
pytest -q tests/unit
```
- 상세 수치는 하단 최신 동기화 섹션 기준으로 관리합니다.

---

## 2026-03-02 UI/UX 리팩토링 및 다크 테마 고도화

### 1) UI 레이아웃 개선
- `ui_build.py`의 상세 설정을 6개 하위 탭(진입 판단, 리스크 관리, 주문/청산, 전략팩/백테스트, 시장 급변동 보호, 시스템)으로 재구성하여 사용성 강화.
- 위젯 객체명과 시그널은 그대로 유지하여 비즈니스 로직(특히 설정 및 체결 동기화 로직)에 영향을 주지 않도록 설계되었습니다.

### 2) 다크 테마 및 버전 통합
- `dark_theme.py`를 전면 개편하여 누락된 위젯 스타일을 보완하고, 대시보드의 시인성을 높이는 프리미엄 테마를 완성했습니다.
- 코드베이스 전반의 버전을 **v4.5**로 통일했습니다.

---

## 2026-03-05 v4 Guard 동기화

1. Fail-Closed 정책
- 가드 판정 불확실/오류 시 신규 진입은 차단하고 청산은 허용합니다.

2. 상태머신
- `shock`: 시장 급변동 감지 시 세션 단위 진입 차단
- `vi/halt`: 종목 단위 진입 차단
- `reopen_cooldown`: VI/HALT 해제 직후 재개장 쿨다운
- `order_health=degraded`: 주문 실패 급증 시 세션 단위 진입 차단

3. 진단 컬럼
- `market state`, `guard reason`, `risk mode`, `health mode`

4. 최신 검증 결과
- `python -m pytest tests/unit --disable-warnings`
- 결과: **68 passed in 1.36s** (2026-03-05)

---

## 2026-03-07 기능 안정화 동기화

1. 주문/포지션 동기화 상태머신
- `pending_order_state`를 `submitted/partial/filled/cancelled/rejected/sync_failed` 상태로 확장.
- 주문번호/요청수량/누적체결/잔량/예상가/갱신시각 추적 반영.
- 부분체결 시 예약금 전액 해제 제거, 체결분만 차감.

2. 리스크/운영 정책 정합화
- 레짐 사이징 중복 제거(전략 수량 계산 경로로 일원화).
- 매도 시 시장/섹터 투자금 장부를 원가 기반으로 감소하도록 보정.
- 세션 인입 포지션은 `TIME_STOP` 제외, 세션 신규 진입 포지션만 적용.
- 진단 탭에 선택 종목 재동기화/`sync_failed` 해제 요청/상세 사유 패널 추가.

3. 백테스트/저장 안정성
- 백테스트 다종목 MTM을 심볼별 최신가 캐시 기반으로 보정.
- 거래내역 저장 경로를 single-writer(순차 저장)로 전환.
- 종료 flush 시 최신 스냅샷 강제 기록 경로를 추가.

4. 빌드 스펙 점검
- 당시 변경은 런타임 로직 중심이었고, 이후 2026-03-09 정적 분석 helper 모듈(`app.mixins._typing`) hiddenimport가 추가되었습니다.

5. 당시 검증 결과 (2026-03-07)
- `python -m pytest -q tests/unit`
- 결과: **83 passed** (2026-03-07)

<!-- SPECKIT-AGENT-GUIDE:START -->

## Spec Kit / Spec-Driven Development (AI 에이전트 필독)

> 이 블록은 GitHub Spec Kit 활성화 및 기능 명세 작업 결과를 AI 에이전트가 바로 쓰도록 정리한 안내입니다.
> 수정 시 마커 주석을 유지하세요. 스크립트/후속 세션이 이 구간을 갱신합니다.

### 이 저장소 상태

- **프로젝트**: `kiwoom-automatic-trader`
- **Spec Kit 초기화**: `.specify/ 있음`
- **에이전트 스킬**: Grok=True, Claude=True, Codex/Agy(.agents)=True
- **활성 기능**: 아직 `specs/` 기능 명세 없음 — `.specify/` 만 준비된 상태

### 에이전트가 먼저 읽을 파일

1. `.specify/` 및 `.grok/skills` / `.claude/skills` / `.agents/skills` 의 `speckit-*`
2. 기능 작업 시작 시 `/speckit-specify` 로 `specs/00N-...` 생성

### 권장 워크플로 (스킬 / 슬래시 커맨드)

| 단계 | 커맨드 (Grok/Claude 등) | 산출 |
|------|-------------------------|------|
| 원칙 | `/speckit-constitution` | `.specify/memory/constitution.md` |
| 명세 | `/speckit-specify` | `specs/<id>/spec.md` |
| 계획 | `/speckit-plan` | `plan.md`, `research.md`, `data-model.md`, `contracts/`, `quickstart.md` |
| 작업 | `/speckit-tasks` | `tasks.md` |
| 구현 | `/speckit-implement` | 코드 (tasks 순서) |
| 갭점검 | `/speckit-converge` | `tasks.md` 에 Phase Convergence **append-only** |

- Codex skills 모드: `$speckit-specify` 형태일 수 있음
- 스킬 파일: `.grok/skills/speckit-*/SKILL.md`, `.claude/skills/speckit-*/SKILL.md`

### 작업 규칙 (에이전트)

1. **새 기능/큰 변경 전** 활성 `spec.md`·`tasks.md` 를 읽고, 없으면 specify→plan→tasks 순으로 만든다.
2. **구현은 tasks.md 체크리스트**를 따른다. 완료 시 `- [ ]` → `- [x]`.
3. **`/speckit-converge` 는 tasks.md 를 rewrite 하지 않는다** — 잔여 갭만 하단 Phase 로 append.
4. brownfield 프로젝트는 상당 기능이 이미 있을 수 있다. 중복 구현 전에 코드·`[x]` 태스크를 확인한다.
5. 웹/데스크톱 패리티 등 **out-of-scope Assumptions** 는 새 feature 로 분리하는 것을 선호한다.
6. 기본 integration 은 **grok** 이며, 동일 레포에 claude / codex / agy 스킬도 multi-install 되어 있을 수 있다.

### 관련 링크

- Spec Kit: https://github.com/github/spec-kit
- 로컬 CLI: `specify` (uv tool, 버전은 `specify version`)

<!-- SPECKIT-AGENT-GUIDE:END -->
