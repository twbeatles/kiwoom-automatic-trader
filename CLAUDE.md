# Kiwoom Pro Algo-Trader - Claude AI 개발 가이드

## 2026-12-24 UI/UX 전면 점검·개선 동기화 메모 (릴리즈 v4.6.0)

1. 문서: `docs/UI_UX_AUDIT_AND_PLAN.md` (점검 T-01~T-25, 계획, 결과, 결정 필요 항목)

2. 수정
- `app/support/theme.py`: 다크/라이트를 단일 `_build()`로 통합, `up`/`down` 토큰 (상승·수익·매수=빨강, 하락·손실·매도=파랑). 초록/노랑은 시스템 상태 전용
- `app/support/session_mode.py`: `is_mock_session()`이 실거래 판정의 단일 기준 (`auth.mode` 우선, 연결 전에만 `chk_mock`). `chk_mock.isChecked()`로 직접 판정 금지
- `app/support/components/tables.py`: 모든 표는 `setup_table`/`set_cell` 사용 (숫자 우측 정렬, 빈 상태, 가로 스크롤, 글자 배율)
- `app/support/components/market_view.py`: `CandleChart`, `OrderBookLadder` (QPainter, 신규 의존성 없음)
- `app/features/ui_build/order_ticket.py`: 주문 티켓 분리, 전송 전 확인(기본 취소)
- `app/support/ui_icons_rc.py`: 생성 파일. 아이콘 변경은 `python tools/build_ui_icons.py`
- `layout.py`: 상단 안전 배지·금액 분리, `_refresh_session_state()`(1초 타이머), 하단 보유 표|로그 좌우 배치
- 테마/배율 변경 시 QSS 밖의 색·크기는 `system_shell._on_theme_applied()`가 다시 적용
- 실행 중 화면 이동 확인 제거, 중지 후에도 보유 종목이 있으면 긴급청산 가능, `Alt+1~5` 추가
- `KiwoomTrader.spec` hiddenimports에 신규 모듈 6개 추가
- 단축키: 매매 시작 `Ctrl+Shift+R`, `Ctrl+S`는 설정 저장 (매매 시작에 다시 쓰지 않음)
- `Config.BASE_DIR`: 빌드한 exe는 `%LOCALAPPDATA%\KiwoomTrader`, 소스 실행은 저장소 루트. 런타임 파일은 `Config` 경로만 사용
- `app/features/ui_build/open_orders.py`: 미체결 조회·개별 취소. 조회 실패 구분이 필요하면 `fetch_open_orders()`(실패 시 None), 기존 `get_open_orders()`는 빈 리스트 계약 유지
- `table.py` `_refresh_external_rows()`: 외부 보유를 메인 표 하단에 표시. 티켓은 미구독 종목을 5초 REST 폴링
- 표의 빈 상태는 뷰포트 레이아웃 방식 유지 (Python `eventFilter` 방식은 종료 시 네이티브 크래시)

3. 검증
- `pytest tests/unit` 419 passed, `refactor_verify`·`compileall`·`ruff check`·`pyright .`(0 errors) 통과, PyInstaller 빌드 성공

## 2026-10-14 의존성 전면 업그레이드 동기화 메모

1. 수정
- `requirements.txt`: `PySide6==6.12.0`, `requests>=2.32`, `websockets>=15,<18`,
  `keyring>=25`, `python-dateutil>=2.9` (실측 설치 버전 반영, 메이저 포함)
- `requirements-dev.txt`: `pytest>=9`, `pyright>=1.1.390`, `pyinstaller>=6.10`,
  `pytest-qt>=4.5`
- `api/websocket_client.py`: websockets 14의 `extra_headers`→`additional_headers`
  변경 대응. 시그니처 감지 헬퍼(`_connect_kwargs`/`_headers_kw_for`)로 2개 호출부
  (`_connect_and_listen`, `_request_once_async`) 교체, 구버전은 `extra_headers` 폴백
- 테스트: `tests/unit/test_websocket_headers_compat.py` 신규 5건
  (신/구 인자명 선택 + 신버전 스타일 fake 연결 1회성 요청 회귀)
- 설치 환경 websockets 16.1.1→17.2 상향 (`pip --outdated` 잔여 유일 건)

2. 검증
- `python -m pytest tests/unit`: 391 passed, 30 subtests passed (17.2에서 재확인)
- `pip install --dry-run -r requirements.txt -r requirements-dev.txt`: 해석 깨끗
- `pyright api/websocket_client.py`: 28 errors로 변경 전과 동일 (신규 파일 0 errors)
- `KiwoomTrader.spec` hiddenimports·`collect_submodules`(89개) 수집 정상,
  `websockets.client`는 17.2에서도 import 가능이라 spec 무변경
- 빌드: `pyinstaller --clean --noconfirm --distpath dist_build KiwoomTrader.spec` 성공
  (49.5MB, `dist_build/KiwoomTrader_v4.5.exe`), 누락 hiddenimport 없음(mypyc 등 서드파티 노이즈만)
- 주의: `google-genai`(앱 무관)가 websockets<17을 요구해 pip 충돌 경고가 남음

## 2026-09-29 감사 후속 조치(ISSUE-001~003·Phase 2/3) 동기화 메모

1. 수정
- ISSUE-001: 성공-빈 동기화 연속 3회(`PENDING_RECONCILE_EMPTY_SYNCS`) 시 ka10075 재조회 → 미확인 주문 해제·예약현금 환불, 모호하면 `sync_failed` 격리 (`position_sync.py` + 카운터 리셋 3곳, `window.py` 상태 2종)
- ISSUE-002: 긴급청산 완료 로그 → 요청 제출 + 매도 콜백 집계 최종 보고, cleanup 비동기화(`_submit_emergency_sells`), live guard 통일, 30초 sweeper (`table.py`, `sell_flow.py`)
- ISSUE-003: 프로필 원자 저장(tmp+replace) + 손상 시 `.bak` 보존·빈 덮어쓰기 거부 + 다이얼로그 안내 (`profile_manager.py`, `dialogs/profile_manager.py`)
- Phase 2: 지정가 자동취소 `STALE_LIMIT_ORDER_CANCEL_SEC`(기본 0=비활성, 1초 타이머), 거부 분류(`transient/final/unknown`, 자동 재제출 없음), closeEvent 예외에도 accept+quit, 동기 저장 예외 확대
- Phase 3: 토큰 캐시 App Key+Secret 바인딩, 외부보유 손실 감시(경고만, 자동청산 없음), README 5-워크스페이스 대응표·테스트 수 356, `PROJECT_AUDIT.md` §0 조치 부록

2. 검증
- `python -m pytest tests/unit --override-ini addopts= --tb=short`: 356 passed (신규 24, 테스트 6파일)
- `python tools/refactor_verify.py`·`compileall`·`pyright .`(0 errors) 통과
- 회귀 주의: 삽입 들여쓰기 실수로 `test_buy_reject_cooldown` 1회 실패 → 제품 코드 수정으로 복원(테스트 무변경)

## 2026-09-27 Fluent 좌측 내비게이션 누락 수정 동기화 메모

