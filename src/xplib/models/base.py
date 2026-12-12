# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

from typing import Optional


class GlobalOptions:
    def __init__(
        self,
        *,
        device: Optional[str] = None,
        model: Optional[str] = None,
        vid: Optional[int] = None,
        pid: Optional[int] = None,
        json: bool = False,
        verbose: int = 0,
        docker: bool = False,
        docker_auto: bool = False,
        want_help: bool = False,
        want_version: bool = False,
    ):
        self.device = device
        self.model = model
        self.vid = vid
        self.pid = pid
        self.json = json
        self.verbose = verbose
        self.docker = docker
        self.docker_auto = docker_auto
        self.want_help = want_help
        self.want_version = want_version


class UnsupportedCommand(Exception):
    def __init__(self, model: str, command: str, detail: str = ""):
        self.model = model
        self.command = command
        self.detail = detail
        msg = f"model {model!r} does not support command {command!r}"
        if detail:
            msg = f"{msg}: {detail}"
        super().__init__(msg)
