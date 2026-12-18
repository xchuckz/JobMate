import importlib.util
import sys
from pathlib import Path
from types import ModuleType

SERVICES_ROOT = Path(__file__).resolve().parents[1]


def load_service_module(service_dir: str, module_name: str) -> ModuleType:
    """Load a sibling service module by file path without mutating global sys.path."""
    service_path = SERVICES_ROOT / service_dir
    file_path = service_path / f"{module_name}.py"
    cache_key = f"_sibling_{service_dir.replace('-', '_')}_{module_name}"
    if cache_key in sys.modules:
        return sys.modules[cache_key]

    spec = importlib.util.spec_from_file_location(cache_key, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {module_name} from {service_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[cache_key] = module
    # Temporarily ensure sibling service directory is resolvable for its own local imports
    added = False
    sp_str = str(service_path)
    if sp_str not in sys.path:
        sys.path.insert(0, sp_str)
        added = True
    try:
        spec.loader.exec_module(module)
    finally:
        if added and sp_str in sys.path:
            sys.path.remove(sp_str)
    return module