1. 원인
- 직전 커밋의 "Fluent 전면 재설계"는 토큰 QSS·InfoBar까지만 적용하고 전체-앱 내비게이션을
  상단 QTabWidget으로 남김 → 규칙 §9/§27.1 금지 패턴 그대로라 좌측 Fluent 메뉴가 없음.
  오프스크린 실창 증명: 메뉴바 5종·탭 5종은 보이나 레일 없음
- 진짜 `MSFluentWindow` 이식은 불가: 환경에 `PySide6-Fluent-Widgets`가 설치되어 있어
  PySide6 앱과 동일 `qfluentwidgets` namespace 충돌 (규칙 §4), `requirements.txt` PySide6 고정 유지

2. 수정 (PySide6 네이티브, 신규 의존성 없음)
- 신규 `app/support/components/fluent_nav.py`: `FluentNavRail` (상단 5 워크스페이스 + 하단 주문티켓/테마 버튼,
  `WORKSPACE_LABELS` 단일 출처, 클릭/Enter만 이동·방향키 탐색은 이동 없음, 동기화 역방출 없음)
- `workspaces.py`: 탭바 숨김(`_hide_workspace_tab_bar`, QTabWidget은 페이지 스택으로만 사용) +
  `currentChanged`→`_sync_fluent_nav` 양방향 동기화, 가드 차단 시 레일 하이라이트 원복
- `layout.py` `_create_tabs()`: 좌측 레일 + 스택 QHBox 컨테이너 반환 (`main_tabs` API·메뉴·도크 그대로)
- `theme.py` 다크/라이트에 `#fluentNav`/`#fluentNavList` QSS (선택 accent 좌측바, 4.5:1 기존 패턴 재사용)
- `KiwoomTrader.spec` hiddenimports에 `fluent_nav` 명시 (collect_submodules 병행)

3. 검증
- `python -m pytest tests/unit --override-ini addopts= --tb=short`: 332 passed (신규 `test_fluent_nav.py` 13)
- `python tools/refactor_verify.py`·`compileall`·`pyright .`(0 errors) 통과, 신규 파일 `ruff check` 통과
- 오프스크린 실창: 레일 노출·라벨 일치·탭바 숨김·메뉴바 5종 유지·양방향 이동 동기화 확인

## 2026-09-27 Fluent 전면 재설계(srtgo 참조) 동기화 메모

1. 배경
- srtgo(ktrain) Fluent UI를 `as-is`로 가져올 수 없음: PySide6+`qfluentwidgets` vs 본 프로젝트 PySide6,
  바인딩 혼용 금지(규칙 §1.1) + 동일 import namespace 충돌(`qt_binding.py` 경고) + `requirements.txt` PySide6 고정.
  `winui-app` 스킬은 WinUI3/C#용이라 scaffold 절차 미적용, 기존 코드베이스 관례 유지 원칙만 차용
- 대신 PySide6 네이티브 + 토큰 QSS + InfoBar 호스트로 동등 UX 구현 (P0-P3)

2. 수정
- P0 토큰 단일출처: `theme.LOG_LEVEL_COLORS`/`log_level_color()`/`log_timestamp_color()` 신규,
  `system_shell._append_log` 하드코딩 hex 제거. 진단 14열 잔여 hex를 `table_status_color()`로 전환
- P1 셸: `_goto_workspace` 중요작업 가드(`_is_navigation_guarded`+`_confirm_workspace_switch`, 실행 중에만 확인),
  워크스페이스 탭 document/scroll-button 밀도
- P2 테마동기화/피드백: `UI_THEME_MODES(auto/dark/light)`+`resolve_theme_name()`+`detect_os_theme()`(darkdetect 선택 의존),
  시작 시 자동 해결 + `colorSchemeChanged`+3초 QTimer watcher, 콤보에 `auto` 추가, `theme_mode` 저장/복원 parity
  (구 설정 `theme` 고정값은 수동 모드로 마이그레이션). 비차단 안내 2곳 InfoBar 우선(`_notice_or_box`)
- 의존성 변경 없음: 신규 패키지 미추가 (darkdetect는 선택사항, 없어도 dark 폴백)

3. 검증
- `python -m pytest tests/unit --override-ini addopts= --tb=short`: 317 passed (신규 13)
- `python tools/refactor_verify.py`: 통과 / `python -m compileall`: 통과 / `pyright .`: 0 errors
- 오프스크린 스모크: mode auto→dark 해결, watcher 설치, 5탭+주문도크+InfoBar, idle 이동·알림 무충돌

## 2026-09-27 트레이 종료 잔류 수정 + 재빌드 동기화 메모

1. 원인
- `closeEvent`가 accept만 하고 `QApplication.quit()`을 호출하지 않아 `app.exec()`가 반환되지 않음
  → 창이 닫혀도 이벤트 루프·타이머가 살아 작업관리자에 프로세스 잔류 (워커 스레드는 전부 daemon 확인)

2. 수정
- `system_shell`: `_stop_ui_timers()`(1초 상태 타이머 + 테마 watcher 정지) + `_quit_application()`
  (singleShot(0) 지연 quit, 인스턴스 없으면 무시) → `closeEvent` accept 직후 호출
- 테스트: `test_force_quit_close_event.py`에 타이머 정지·quit 스케줄 회귀 2건 추가

3. 검증
- `python -m pytest tests/unit --override-ini addopts= --tb=short`: 319 passed
- `python tools/refactor_verify.py`·`compileall`·`pyright .`(0 errors) 통과
- 오프스크린 종료 증명: close 후 `EXEC_RETURNED 0` (수정 전이면 타임아웃)
- 빌드: `pyinstaller --clean --distpath dist_build KiwoomTrader.spec` 성공 (50.9MB),
  오프스크린 25초 무충돌. 구 실행 프로세스가 없어 잠금 없이 산출


## 2026-09-27 Fluent UI 잔여 갭 해소 동기화 메모

1. 배경
- 2026-09-26 Fluent 개편 후 잔여 갭 감사: 사용자 노출 라벨의 이모지 5곳, 라이트 테마 표 셀 색상 대비 미달
- 참조: `DESKTOP_UI_DESIGN_RULES.md` (§§7/8/19) + srtgo(ktrain) Fluent 패턴 (Navigation/InfoBar/SettingCard/테마 모듈)
- Qt 바인딩은 기존 PySide6 유지 (§1.1): qfluentwidgets 미도입, PySide6 네이티브 + 토큰 QSS + InfoBar 호스트로 동등 UX 구현

2. 수정
- §19: 워크스페이스 이동 메뉴 → `WORKSPACE_LABELS` 단일 출처 참조, 즐겨찾기 콤보 `⭐` 접두 제거,
  리플레이/소스 그룹박스·예약 저장 버튼·프리셋명·도움말 텍스트의 이모지 제거 (로그 문구 제외)
- §§7-8: `theme.table_status_color(theme, role)` + `TABLE_STATUS_COLORS` 신규 (6 role × 2 테마, 전 구간 4.5:1 통과),
  진단/거래내역/보유 테이블 셀 전경색을 하드코딩 hex에서 테마 헬퍼로 전환 (한국식 적상·청하 유지)
