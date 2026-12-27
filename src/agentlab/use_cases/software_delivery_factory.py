"""Backwards-compatible imports for the modular software delivery factory."""
from ..software_factory import FactoryPolicy, SoftwareDeliveryFactory

ReleaseFactoryPolicy = FactoryPolicy
ReleaseFactoryError = RuntimeError

__all__ = ["FactoryPolicy", "ReleaseFactoryPolicy", "ReleaseFactoryError", "SoftwareDeliveryFactory"]
