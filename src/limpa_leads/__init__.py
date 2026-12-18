"""Limpa, padroniza e deduplica planilhas de leads."""

from .cleaner import CleanResult, clean_leads
from .normalize import normalize_email, normalize_name, normalize_phone

__all__ = ["CleanResult", "clean_leads", "normalize_email", "normalize_name", "normalize_phone"]
__version__ = "1.0.0"