- 테스트: `test_ui_design_tokens.py`에 라벨 무이모지 + 테이블 색상 대비 가드 추가 (신규 가드가 HEAD 소스에서 실패함을 역검증)

3. 검증
- `python -m pytest tests/unit --override-ini addopts= --tb=short`: 304 passed
- `python tools/refactor_verify.py`: 통과 / `python -m compileall`: 통과 / `pyright .`: 0 errors
- 빌드: `pyinstaller --clean --distpath dist_build KiwoomTrader.spec` 성공 (50.9MB),
  오프스크린 25초 스모크 무충돌. 실행 중 exe 4건이 `dist/`, `dist_new/`를 잠그고 있어 별도 `dist_build/`로 산출
  (기존 프로세스 보호를 위해 강제 종료·덮어쓰기 안 함, `dist_build/`는 `.gitignore`에 추가)


## 2026-09-25 HiDPI 고배율 UI 밀집도 해소 동기화 메모

1. 원인
- 진입점에서 fractional 스케일 rounding 미지정 → 125/150/175%에서 UI가 작게 뭉침
- 테마 폰트 전부 `px` (OS 텍스트 스케일 미추종), 메뉴 터치 타깃 고정, 창 1400x950 고정
- 인라인 `font-size: Npx`가 테마 스케일 우회

2. 수정
- 진입점: `configure_high_dpi_scaling()` PassThrough (`app/support/ui_scale.py` 신규, Qt-optional)
- `app/support/theme.py`: 폰트 `pt` 방출 + `ui_density`(compact/comfortable) 패딩 스케일, `QMenu min-width`
- 첫 실행 자동완화: 화면 DPR/DPI로 `ui_font_scale`↑·`comfortable` 전환(저장값 우선), 창은 가용영역 비례
- `보기 > UI 크기`(100/115/130/150%) + `여유 있는 밀도` + `Ctrl+=`/`Ctrl+-` 줌, 설정탭 밀도 콤보
- `ui_density` 저장/복원/마이그레이션 parity, `Config.DEFAULT_UI_DENSITY`/`SHORTCUTS` 확장
- `KiwoomTrader.spec` hiddenimports에 `app.support.ui_scale` 추가

3. 검증
- `python -m pytest tests/unit --override-ini addopts= --tb=short`: 285 passed
- `python tools/refactor_verify.py`: 통과 / `python -m compileall`: 통과 / `pyright .`: 0 errors
- 오프스크린 실창 smoke: PassThrough 정책, pt QSS, 보기 메뉴, 배율/밀도 왕복 확인

> 키움증권 REST API 기반 자동매매 프로그램 (v4.5)
>
> **최종 업데이트**: 2026-09-25

## 2026-09-25 P0 API 갭 해소 + 증권앱형 UI/UX 개편 동기화 메모

1. API 갭 해소
- 신규: `ka10074` 실현손익(`ka10072-73` 계열 포함), `ka10078` 증권사추이, `ka10100/101/102` 종목정보, WS `ka10173` 실시간등록/`ka10174` 해제(`CNSRCLR`), `0s` 장상태 스냅샷 구독
- `get_market_status()`는 WS 스냅샷 우선 + 가격/스프레드 프록시 폴백 유지 (REST 장시작 TR 없음)
- `REAL_API_PREPARATION_GUIDE.md` 계약표에 신규 TR 행 반영

2. UI/UX 개편 (증권앱형, 로직 변경 없음)
- 13개 탭 → 5개 워크스페이스(매매/관심+차트+호가/포트폴리오/인텔/시스템): `app/features/ui_build/workspaces.py` 신규
- 주문 다이얼로그 → 우측 도크 주문티켓 (수량 프리셋, 예상금액+수수료 미리보기, 검증 초크포인트 유지)
- 포트폴리오 요약 카드: `app/support/portfolio_summary.py` 신규
- 인텔 타임라인+드로어: `app/support/intel_timeline.py` 신규
- 테마 토큰화 + 라이트 테마, 대비 4.5:1, 포커스링, 폰트 스케일: `app/support/theme.py` 신규

3. 패키징
- `KiwoomTrader.spec` hiddenimports에 `app.support.theme/intel_timeline/portfolio_summary`, `app.features.ui_build.workspaces` 명시 (`collect_submodules`와 병행)

4. 검증 결과
- `python -m pytest tests/unit --override-ini addopts= --tb=short`: 266 passed
- `python tools/refactor_verify.py`: 통과
- `python -m compileall`: 통과
- `pyright .`: 0 errors

---

## 프로젝트 구조 (현행)

```text
키움증권 자동 매매 프로그램/
├── 키움증권 자동매매.py        # 엔트리포인트 래퍼(main)
├── app/
│   ├── core/
│   │   └── window.py          # KiwoomProTrader canonical 조립 클래스
│   ├── features/              # UI/세션/실행/주문동기화/저장/인텔/진단/다이얼로그 feature 패키지
│   │   └── dialogs/           # 수동주문/즐겨찾기/프리셋·프로필·예약/설정스냅샷 믹스인
│   ├── configuration/         # Config/TradingConfig canonical 구현
│   ├── main_window.py         # app.core.window 호환 re-export
│   ├── mixins/                # 기존 import 경로 shim + 소형 mixin
│   └── support/
│       ├── backtest_runner.py
│       ├── execution_policy.py
│       ├── widgets.py
│       └── worker.py
├── api/
│   ├── auth.py
│   ├── endpoints.py
│   ├── rest_client.py         # KiwoomRESTClient facade (도메인 믹스인 조합)
│   ├── _rest_transport.py     # 세션/재시도/속도제한/_request/TR 코드
│   ├── _rest_helpers.py       # 응답 숫자 안전 변환
│   ├── _rest_market.py        # 시세/차트/호가/지수 조회
│   ├── _rest_account.py       # 계좌/보유/예수금/미체결·체결 조회
│   ├── _rest_orders.py        # 주문 전송/정정/취소
│   ├── _rest_discovery.py     # 조건검색/순위/수급/VI 조회
│   ├── websocket_client.py
│   └── models.py
├── backtest/
│   ├── engine.py              # EventDrivenBacktestEngine facade (run 오케스트레이션)
│   ├── models.py              # BacktestBar/Config/Result 등 상태 스키마
│   ├── _base.py               # 설정 홀더 (mixin chain root)
│   ├── _intel_events.py       # 인텔리전스 sidecar 로드/병합/합성
│   ├── _policy.py             # 정책 랭크/배분/비용/포지션 방어
│   ├── _guards.py             # 진입 가드 (충격/VI/레짐/유동성/슬리피지/주문건전성)
│   └── _metrics.py            # MTM/성과 지표
├── dialogs/
│   ├── manual_order.py
│   ├── preset.py
│   ├── profile_manager.py
│   ├── schedule.py
│   └── stock_search.py
├── strategies/
│   ├── manager.py
│   ├── pack.py
│   └── manager_mixins/
│       ├── _typing.py
│       ├── evaluation.py
│       ├── indicators.py
│       ├── market_intelligence.py
│       ├── portfolio_risk.py
│       └── signal_filters.py
├── strategy_manager.py
├── config.py
├── ui_dialogs.py            # dialogs 패키지 호환 re-export
├── tools/
│   ├── refactor_manifest.py
│   └── refactor_verify.py
├── docs/refactor/
│   ├── baseline_manifest.json
│   └── post_refactor_manifest.json
├── pyrightconfig.json
└── KiwoomTrader.spec
```

