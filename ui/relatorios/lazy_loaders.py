# -*- coding: utf-8 -*-
"""matplotlib e tkcalendar carregados sob demanda (startup mais rápido)."""

_mpl_loaded = False
plt = None
FigureCanvasTkAgg = None
Figure = None
DateEntry = None


def ensure_matplotlib():
    global _mpl_loaded, plt, FigureCanvasTkAgg, Figure, DateEntry
    if _mpl_loaded:
        return
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as _plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg as _FCA
    from matplotlib.figure import Figure as _Fig
    from tkcalendar import DateEntry as _DE
    plt = _plt
    FigureCanvasTkAgg = _FCA
    Figure = _Fig
    DateEntry = _DE
    _mpl_loaded = True
