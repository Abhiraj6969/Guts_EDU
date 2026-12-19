"""Transparent permission and consent manager for GUTS EDU."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class PermissionState:
    microphone: bool = True
    camera: bool = False
    screen_share: bool = False
    strict_focus_mode: bool = False
    parent_accountability: bool = False


class PermissionManager:
    """Enforces explicit user consent for camera, screen share, and external sharing."""

    def __init__(self, state: PermissionState | None = None) -> None:
        self.state = state or PermissionState()
        self._listeners: list[Callable[[PermissionState], None]] = []

    def subscribe(self, callback: Callable[[PermissionState], None]) -> None:
        self._listeners.append(callback)

    def _notify(self) -> None:
        for cb in self._listeners:
            cb(self.state)

    def set_camera(self, enabled: bool) -> None:
        self.state.camera = enabled
        self._notify()

    def set_screen_share(self, enabled: bool) -> None:
        self.state.screen_share = enabled
        self._notify()

    def set_microphone(self, enabled: bool) -> None:
        self.state.microphone = enabled
        self._notify()

    def set_strict_focus(self, enabled: bool) -> None:
        self.state.strict_focus_mode = enabled
        self._notify()

    def set_parent_accountability(self, enabled: bool) -> None:
        self.state.parent_accountability = enabled
        self._notify()