핵심 포인트:
- `키움증권 자동매매.py`는 더 이상 모놀리식 본체가 아닙니다.
- 실제 클래스는 `app.core.window.KiwoomProTrader` 입니다. `app.main_window`는 기존 import 호환용입니다.
- 큰 기능 구현은 `app/features/*` 하위 feature mixin 패키지로 분리되어 있습니다.
- `Config`/`TradingConfig` 실제 구현은 `app/configuration/base.py`이며, 루트 `config.py`는 호환 facade입니다.
- `StrategyManager`의 실제 구현은 `strategies/manager.py`이고 세부 책임은 `strategies/manager_mixins/`에 분산되어 있습니다. 루트 `strategy_manager.py`는 호환 facade입니다.
- 다이얼로그 실제 구현은 `dialogs/`에 있고, `ui_dialogs.py`는 기존 import 호환용입니다.
- `DialogsProfilesMixin`은 `app/features/dialogs/` 4종 믹스인 composite이며, `app/mixins/dialogs_profiles.py`는 import·patch seam 호환 facade입니다.
- `KiwoomRESTClient`는 `api/_rest_*` 도메인 믹스인 조합 facade이며, 공개 import 경로(`api.rest_client`)가 그대로 유지됩니다.
- `EventDrivenBacktestEngine`은 `backtest/models·_base·_intel_events·_policy·_guards·_metrics` 조합 facade이며, `backtest.engine` import 경로가 그대로 유지됩니다.
- 정적 분석 시 믹스인은 `app/mixins/_typing.py`의 `TraderMixinBase`를 공통 베이스로 사용합니다.
- 백테스트 UI 실행 adapter는 `app/support/backtest_runner.py`입니다.

---

## 메인 클래스 구성

### `KiwoomProTrader` (`app/core/window.py`)

- 직접 구현 메서드:
  - `__init__`
  - `_connect_config_signals`
- 클래스 시그널:
  - `sig_log`
  - `sig_execution`
  - `sig_order_execution`
  - `sig_update_table`

### 믹스인 책임 분리

| 모듈 | 책임 |
|------|------|
| `app/features/ui_build/` | 대시보드/탭/UI 위젯 구성 |
| `app/mixins/market_data_tabs.py` | 차트/호가/조건검색/순위 조회 |
| `app/mixins/system_shell.py` | 로깅, 트레이, 메뉴, 단축키, 종료 |
| `app/mixins/api_account.py` | API 연결/계좌 동기화/실거래 가드 |
| `app/features/trading_session/` | 시작/중지/유니버스/강제청산 |
| `app/features/order_sync/` | 실시간 주문 상태 동기화 |
| `app/features/execution/` | 매수/매도 실행 엔진 |
| `app/features/market_intelligence/` | 뉴스/공시/트렌드/매크로 수집, 브리핑, 경보, 인텔리전스 탭 |
| `app/features/persistence/` | 내역/통계/설정 저장·복원 |
| `app/features/diagnostics/` | 시스템 진단 테이블/상세 패널 |
| `app/features/dialogs/` | 수동주문/즐겨찾기·코드/프리셋·프로필·예약/설정스냅샷 (SRP 4분할) |
| `app/mixins/dialogs_profiles.py` | 위 4종 믹스인 composite facade (import·patch seam 호환) |

---

## 런타임 핵심 플로우

1. 앱 시작:
- `키움증권 자동매매.py` -> `main()`
- `KiwoomProTrader()` 생성

2. API 연결:
- `connect_api()`
- 연결은 Worker 기반 비동기 처리(`_connect_inflight` 재진입 가드)
- 인증 실패 시 `_reset_connection_state()`로 상태 정리

3. 매매 시작:
- `start_trading()`
- 거래 시작 전 preflight 로그로 실행 모드/API 모드/계좌/WebSocket/인텔리전스 strict/미체결 조회 지원 여부 확인
- 실거래(`is_mock=False`)는 `_confirm_live_trading_guard()` 통과 필요
- 기본 `execution_mode="signal_only"`에서는 주문 API 호출 없이 감사 로그만 기록
- 유니버스 초기화 직후 `get_positions()` 스냅샷 동기화 성공 시에만 시작

4. 실시간 처리:
- 체결: `_on_execution()`
- 주문체결: `_on_order_execution()`
- 매매 중지 상태(`is_running=False`)에서는 체결 기반 주문 진입 차단
- 포지션 동기화 재시도 초과 시 종목 상태 `sync_failed`로 fail-safe 차단

5. 종료:
- `stop_trading()` -> bounded cleanup worker로 활성 주문 취소 요청 -> 성공/상태 확인된 pending/manual pending/reserved cash 정리 -> 구독 해제/타이머 정리
- 취소 실패 또는 미확인 주문은 `sync_failed`로 남기고 예약 현금을 보존
- `closeEvent()`에서 종료 플로우 보장

---

## 설정/전략 관련 최신 포인트

- `TradingConfig` 신규 필드:
  - `use_entry_scoring: bool`
  - `entry_score_threshold: int`
  - `execution_mode: str` (`signal_only` 또는 `live`)
  - `allow_plaintext_secret_fallback: bool`
  - `market_intelligence: Dict[str, Any]`

- `Config` 실거래 가드:
  - `LIVE_GUARD_ENABLED`
  - `LIVE_GUARD_PHRASE`
  - `LIVE_GUARD_TIMEOUT_SEC`

- 설정 스키마(v7):
  - canonical은 `settings_version: 7`
  - `betting_ratio`를 canonical로 사용
  - `betting`은 legacy 호환용으로 병행 저장/로드
  - `settings_version < 7` 파일은 로드 시 v4 가드 키 + 실행 모드 + 보안 fallback + `market_intelligence` 블록 자동 보강

- 시장 인텔리전스 핵심 키:
  - `universe[code]["market_intel"]`
  - `status`, `sources`, `source_health`, `seen_event_ids`, `last_event_id`
  - `news_score`, `news_sentiment`, `news_headlines`, `relevance_score`, `headline_velocity`
  - `dart_events`, `dart_risk_level`, `dart_block_until`, `event_type`, `event_severity`
  - `theme_score`, `theme_keywords`, `macro_regime`
  - `action_policy`, `size_multiplier`, `exit_policy`, `portfolio_budget_scale`
  - `briefing_summary`, `intel_updated_at`, `intel_status`, `intel_error`, `ai_summary`

