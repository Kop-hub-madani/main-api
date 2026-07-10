# #SatgasProtein commodity aliases and default units
COMMODITY_ALIASES: dict[str, list[str]] = {
    "telur": ["telur", "butir telur", "telur ayam", "egg", "eggs"],
    "ayam": ["ayam", "ayam potong", "ayam hidup", "chicken"],
    "susu": ["susu", "susu sapi", "susu segar", "milk"],
    "ikan": ["ikan", "ikan segar", "ikan nila", "ikan lele", "fish"],
}

DEFAULT_UNITS: dict[str, list[str]] = {
    "telur": ["butir", "tray", "pack"],
    "ayam": ["ekor", "kg", "kilogram"],
    "susu": ["liter", "l", "botol"],
    "ikan": ["kg", "kilogram", "ekor"],
}

VISION_PROMPTS: dict[str, str] = {
    "telur": (
        "Hitung jumlah telur yang terlihat jelas pada foto (tray, tumpukan, atau keranjang). "
        "Jika sebagian tertutup, estimasi berdasarkan baris/kolom yang terlihat."
    ),
    "ayam": (
        "Estimasi jumlah ekor ayam atau berat total (kg) dari foto. "
        "Prioritaskan hitungan ekor jika ayam utuh terlihat; jika sudah potong, estimasi kg."
    ),
    "susu": (
        "Hitung jumlah kemasan/botol susu atau estimasi total liter dari foto."
    ),
    "ikan": (
        "Estimasi jumlah ekor ikan atau berat kg dari foto tumpukan/kemasan ikan segar."
    ),
}
