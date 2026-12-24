# -*- mode: python ; coding: utf-8 -*-
"""
Kiwoom Pro Algo-Trader v4.5 - PyInstaller Build Specification
경량화 최적화 빌드 설정 (ONEFILE 모드)
2026-03-05: v4 Guard 확장 모듈은 collect_submodules 경로로 패키징 동기화
2026-03-07: 주문/동기화 상태머신, 저장 안정화, 백테스트 MTM 보정은 런타임 로직 변경이며 패키징 항목 변경 없음
2026-03-09: pyright 정리용 type-check helper(`app.mixins._typing`) 추가, 패키징 동작은 동일
2026-03-24: 시장 인텔리전스 믹스인/프로바이더/백테스트 sidecar 확장 반영, collect_submodules + explicit import 동기화
2026-03-25: 리플레이 탭/decision audit 로그/viewer 추가 반영, 신규 런타임 JSONL 산출물은 계속 번들 제외
2026-03-25: 초보자 친화 한글 UI, 전용 인텔리전스 설정 탭, ui_text 표시 헬퍼 반영
2026-04-08: dialogs 패키지 분리, strategy_manager orchestrator + strategies.manager_mixins 구조 반영
2026-04-12: live/mock API endpoint router(api.endpoints)와 외부 보유/주문 정리 런타임 보강 반영, 패키징 메타데이터 동기화
2026-04-29: 백테스트 UI runner(app.support.backtest_runner), 전략 mixin typing, API 계약 테스트 기준 동기화
2026-05-17: signal_only/live 실행 모드, WebSocket dispatcher, 미체결 adapter, 보안 fallback UI는 기존 app/api 수집 규칙으로 포함됨
2026-06-10: app.core/app.features/app.configuration 대규모 구조 분리와 strategies.manager canonical 경로 반영
2026-07-28: PROJECT_AUDIT 안정성 패치 반영 — 미체결 adapter(ka10075) 실구현으로 인한 api.rest_client 의존성은 기존 수집 규칙으로 포함됨.
            data.providers explicit 목록 정합성 보강(kiwoom_provider/csv_provider/stock_cache_provider 명시).
2026-09-14: 키움 공식 REST/WebSocket 계약 정렬(주문 body, 순위 ka10030/ka10027, 조건검색 CNSRLST/CNSRREQ, 업종 ka20001).
"""

import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

# ============================================================================
# 데이터 파일 수집
# ============================================================================
icon_file = Path('icon.png')
datas = [(str(icon_file), '.')] if icon_file.exists() else []
# 시장 인텔리전스 JSON/JSONL 캐시·이벤트·감사 로그는 런타임 생성 산출물이므로 번들에 포함하지 않는다.