- 실행 안전장치:
  - 기본 `execution_mode`는 `signal_only`이며 주문 API를 호출하지 않고 `data/order_lifecycle_events.jsonl`에 감사 로그를 남깁니다.
  - 실제 주문은 `execution_mode = "live"`와 기존 실거래 보호 확인을 모두 통과해야 합니다.
  - `market_intelligence.source_policy.strict_entry_guard = false`가 기본이며, strict를 켜면 stale/missing/error 인텔리전스를 신규 진입 차단으로 처리합니다.
  - 미체결 주문 조회는 `ka10075`(미체결요청) 기반 `get_open_orders()` adapter로 구현되어 preflight에서 `supported`로 표시합니다. 파싱 실패 시 빈 리스트로 안전하게 동작합니다.

- 유니버스 표준 키:
  - `prev_high`, `prev_low`
  - `daily_prices`, `minute_prices`
  - (호환용) `price_history`

- 목표가 계산 기준:
  - 전일 고저(`prev_high`, `prev_low`) 우선

---

## 리팩토링/유지보수 작업 규칙

1. 엔트리포인트 호환 유지:
- `키움증권 자동매매.py`의 `main()` 시그니처 유지

2. 메서드 누락 금지:
- 분할/이동 후 `python tools/refactor_verify.py` 필수 실행

3. 설정 키 parity 유지:
- `_save_settings`, `_load_settings`
- `_get_current_settings`, `_apply_settings`

4. UI 응답성 유지:
- 조건검색/순위/계좌조회는 Worker 비동기 패턴 유지
- API 연결도 동기 호출로 되돌리지 않음

5. 믹스인 타입 체계 유지:
- 새 믹스인을 추가할 때도 `app/mixins/_typing.py`의 `TraderMixinBase` 상속 패턴을 유지합니다.
- 런타임 MRO를 바꾸지 않고 pyright만 안정화하는 것이 목적입니다.

---

## 검증 커맨드

```bash
# 정적 분석
pyright .

# 문법 검증
python -c "import py_compile, pathlib; py_compile.compile('키움증권 자동매매.py', doraise=True); [py_compile.compile(str(p), doraise=True) for p in pathlib.Path('app').rglob('*.py')]"

# 분할 동등성 검증
python tools/refactor_verify.py

# 단위 테스트
python -m pytest -q tests/unit

# 문법 컴파일
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py tests/unit
```

---

## 2026-03-25 문서/리플레이/운영 가이드 동기화 메모

1. 설정/문서 기준
- 현재 canonical 설정 스키마는 `settings_version = 7`입니다.
- `market_intelligence`는 `source_policy`, `soft_scale`, `position_defense`, `portfolio_budget`, `candidate_universe`, `replay`를 포함하는 운영 스키마입니다.

2. UI/감사 로그
- 메인 탭에 `📼 인텔리전스 리플레이` 탭이 추가되어 `data/market_intelligence_events.jsonl`, `data/decision_audit.jsonl`를 직접 열람합니다.
- `🧠 인텔리전스 현황` 탭과 `🩺 시스템 진단` 탭에는 `소스 상태`, `자동매매 정책`, `수량 배수`, `청산 정책`, `마지막 이벤트 ID`가 반영됩니다.

3. 운영 문서
- `REAL_API_PREPARATION_GUIDE.md`는 실제 API 준비물, 보안, 로그 파일, 실계좌 전 체크리스트를 정리합니다.
- 구조/정합성 기준 문서는 `PROJECT_STRUCTURE_ANALYSIS.md`와 `README.md`에 통합해 유지합니다.

4. 최신 검증 결과
```bash
python -m pytest -q tests/unit
```
- 결과: `tests/unit` 전체 104개 테스트 통과 (2026-03-25 재실행 기준)

---

## 2026-03-24 시장 인텔리전스 동기화 메모

1. 신규 믹스인/탭
- 2026-03-24 당시 `app/mixins/market_intelligence.py`를 추가했습니다. 현재 canonical 구현은 `app/features/market_intelligence/`입니다.
- 현재 기준 메인 탭에는 `🧠 인텔리전스 설정`, `🧠 인텔리전스 현황`, `📼 인텔리전스 리플레이`가 분리되어 있고, `🔐 API/알림` 탭은 인증/알림 전용으로 정리되었습니다.

2. 외부 데이터 계층 확장
- 기존 `external_data` 경로를 유지하면서 `market_intelligence` canonical state를 병행합니다.
- `external_status`/`external_updated_at`는 하위 호환용으로 유지되고, `market_intel` 결과를 mirror 업데이트합니다.

3. provider 계층 확장
- 신규: `data/providers/news_provider.py`, `naver_trend_provider.py`, `ai_provider.py`
- 확장: `dart_provider.py`(최근 공시 + corp code 캐시), `macro_provider.py`(FRED bundle/latest values)

4. 전략/백테스트 동기화
- `strategy_manager.py`와 `strategies/pack.py`에 `news_risk_guard`, `disclosure_event_guard`, `macro_regime_guard`, `theme_heat_filter`, `intel_fresh_guard`가 추가되었습니다.
- 당시(2026-03-24) 검증 기준으로 `python -m pytest tests/unit --disable-warnings`는 `90 passed in 0.53s`였으며, 현재 최신 수치는 상단 2026-03-25 섹션을 기준으로 확인합니다. `pyright .` 재실행에는 `PySide6`, `requests`, `websockets`, `urllib3`, `keyring` 설치가 필요합니다.
- `backtest/engine.py`는 `BacktestIntelligenceEvent` sidecar replay를 지원합니다.

5. 패키징/로그
- `KiwoomTrader.spec`는 새 믹스인/프로바이더를 explicit import + `collect_submodules`로 함께 수집합니다.
- 이벤트 로그는 `data/market_intelligence_events.jsonl`, 감사 로그는 `data/decision_audit.jsonl`, DART corp code 캐시는 `data/dart_corp_codes.json`을 사용합니다.

6. 최신 검증 결과
- 현재 최신 검증 수치는 상단 `2026-03-25 문서/리플레이/운영 가이드 동기화 메모`를 기준으로 확인합니다.

---

## 빌드

```bash
pyinstaller --clean KiwoomTrader.spec
```

출력(ONEFILE):
- `dist/KiwoomTrader_v4.5.exe`

---

## 자주 하는 실수

1. `KiwoomProTrader`를 `키움증권 자동매매.py`에서 직접 수정하는 경우
- 실제 구현은 `app/core/window.py` + `app/features/*`입니다. `app/main_window.py`와 큰 `app/mixins/*` 모듈은 기존 import 경로 호환 레이어입니다.

2. 설정 키를 저장만 하고 로드/프로필 반영에서 누락하는 경우
- 키 parity 검증으로 반드시 확인합니다.

3. 실거래 가드 우회
- `start_trading()`의 실거래 보호 흐름은 제거/우회 금지입니다.

---

## 2026-09-20 God-파일 SRP 분할 동기화 메모

