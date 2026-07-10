from rapidfuzz import fuzz, process

from app.db.repositories.setoran import KomoditasRecord, ProdukRecord
from app.services.commodities import COMMODITY_ALIASES, DEFAULT_UNITS


class CatalogService:
    def normalize_komoditas(self, raw: str) -> str:
        raw_lower = raw.lower().strip()
        for canonical, aliases in COMMODITY_ALIASES.items():
            if raw_lower == canonical or raw_lower in aliases:
                return canonical
            for alias in aliases:
                if alias in raw_lower or raw_lower in alias:
                    return canonical
        return raw_lower

    def normalize_satuan(self, komoditas: str, raw: str | None) -> str:
        if raw:
            return raw.lower().strip()
        units = DEFAULT_UNITS.get(komoditas, ["unit"])
        return units[0]

    def match_produk(
        self, products: list[ProdukRecord], komoditas: str
    ) -> ProdukRecord | None:
        if not products:
            return None
        names = [(p.nama_produk or "").lower() for p in products]
        match = process.extractOne(komoditas, names, scorer=fuzz.partial_ratio)
        if match and match[1] >= 60:
            idx = names.index(match[0])
            return products[idx]
        for product in products:
            name = (product.nama_produk or "").lower()
            if komoditas in name or name in komoditas:
                return product
        return products[0]

    def enrich_from_komoditas_ref(
        self, komoditas_list: list[KomoditasRecord], spoken: str
    ) -> str | None:
        if not komoditas_list:
            return None
        names = [(k.nama_komoditas or "").lower() for k in komoditas_list if k.nama_komoditas]
        if not names:
            return None
        match = process.extractOne(spoken.lower(), names, scorer=fuzz.partial_ratio)
        if match and match[1] >= 55:
            return match[0]
        return None
