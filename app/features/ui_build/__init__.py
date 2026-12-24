"""Canonical UIBuildMixin feature package."""

from .backtest import UIBuildBacktestMixin
from .data_tabs import UIBuildDataTabsMixin
from .layout import UIBuildLayoutMixin
from .market_tabs import UIBuildMarketTabsMixin
from .open_orders import UIBuildOpenOrdersMixin
from .order_ticket import UIBuildOrderTicketMixin
from .settings_tabs import UIBuildSettingsTabsMixin
from .workspaces import WORKSPACE_LABELS, UIBuildWorkspacesMixin


class UIBuildMixin(
    UIBuildWorkspacesMixin,
    UIBuildOrderTicketMixin,
    UIBuildOpenOrdersMixin,
    UIBuildBacktestMixin,
    UIBuildLayoutMixin,
    UIBuildSettingsTabsMixin,
    UIBuildMarketTabsMixin,
    UIBuildDataTabsMixin,
):
    """Composed UIBuildMixin split by feature responsibility."""

    pass


__all__ = [
    "UIBuildMixin",
    "UIBuildWorkspacesMixin",
    "UIBuildOrderTicketMixin",
    "UIBuildOpenOrdersMixin",
    "WORKSPACE_LABELS",
    "UIBuildBacktestMixin",
    "UIBuildLayoutMixin",
    "UIBuildSettingsTabsMixin",
    "UIBuildMarketTabsMixin",
    "UIBuildDataTabsMixin",
]
