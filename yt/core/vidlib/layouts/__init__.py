"""Layout registry. Add a new layout with `@layout("name")` in any module in this package."""
import importlib
import pkgutil

REGISTRY = {}
HEADERLESS = set()


def layout(*names, header=True):
    def deco(fn):
        for n in names:
            REGISTRY[n] = fn
            if not header:
                HEADERLESS.add(n)
        return fn
    return deco


def load_all():
    for m in pkgutil.iter_modules(__path__):
        importlib.import_module(f"{__name__}.{m.name}")
    return REGISTRY