1. 분할 대상과 결과
- `api/rest_client.py`(원격 공식계약 개편본 1328줄·42메서드·7헬퍼 기준) → `_rest_helpers/_rest_transport/_rest_market/_rest_account/_rest_orders/_rest_discovery` + facade. 도메인 믹스인은 `RestTransport`를 상속해 `self._request`/`TR_CODES`/`PATHS` 의존을 명시합니다. 순수 파싱 staticmethod 2종(`_parse_order_side`, `_order_no_from_result`)은 `_rest_helpers`로 이동하고 facade에 별칭을 유지합니다.
- `backtest/engine.py`(727줄·25메서드) → `models/_base/_metrics/_policy/_guards/_intel_events` + `run()` 오케스트레이터 facade. `Base <- Metrics <- Policy <- Guards <- Intel` 선형 체인으로 pyright 0 errors를 유지합니다.
- `app/mixins/dialogs_profiles.py`(792줄·17메서드) → `app/features/dialogs/` 4종(`manual_orders/favorites/preset_profiles/settings_snapshot`) + composite facade. 기존 테스트의 patch seam(`app.mixins.dialogs_profiles.QMessageBox/ManualOrderDialog`)을 보존했습니다.

2. 누락 방지
- 메서드 집합 동등성(분할 후 vs 원격 monolith): REST 42/42(클래스 attr `BASE_URL/TR_CODES/PATHS/DEFAULT_EXCHANGE` 포함), 백테스트 25/25, 다이얼로그 17/17 — MISSING/EXTRA 없음.
- 구/신 백테스트 엔진 동일 픽스처 실행 결과 완전 동일(10 trades).
- AST 추출 시 `@property/@staticmethod/@classmethod/@dataclass` 데코레이터가 떨어지지 않도록 검증했습니다.

3. 검증 결과
```bash
python -m pytest tests\unit --override-ini addopts= --tb=short
python tools\refactor_verify.py
python -m pyright .
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py tests/unit
```
- `tests/unit` 217개 통과(원격 신규 공식계약 테스트 포함), refactor verification 통과, 컴파일 통과.
- `pyright`는 분할 모듈 0 errors. 단, 원격 개편본의 `api/websocket_client.py`에 기존 타입 오류 27건이 있어 `pyright .` 전체 0 errors는 아님(원격 원본과 동일, 본 작업 범위 외 — 별도 보고).
- `KiwoomTrader.spec` hiddenimports에 `api._rest_*`, `app.features.dialogs.*`를 추가했습니다(백테스트는 기존 `collect_submodules`로 포함).

---

## 2026-03-09 정적 분석/문서 동기화 메모

1. pyright 기준 고정
- 루트 `pyrightconfig.json`을 추적하며, 분석 기준은 README와 같은 `pythonVersion = 3.10`입니다.
- 전역 진단 완화 없이 cache 디렉터리만 제외합니다.

2. 동적 Qt mixin 타입 보강
- `app/mixins/_typing.py`의 `TraderMixinBase`가 type-check 전용 `QMainWindow` 베이스 역할을 합니다.
- mixin 내부의 동적 UI 속성 접근은 이 베이스를 통해 pyright에 설명됩니다.

3. 패키징/문서 정합성
- `KiwoomTrader.spec` hiddenimports에 `app.mixins._typing`을 명시했습니다.
- `.gitignore`는 `pyrightconfig.json`을 예외로 유지해 정적 분석 설정을 버전 관리합니다.

4. 당시 검증 결과 (2026-03-09)
```bash
pyright .
python -m pytest -q tests/unit
```
- 결과: `0 errors, 0 warnings` (2026-03-09 당시 환경)
- 결과: `83 passed` (2026-03-09)

---

## 2026-05-17 실행 안전장치/패키징/문서 동기화 메모

1. 실행 모드와 주문 감사
- 기본 `execution_mode`는 `signal_only`이며 자동/수동/분할 주문 모두 브로커 주문 API를 호출하지 않습니다.
- 신호 전용 주문 계획과 주문 생명주기 이벤트는 `data/order_lifecycle_events.jsonl`에 JSONL로 기록됩니다.
- 실제 주문은 `execution_mode="live"`와 기존 실거래 보호 확인을 모두 통과해야 합니다.

2. 시장 인텔리전스 진입 가드
- freshness/source 누락, stale, refreshing, error는 기본 경고 허용입니다.
- `market_intelligence.source_policy.strict_entry_guard=true`일 때만 해당 상태를 신규 진입 차단으로 처리합니다.
- `block_entry`, 고위험 DART, `force_exit` 같은 신뢰 가능한 고위험 신호는 strict 여부와 무관하게 차단/청산 정책을 유지합니다.

3. API 모드와 토큰 캐시
- live/mock REST/WS URL은 `api/endpoints.py`가 단일 기준입니다.
- `KiwoomAuth.mode`, `base_url`, `ws_url`, `session_namespace`, token cache suffix는 같은 endpoint object에서 결정됩니다.
- 토큰 캐시는 atomic write와 best-effort 파일 권한 보호를 사용합니다.

4. 주문/수동주문
- `stop_trading()`은 bounded cleanup worker로 활성 주문 취소 요청을 보내고, 실패/미확인 주문은 `sync_failed`로 남깁니다.
- 유니버스 밖 수동 매수는 차단합니다. 유니버스 밖 수동 매도는 `external_positions` 보유 수량 검증을 통과해야 합니다.
- 정상 취소는 주문 건강도 degrade로 기록하지 않고, 거부/실패만 health failure로 기록합니다.

5. WebSocket/REST/미체결 adapter
- WebSocket 콜백은 Qt main-thread dispatcher signal을 경유합니다.
- REST 숫자 응답은 빈 값/콤마/부호/누락 필드를 안전 변환 helper로 처리합니다.
- 모든 REST 요청 헤더에 `api-id`, `cont-yn`을 자동 주입하고 국내주식 주문 엔드포인트 `/api/dostk/ordr` 및 표준 TR 코드(`kt10000`~`kt10003`, `ka10075`)를 사용합니다.
- 미체결 주문 조회는 `ka10075` 기반 `get_open_orders()` adapter로 구현되어 `supports_open_orders=True` 입니다.

6. 백테스트 UI
- 상세 설정의 백테스트 영역은 CSV bar 파일과 선택 JSONL 인텔리전스 이벤트를 Worker로 실행합니다.
- UI 표시는 `BacktestResult.metrics`, `trades`, `equity_curve` 범위로 제한합니다.

7. 패키징/문서
- `KiwoomTrader.spec`는 `icon.png`를 앱 아이콘으로 연결하고, 런타임 JSON/JSONL 산출물은 번들에서 제외합니다.
- `requirements.txt`는 런타임, `requirements-dev.txt`는 개발/검증 의존성입니다.

8. 최신 검증 기준
```bash
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py "키움증권 자동매매.py"
python -m pytest tests\unit --override-ini addopts= --tb=short
python -m pyright .
python tools\refactor_verify.py
```
- 현재 기준 `tests/unit` 전체 191개 테스트 통과 (Chandelier Stop 과거 고가 방어, 중앙화 호가 스프레드 가드, 세션 성과 리포트 테스트 포함)
- 문법 컴파일 검증 통과
- `pyright .` 0 errors
- refactor verification 통과