# ============================================================================
# 숨겨진 imports (자동 감지 안 되는 모듈)
# ============================================================================
hiddenimports = [
    # PySide6 필수 모듈
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',

    # 네트워크 모듈
    'websockets',
    'websockets.asyncio',
    'websockets.asyncio.client',
    'websockets.client',
    'websockets.exceptions',

    # 보안 모듈
    'keyring.backends',
    'keyring.backends.Windows',

    # API 모듈
    'api',
    'api.auth',
    'api.endpoints',
    'api.rest_client',
    'api._rest_helpers',
    'api._rest_transport',
    'api._rest_market',
    'api._rest_account',
    'api._rest_orders',
    'api._rest_discovery',
    'api.websocket_client',
    'api.models',
    'app',
    'app.__init__',
    'app.main_window',
    'app.core',
    'app.core.window',
    'app.configuration',
    'app.configuration.base',
    'app.configuration.paths',
    'app.configuration.api',
    'app.configuration.strategy',
    'app.configuration.risk',
    'app.configuration.market_intelligence',
    'app.features',
    'app.support.session_mode',
    'app.support.ui_icons_rc',
    'app.support.components.tables',
    'app.support.components.market_view',
    'app.features.ui_build.order_ticket',
    'app.features.ui_build.open_orders',
    'app.features.diagnostics',
    'app.features.dialogs',
    'app.features.dialogs.favorites',
    'app.features.dialogs.manual_orders',
    'app.features.dialogs.preset_profiles',
    'app.features.dialogs.settings_snapshot',
    'app.features.execution',
    'app.features.market_intelligence',
    'app.features.order_sync',
    'app.features.persistence',
    'app.features.trading_session',
    'app.features.ui_build',
    'app.mixins',
    'app.mixins.ui_build',
    'app.mixins.market_data_tabs',
    'app.mixins.system_shell',
    'app.mixins.api_account',
    'app.mixins.trading_session',
    'app.mixins.order_sync',
    'app.mixins.execution_engine',
    'app.mixins.persistence_settings',
    'app.mixins.dialogs_profiles',
    'app.mixins.market_intelligence',
    'app.mixins._typing',
    'app.support',
    'app.support.widgets',
    'app.support.worker',
    'app.support.execution_policy',
    'app.support.ui_text',
    'app.support.backtest_runner',
    'app.support.theme',
    'app.support.ui_scale',
    'app.support.design_tokens',
    'app.support.components',
    'app.support.components.helpers',
    'app.support.components.infobar',
    'app.support.components.fluent_nav',
    'app.support.intel_timeline',
    'app.support.portfolio_summary',
    'app.features.ui_build.workspaces',
    'config',
    'strategy_manager',
    'strategies.manager',
    'dialogs',
    'sound_notifier',
    'profile_manager',
    'dark_theme',
    'light_theme',
    'telegram_notifier',
    'ui_dialogs',
    'data',
    'data.providers',
    'data.providers.news_provider',
    'data.providers.naver_trend_provider',
    'data.providers.ai_provider',
    'data.providers.dart_provider',
    'data.providers.macro_provider',
    'data.providers.kiwoom_provider',
    'data.providers.csv_provider',
    'data.providers.stock_cache_provider',

    # 유틸리티
    'dateutil',
    'dateutil.parser',

    # 시스템
    'winreg',
]

# 로컬 패키지 하위 모듈 누락 방지 (전략팩/백테스트/포트폴리오 확장 대응)
hiddenimports += collect_submodules('api')
hiddenimports += collect_submodules('app')
hiddenimports += collect_submodules('strategies')
hiddenimports += collect_submodules('dialogs')
hiddenimports += collect_submodules('backtest')
hiddenimports += collect_submodules('portfolio')
hiddenimports += collect_submodules('data.providers')

# ============================================================================
# 제외할 모듈 (확실히 사용하지 않는 모듈만)
# ============================================================================
excludes = [
    # 데이터 과학 라이브러리
    'matplotlib',
    'numpy',
    'pandas',
    'scipy',
    'sklearn',
    'seaborn',
    'plotly',

    # 개발/테스트 도구
    'IPython',
    'jupyter',
    'notebook',
    'pytest',
    'unittest',
    'pdb',
    'pydoc',

    # 대체 GUI
    'tkinter',
    'Tkinter',
    'PIL',

    # 웹 프레임워크
    'flask',
    'django',
    'tornado',
    'bottle',

    # ORM/DB 라이브러리
    'sqlalchemy',
    'pymongo',
    'psycopg2',

    # 빌드 도구
    'lib2to3',

    # 문서화
    'sphinx',
    'docutils',
]

# ============================================================================
# Analysis 단계
# ============================================================================
a = Analysis(
    ['키움증권 자동매매.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Python 3.15 abi3t: cryptography _rust.pyd links python3t.dll
# (<prefix>\abi3t-compat), which PyInstaller does not auto-collect.
# Without it the frozen exe dies with "DLL load failed while importing _rust".
_py3t_dll = os.path.join(sys.base_prefix, 'abi3t-compat', 'python3t.dll')
_py3t_dest = 'python3t.dll'
if os.path.isfile(_py3t_dll) and not any(
        (b[0] or '').lower() == _py3t_dest for b in a.binaries):
    a.binaries.append((_py3t_dest, _py3t_dll, 'BINARY'))

# ============================================================================
# PYZ (Python ZIP archive) 단계
# ============================================================================
pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher
)

# ============================================================================
# EXE 단계 - ONEFILE 모드
# ============================================================================
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='KiwoomTrader_v4.5',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[
        'vcruntime140.dll',
        'python3*.dll',
    ],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(icon_file) if icon_file.exists() else None,
)

