"""Small, deployment-local WebStation broker extensions."""

from __future__ import annotations

import os


if os.environ.get("INFINITY_BLADE_ENABLED") == "true":
    from webstation_broker.emulators import REGISTRY
    from infinity_blade import InfinityBlade

    REGISTRY[InfinityBlade.name] = InfinityBlade