9. PROJECT_AUDIT 기반 안정성 패치
- `_execute_buy` 시장가 주문 가격 0 가드 추가(잔액 검증 우회 원천 차단).
- `KiwoomAuth.get_token/_request_new_token/set_credentials/invalidate_token` 에 `threading.Lock` 기반 double-checked locking 적용(멀티스레드 토큰 갱신 경쟁 억제).
- `_save_settings` 를 atomic write(`_atomic_write_json`)로 전환(저장 중 크래시 시 파일 절단 방지).
- 모의투자(`is_mock`) 자동 평문 secret fallback 제거 — 평문 저장은 명시적 `allow_plaintext_secret_fallback=True` 일 때만 허용.
- `_cleanup_active_orders` 폴링 중 `_on_order_execution` pending mutation 재진입 억제(`_cleanup_polling` 플래그). 체결 fill 동기화는 유지.
- WebSocket `_connect_and_listen` 토큰 획득 실패 시 점진적 백오프(5→10→20→60초).
- `_add_trade` 매도 체결 누적 직후 `_check_daily_loss_limit()` 즉시 평가(다음 timer tick 전 진입 차단).
- 수동 주문 `_validate_manual_order_request` 통과 시 `order["validated"]` 플래그 부여 + 실행 직전 방어막(choke point 회귀 차단).
- `TelegramNotifier` 의 `parse_mode='Markdown'` 제거(특수문자 포함 메시지 누락 방지).
- 키움 REST API 요청 헤더 `api-id` 주입 및 주문 엔드포인트 `/api/dostk/ordr`와 TR 코드(`kt10000`~`kt10003`, `ka10075`) 표준화.

---

## 2026-09-14 키움 공식 REST/WebSocket 계약 정렬

