# -*- coding: utf-8 -*-
"""Shim lazy para xlwt."""
from export import _lazy


class _XlwtShim:
    def __getattr__(self, name):
        _lazy._ensure_excel()
        return getattr(_lazy.xlwt, name)


xlwt = _XlwtShim()