공식 카탈로그는 [Kiwoom-Securities/Kiwoom-REST-API](https://github.com/Kiwoom-Securities/Kiwoom-REST-API) 예제를 기준으로 한다.

1. 주문/계좌
- 주문 body: `dmst_stex_tp`, `stk_cd`, `ord_qty`, `trde_tp`(0 지정가 / 3 시장가), `ord_uv`. `tr_cd`/`acnt_no`/`ord_tp`는 사용하지 않는다.
- 취소 `kt10003`: `orig_ord_no`, `cncl_qty`. 정정 `kt10002`: `mdfy_qty`, `mdfy_uv`.
- 미체결 `ka10075` `/api/dostk/acnt` (`all_stk_tp`/`trde_tp`/`stex_tp`, 리스트 키 `oso`).
- 예수금 `kt00001`, 체결 `ka10076`, 틱차트 `ka10079`, VI `ka10054`.

2. 순위/수급/업종
- 당일거래량상위 `ka10030` `/api/dostk/rkinfo` (`tdy_trde_qty_upper`).
- 전일대비등락률상위 `ka10027` `/api/dostk/rkinfo` (`pred_pre_flu_rt_upper`). UI 하락 정렬 `2`는 공식 `sort_tp=3`(하락률)로 매핑한다.
- 종목별기관매매추이 `ka10045` `/api/dostk/mrkcond` (`stk_orgn_trde_trnsn`).
- 종목일별프로그램매매추이 `ka90013` `/api/dostk/mrkcond` (`stk_daly_prm_trde_trnsn`).
- 업종현재가 `ka20001` `/api/dostk/sect` (`mrkt_tp`, `inds_cd`).

3. 조건검색/장상태
- 조건검색은 REST가 아니라 WebSocket이다. 목록 `ka10171` `trnm=CNSRLST`, 검색 `ka10172` `trnm=CNSRREQ`.
- 장시작시간 REST TR은 없다. `get_market_status()`는 빈 dict를 반환하고 가격/스프레드 프록시로 동작한다. 실시간은 WebSocket `0s`다.

4. 검증
- `python -m pytest tests\unit --override-ini addopts= --tb=short` : 217 passed (2026-09-14)

---

## 2026-04-29 실행 안전장치/백테스트 UI/패키징 동기화 메모

1. 시장 인텔리전스 진입 가드
- 이 시점에는 기본 `risk_overlays`에 뉴스/공시/매크로/신선도 가드가 fail-closed로 포함되었습니다.
- 현재 기본 정책은 상단 2026-05-17 섹션처럼 freshness/source 이슈를 경고 허용으로 완화하고, strict entry guard에서만 fail-closed를 사용합니다.

2. 백테스트 UI
- 상세 설정의 백테스트 영역은 CSV bar 파일과 선택 JSONL 인텔리전스 이벤트를 Worker로 실행합니다.
- UI 표시는 `BacktestResult.metrics`, `trades`, `equity_curve` 범위로 제한합니다.

3. 최신 검증 기준
- 현재 최신 검증 결과는 상단 2026-05-17 섹션을 기준으로 봅니다.

---

## 2026-04-12 API 모드/외부보유/종료 정합성 메모

1. API 모드 라우팅
- `api/endpoints.py`가 live/mock REST/WebSocket URL과 토큰 캐시 파일을 분기합니다.
- `KiwoomAuth`, `KiwoomRESTClient`, `KiwoomWebSocketClient`는 이 라우팅 결과를 공유합니다.
- 토큰 캐시는 `kiwoom_token_cache_live.json`, `kiwoom_token_cache_mock.json`으로 분리됩니다.

2. 외부 보유 종목 추적
- 유니버스 외 계좌 보유는 `external_positions`에 `read_only=True` 상태로 유지됩니다.
- 진단 표/상세 패널/수동 매도 가능수량 검증은 `universe`뿐 아니라 `external_positions`도 함께 봅니다.
- 시간청산/긴급청산은 현재 `external_positions`까지 포함해 청산 대상을 수집합니다.

3. 종료/재연결 정리
- `stop_trading()`와 긴급청산 경로는 활성 주문 취소를 먼저 시도한 뒤 성공/상태 확인된 pending 상태만 정리합니다.
- API 재연결/연결 해제 시 기존 Telegram notifier는 `_stop_telegram_notifier()`로 명시적으로 중지 후 교체합니다.
- `KiwoomTrader.spec`는 `api.endpoints` explicit hiddenimport + `collect_submodules('api')`로 현재 구조를 따라갑니다.

4. 최신 검증 기준
```bash
python -m pytest -q tests/unit
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py tests/unit
```

---

## 2026-04-08 주문/예약 안전화 동기화 메모

1. 예약/시작 상태머신
- `start_trading(from_schedule=False) -> bool` 로 시작 경로를 정리했습니다.
- 예약 타이머는 성공 시에만 `schedule_started = True` 로 전환됩니다.
- `_trading_start_inflight`, `_scheduled_start_requested` 로 중복 시작과 예약 상태 고착을 막습니다.

2. 구현 경계
- `분할 매수`는 이제 `use_split=True` + `execution_policy=limit` 조건에서 child 지정가 주문을 즉시 다건 제출합니다.
- 전략팩의 SHORT 방향 전략(`pairs_trading_cointegration`, `stat_arb_residual`, `ff5_factor_ls`)은 현재 자동매매 비지원/백테스트 전용으로 차단됩니다.
- `portfolio/allocator.py`, `portfolio_mode`는 여전히 연구용/확장 경로이며 자동매매 런타임에는 직접 연결되지 않습니다.
- `feature_flags.enable_backtest`는 백테스트 UI 실행 토글로 사용되며 실주문 라우팅과는 분리됩니다.
- `strategies/manager.py`는 현재 orchestration 레이어이며, 전략 평가/지표/리스크/인텔 책임은 `strategies/manager_mixins/`로 이동했습니다. 루트 `strategy_manager.py`는 호환 facade입니다.
- `ui_dialogs.py`는 호환 re-export 레이어로 유지되고, 실제 다이얼로그 구현은 `dialogs/` 패키지에 있습니다.

3. 수동 주문
- 수동 주문은 실계좌에서 주문마다 `_confirm_live_trading_guard()` 를 다시 통과해야 합니다.
- `ManualOrderDialog` 와 `_validate_manual_order_request()` 에서 6자리 숫자 코드, 지정가 1원 이상, 매도 가능수량 초과 금지를 강제합니다.
- 수동 매수는 예약금을 즉시 차감하고, 유니버스 외 종목은 기본 차단합니다.
- 수동 매도는 유니버스 또는 `external_positions`에 있는 보유 종목만 가능수량 검증 후 허용합니다.

4. 최신 검증 기준
```bash
python -m pytest -q tests/unit
python -m compileall -q app api data backtest strategies portfolio dialogs ui_dialogs.py strategy_manager.py tests/unit
```
- 당시 기준 `tests/unit` 전체 120개 테스트 통과
- 문법 컴파일 검증 통과

---

## 2026-03-05 추가 동기화 메모

1. 설정 스키마 기준
- 현재 canonical은 `settings_version = 7`입니다.
- `settings_version < 7` 로드 시 v4 가드 키, 실행 모드, 보안 fallback, `market_intelligence` 블록이 자동 보강됩니다(기존 값 우선, 누락 키만 default 주입).

2. 누락되기 쉬운 실제 모듈
- `app/support/execution_policy.py` (market/limit 주문 라우팅)
- `strategies/` (모듈형 전략팩 엔진)
- `backtest/engine.py` (이벤트 드리븐 백테스트)
- `portfolio/allocator.py` (리스크 예산 배분)
- `data/providers/` (`kiwoom`, `dart`, `macro`, `csv`, `news`, `naver_trend`, `ai`)

3. 테스트 기준 업데이트
- 실행 기준: `python -m pytest -q tests/unit`
- 테스트 결과는 로컬 의존성 버전에 따라 달라질 수 있으므로 실행 커맨드 기준으로 판단

4. 추가 검증 커맨드
```bash
python tools/perf_smoke.py
```

5. 안정성/운영 동기화 포인트
- `start_trading()`은 유니버스 초기화 후 계좌 포지션 스냅샷 동기화 성공 시에만 매매를 시작합니다.
- 포지션 동기화 재시도 초과 시 종목 상태가 `sync_failed`로 전환되어 해당 종목 자동 주문이 차단됩니다.
- 설정/로그/거래내역 파일 경로는 `Config.BASE_DIR` 기준 절대경로로 고정되었습니다.
- 일일 손실 제한은 `daily_realized_profit / daily_initial_deposit` 기준으로 계산됩니다.

---

## 2026-03-07 기능 안정화 동기화 메모

1. 주문/동기화 상태머신 강화
- `pending_order_state`를 `submitted/partial/filled/cancelled/rejected/sync_failed`로 명시화했습니다.
- 주문번호/요청수량/누적체결/잔량/예상가/갱신시각을 함께 추적하도록 확장했습니다.
- `sync_failed` 수동 해제는 즉시 상태 전환이 아니라, 재동기화 성공 시 복구되도록 안전 규칙을 적용했습니다.

2. 포지션/리스크 정책 보정
- 레짐 스케일 적용 책임을 수량 계산 경로(`strategy_manager`)로 일원화했습니다.
- 부분체결 시 예약금은 체결분만 차감하고 잔여분은 주문 종료 시점에만 정리합니다.
- 매도 시 시장/섹터 투자금 감소를 체결대금 기준에서 원가 기반 장부 감소 방식으로 교정했습니다.
- 세션 시작 시점 보유 포지션은 `TIME_STOP` 대상에서 제외하고, 세션 신규 진입 포지션에만 `TIME_STOP`을 적용합니다.

3. 백테스트/저장 신뢰성 강화
- 백테스트 MTM을 다종목 `last_prices` 캐시 기반으로 계산해 포지션별 최신가 반영 정확도를 개선했습니다.
- 거래내역 저장을 single-writer(순차) 방식으로 바꿔 out-of-order 덮어쓰기 위험을 제거했습니다.
- 종료 시 flush 경로에서 최신 스냅샷이 반드시 기록되도록 종료 저장 경로를 보강했습니다.

4. 운영 UI 진단 탭 확장(최소 범위)
- `선택 종목 재동기화` / `sync_failed 해제 요청` 액션을 추가했습니다.
- pending state/잔량/sync_failed 사유와 선택 종목 상세 패널을 노출하도록 진단 탭을 확장했습니다.

5. 빌드 스펙 점검(`KiwoomTrader.spec`)
- 당시 변경은 런타임 로직 중심이었고, 이후 2026-03-09 정적 분석 helper 모듈(`app.mixins._typing`) hiddenimport가 추가되었습니다.

6. 당시 테스트 기준 (2026-03-07)
```bash
python -m pytest -q tests/unit
```
- 결과: **83 passed** (2026-03-07)

---

## 2026-03-02 UI/UX 리팩토링 및 다크 테마 고도화

1. 상세 설정 탭 재조직 (`ui_build.py`):
- 현재 기준 `🛠 상세 설정`은 6개 하위 탭(진입 판단, 리스크 관리, 주문/청산, 전략팩/백테스트, 시장 급변동 보호, 시스템)으로 분리되어 있습니다.
- 기존 위젯 변수명과 시그널을 동일하게 유지해 하위 로직 호환성 100% 보장.

2. 프리미엄 다크 테마 적용 (`dark_theme.py`):
- 전면 리팩토링으로 대시보드 및 각종 위젯(QSplitter, ToolTip, Status 등 18종)의 스타일을 보완하여 UI 퀄리티 대폭 향상.

3. 버전 통일:
- 전체 소스 및 설정(.spec, config 등)의 기재 버전을 **v4.5**로 일원화.

6. v4 가드 상태머신(Fail-Closed)
- 기본 정책: `Fail-Closed` (불확실/오류 시 신규 진입 차단, 청산 허용)
- Shock: `abs(ret_1m) >= shock_1m_pct` 또는 `abs(ret_5m) >= shock_5m_pct` 시 global `shock` 진입
- VI/HALT: 공식 상태 우선, 미지원 시 price/spread proxy로 `vi` 판정
- `vi` 해제 후 `reopen_cooldown` 동안 신규 진입 차단
- Order health: 실패 이벤트 윈도우 임계치 초과 시 `degraded`, 쿨다운 후 자동 정상 복구

7. 진단/운영 지표(v4)
- 진단 컬럼: `market state`, `guard reason`, `risk mode`, `health mode`
- KPI: `guard_block_count_by_reason`, `shock_mode_minutes`, `order_health_degraded_count`, `avg_slippage_bps`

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
