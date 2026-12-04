"""Pydantic schemas for structured infographic-style color and style analysis."""

import colorsys
import logging
import re
from typing import Annotated

from pydantic import BaseModel, Field, field_validator, model_validator

logger = logging.getLogger(__name__)

HEX_RE = re.compile(r"^#[0-9A-F]{6}$")
SHORT_HEX_RE = re.compile(r"^#[0-9A-F]{3}$")

_FALLBACK_HEX_BY_TOKEN: dict[str, str] = {
    # Warm tans, browns & earth tones
    "camel": "#C19A6B",
    "tan": "#D2B48C",
    "sand": "#DFD0BE",
    "beige": "#E6D7C3",
    "khaki": "#B5A642",
    "ochre": "#CC7722",
    "mustard": "#CA8A04",
    "amber": "#D97706",
    "apricot": "#FBCEB1",
    "peach": "#FDBA74",
    "orange": "#F47C3C",
    "tangerine": "#F28500",
    "terracotta": "#C86D51",
    "rust": "#B7410E",
    "cognac": "#9A463D",
    "caramel": "#C68E53",
    "sienna": "#A0522D",
    "copper": "#B87333",
    "bronze": "#8C6239",
    "honey": "#EB9605",
    "brown": "#6F4E37",
    "espresso": "#4B362A",
    "chocolate": "#5C3A21",
    "mahogany": "#6E3B2B",
    "chestnut": "#954535",
    "cocoa": "#4B362A",
    "umber": "#635147",
    # Teals & aquas
    "teal": "#0F766E",
    "turquoise": "#30D5C8",
    "aqua": "#67E8F9",
    "seafoam": "#7FB3A8",
    "cyan": "#06B6D4",
    "spruce": "#2E5A5B",
    # Blues
    "powder": "#B0E0E6",
    "blue": "#2563EB",
    "navy": "#1B365D",
    "cobalt": "#1D4ED8",
    "sapphire": "#0F52BA",
    "sky": "#87CEEB",
    "denim": "#4B6E91",
    "periwinkle": "#818CF8",
    "cerulean": "#2A52BE",
    "azure": "#007FFF",
    "blueberry": "#435382",
    # Greens
    "green": "#15803D",
    "emerald": "#065F46",
    "mint": "#98E6C5",
    "sage": "#8A9A5B",
    "olive": "#6B7F5E",
    "moss": "#4A5D23",
    "forest": "#064E3B",
    "pine": "#01796F",
    "lime": "#84CC16",
    "leaf": "#4D7C0F",
    # Yellows & golds
    "yellow": "#EAB308",
    "gold": "#D4AF37",
    "golden": "#DAA520",
    "lemon": "#FDE047",
    "butter": "#ECD6A8",
    "buttercream": "#FDE68A",
    "canary": "#FFEF00",
    # Reds, pinks & burgundies
    "red": "#DC2626",
    "crimson": "#BE123C",
    "scarlet": "#DC2626",
    "burgundy": "#6B1229",
    "oxblood": "#5C1124",
    "maroon": "#800020",
    "wine": "#722F37",
    "ruby": "#9B111E",
    "coral": "#F47C6A",
    "rose": "#C08497",
    "pink": "#F4A7B9",
    "blush": "#E6C5D0",
    "berry": "#8E3A59",
    "salmon": "#FA8072",
    # Purples
    "purple": "#6B21A8",
    "violet": "#7C3AED",
    "plum": "#6D2856",
    "aubergine": "#3B0764",
    "lavender": "#C4B5FD",
    "lilac": "#D8B4FE",
    "magenta": "#D946EF",
    "mauve": "#9E7B9B",
    "eggplant": "#4C1D4B",
    "amethyst": "#9966CC",
    # Neutrals
    "white": "#F8FAFC",
    "ivory": "#FFFFF0",
    "cream": "#F5EFE6",
    "silver": "#CBD5E1",
    "grey": "#64748B",
    "gray": "#64748B",
    "slate": "#5B7C99",
    "charcoal": "#1F2937",
    "black": "#111827",
    "pewter": "#64748B",
    "graphite": "#374151",
    "taupe": "#A89483",
}


def _normalize_hex(value: str) -> str:
    """Normalize 3- or 6-digit hex color strings to uppercase #RRGGBB format."""
    cleaned = str(value).strip().upper()
    if not cleaned.startswith("#"):
        cleaned = f"#{cleaned}"
    if SHORT_HEX_RE.match(cleaned):
        cleaned = f"#{cleaned[1]*2}{cleaned[2]*2}{cleaned[3]*2}"
    if not HEX_RE.match(cleaned):
        raise ValueError(f"Invalid hex color '{value}'; expected #RRGGBB.")
    return cleaned


def _hex_to_rgb_hls(hex_str: str) -> tuple[int, int, int, float, float, float, float]:
    """Convert #RRGGBB into (r, g, b, hue_deg, lightness, saturation, chroma)."""
    r = int(hex_str[1:3], 16)
    g = int(hex_str[3:5], 16)
    b = int(hex_str[5:7], 16)
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    chroma = (max(r, g, b) - min(r, g, b)) / 255.0
    return r, g, b, h * 360.0, l, s, chroma


def _pick_fallback_hex(name: str, default_hex: str = "#64748B") -> str:
    """Select an accurate fallback HEX code matching the color name's keywords and tone."""
    words = re.findall(r"[a-z]+", name.lower())
    tokens = set(words)

    if "blue" in tokens:
        if tokens & {"icy", "ice", "pale", "frost", "pastel", "light"}:
            return "#D6EAF8"
        if "powder" in tokens:
            return "#B0E0E6"
        if tokens & {"dark", "deep", "midnight"}:
            return "#1E3A8A"
    if "green" in tokens:
        if tokens & {"icy", "ice", "pale", "mint", "pastel", "light"}:
            return "#D1FAE5"
        if tokens & {"dark", "deep", "forest", "pine"}:
            return "#064E3B"
    if "pink" in tokens and tokens & {"icy", "pale", "pastel", "light", "blush"}:
        return "#FCE7F3"
    if "yellow" in tokens and tokens & {"pale", "pastel", "light", "butter", "cream"}:
        return "#FEF3C7"

    # Prefer specific shade keywords before generic base hues (e.g. "Emerald Green" -> emerald, "Navy Blue" -> navy)
    generic_bases = {"blue", "green", "red", "yellow", "purple", "brown", "grey", "gray", "white", "black"}
    for word in reversed(words):
        if word in _FALLBACK_HEX_BY_TOKEN and word not in generic_bases:
            return _FALLBACK_HEX_BY_TOKEN[word]
    for word in reversed(words):
        if word in _FALLBACK_HEX_BY_TOKEN:
            return _FALLBACK_HEX_BY_TOKEN[word]

    return default_hex


def resolve_swatch_hex(name: str, hex_str: str) -> str:
    """
    Validate a swatch's HEX against its color name with widened ranges.
    If there is an obvious color-family or lightness mismatch, silently auto-correct
    to a known accurate fallback HEX instead of raising ValueError.
    """
    try:
        normalized = _normalize_hex(hex_str)
    except ValueError:
        fallback = _pick_fallback_hex(name)
        logger.warning("Malformed hex '%s' for '%s'; auto-corrected to %s.", hex_str, name, fallback)
        return fallback

    tokens = set(re.findall(r"[a-z]+", name.lower()))
    if not tokens:
        return normalized

    r, g, b, hue, lightness, _sat, chroma = _hex_to_rgb_hls(normalized)

    def _autocorrect(reason: str) -> str:
        fallback = _pick_fallback_hex(name, default_hex=normalized)
        logger.warning(
            "Color mismatch for '%s' (%s): %s. Auto-corrected to %s.",
            name,
            normalized,
            reason,
            fallback,
        )
        return fallback

    # Lightness sanity checks for explicit pale/dark modifiers
    if tokens & {"icy", "pastel", "frost", "ivory", "cream", "buttercream", "snow", "optic"}:
        if lightness < 0.50:
            return _autocorrect(f"too dark (lightness={lightness:.2f}) for a light/icy shade")
    if tokens & {"midnight", "jet", "obsidian", "pitch"}:
        if lightness > 0.48:
            return _autocorrect(f"too light (lightness={lightness:.2f}) for a deep/midnight shade")

    # Warm brown / tan / camel / orange / earth family
    warm_tan_keys = {
        "camel", "tan", "sand", "beige", "khaki", "ochre", "mustard",
        "amber", "apricot", "peach", "orange", "tangerine", "terracotta",
        "rust", "cognac", "caramel", "sienna", "copper", "bronze", "honey",
    }
    if tokens & warm_tan_keys:
        if not (r > b and (hue <= 72.0 or hue >= 330.0)):
            return _autocorrect(f"expected warm tan/orange/gold hue, got hue={hue:.0f}°")
        return normalized

    # Pure brown / espresso / chocolate / mahogany / chestnut
    if tokens & {"brown", "espresso", "chocolate", "mahogany", "chestnut", "cocoa", "umber"}:
        if b > r + 12 or (180.0 <= hue <= 315.0 and chroma > 0.14):
            return _autocorrect("does not match a warm/neutral brown shade")
        return normalized

    # Teal / turquoise / aqua / seafoam (checked before pure blue/green)
    if tokens & {"teal", "turquoise", "aqua", "seafoam", "cyan", "spruce"}:
        if not (140.0 <= hue <= 215.0 and g >= r - 6 and b >= r - 6):
            return _autocorrect(f"expected blue-green teal hue, got hue={hue:.0f}°")
        return normalized

    # Pure blue family (widened 180°–265° so Powder Blue #B0E0E6 at 187° and Sky/Cyan blues pass)
    if tokens & {"blue", "navy", "cobalt", "sapphire", "sky", "denim", "periwinkle", "cerulean", "azure", "blueberry", "powder"}:
        max_blue_hue = 280.0 if (tokens & {"violet", "indigo"}) else 265.0
        if not (180.0 <= hue <= max_blue_hue and b >= g - 6 and b > r):
            return _autocorrect(f"expected blue shade (hue 180-265°, B > R), got hue={hue:.0f}°")
        return normalized

    # Green family
    if tokens & {"green", "emerald", "mint", "sage", "olive", "moss", "forest", "pine", "lime", "leaf"}:
        if not (58.0 <= hue <= 180.0 and g >= b - 4 and g >= r - 14):
            return _autocorrect(f"expected green hue, got hue={hue:.0f}°")
        return normalized

    # Yellow / gold family
    if tokens & {"yellow", "gold", "golden", "lemon", "butter", "buttercream", "canary"}:
        if not (32.0 <= hue <= 72.0 and r > b and g > b):
            return _autocorrect(f"expected warm yellow/gold hue, got hue={hue:.0f}°")
        return normalized

    # Red / burgundy / pink / coral / berry family
    if tokens & {"red", "crimson", "scarlet", "burgundy", "oxblood", "maroon", "wine", "ruby", "coral", "rose", "pink", "blush", "berry", "salmon"}:
        if not ((hue <= 32.0 or hue >= 295.0) and r > g - 4 and r >= b - 14):
            return _autocorrect(f"expected red/rose/burgundy hue, got hue={hue:.0f}°")
        return normalized

    # Purple / violet / plum / lavender family
    if tokens & {"purple", "violet", "plum", "aubergine", "lavender", "lilac", "magenta", "mauve", "eggplant", "amethyst"}:
        if not (240.0 <= hue <= 342.0 and b > g - 4 and r > g - 12):
            return _autocorrect(f"expected purple/plum/lavender hue, got hue={hue:.0f}°")
        return normalized

    # Achromatic neutrals (when no chromatic keyword matched)
    if tokens & {"white", "silver", "grey", "gray", "charcoal", "black", "pewter", "graphite"}:
        if chroma > 0.28:
            return _autocorrect(f"neutral shade has high chroma ({chroma:.2f})")

    return normalized


HexColor = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$", description="Hex color in #RRGGBB format.")]


class ColorSwatch(BaseModel):
    """Named color swatch with a 6-digit hex code and concise 1-line styling note."""

    name: str = Field(..., min_length=1, max_length=60, description="Descriptive color name.")
    hex: str = Field(..., description="6-digit hex code in #RRGGBB format.")
    note: str = Field(
        default="",
        max_length=140,
        description="Short 1-line styling note (why it flatters or why it clashes with the user's undertone).",
    )

    @field_validator("hex")
    @classmethod
    def validate_hex(cls, value: str) -> str:
        try:
            return _normalize_hex(value)
        except ValueError:
            return str(value).strip()

    @model_validator(mode="after")
    def validate_name_matches_hex(self) -> "ColorSwatch":
        self.hex = resolve_swatch_hex(self.name, self.hex)
        return self


class FabricSwatch(BaseModel):
    """Recommended fabric with a representative swatch hex code."""

    name: str = Field(..., min_length=1, max_length=60, description="Fabric or texture name.")
    hex: str = Field(..., description="Representative fabric swatch hex code in #RRGGBB format.")

    @field_validator("hex")
    @classmethod
    def validate_hex(cls, value: str) -> str:
        return _normalize_hex(value)


class FeatureProfile(BaseModel):
    """Observed personal coloring and structural features."""

    undertone: str = Field(..., min_length=1, description="Skin undertone (e.g., 'Cool', 'Warm', 'Neutral-Warm').")
    contrast: str = Field(..., min_length=1, description="Overall facial/hair/eye contrast (e.g., 'High Contrast').")
    face_shape: str = Field(..., min_length=1, description="Observed face shape (e.g., 'Oval', 'Soft Square').")
    hair_eye_summary: str = Field(..., min_length=1, description="Concise hair and eye color/depth summary.")
    build_estimate: str = Field(
        ...,
        min_length=1,
        description="Upper-body shoulder, neck, and frame proportion note inferred from the front-facing selfie.",
    )


class AnalysisResult(BaseModel):
    """Strict infographic-style report returned by POST /api/analyze."""

    is_valid_face: bool = Field(
        ...,
        description=(
            "true ONLY if a real human face is clearly visible, front-facing (or near front-facing), "
            "unobstructed (no masks, hands, or heavy shadows covering skin), and well-lit enough to accurately "
            "read skin undertone, hair, and eye color. false for landscapes, objects, documents, pets, blank/black "
            "screens, heavily blurred/pixelated faces, extreme color filters, or faces turned completely away."
        ),
    )
    rejection_reason: str | None = Field(
        default=None,
        description=(
            "If is_valid_face is false, a specific, helpful user-facing error message explaining what went wrong. "
            "Null when is_valid_face is true."
        ),
    )
    season: str = Field(default="", description="12-season color type (e.g., 'Deep Winter').")
    tags: list[str] = Field(
        default_factory=list,
        description="Exactly 3 concise trait tags when is_valid_face is true (e.g., ['Cool', 'Deep', 'High Contrast']).",
    )
    features: FeatureProfile | None = None
    what_this_means: list[str] = Field(
        default_factory=list,
        description="Exactly 3 short bullet points explaining the seasonal result when is_valid_face is true.",
    )
    best_palette_hex: list[str] = Field(
        default_factory=list,
        description="Exactly 12 harmonious #RRGGBB hex codes when is_valid_face is true.",
    )
    dark_colors: list[ColorSwatch] = Field(
        default_factory=list,
        description="Exactly 5 dark anchor colors ({ name, hex, note }) when is_valid_face is true.",
    )
    light_colors: list[ColorSwatch] = Field(
        default_factory=list,
        description="Exactly 5 light/accent colors ({ name, hex, note }) when is_valid_face is true.",
    )
    versatile_colors: list[ColorSwatch] = Field(
        default_factory=list,
        description="Exactly 5 everyday versatile colors ({ name, hex, note }) when is_valid_face is true.",
    )
    colors_to_avoid: list[ColorSwatch] = Field(
        default_factory=list,
        description="Exactly 5 unflattering colors to avoid ({ name, hex, note }) when is_valid_face is true.",
    )
    clothing_types: list[str] = Field(
        default_factory=list,
        description="Exactly 4 flattering garment/silhouette recommendations when is_valid_face is true.",
    )
    best_fabrics: list[FabricSwatch] = Field(
        default_factory=list,
        description="Exactly 5 recommended fabrics with swatch hex codes when is_valid_face is true.",
    )
    accessories: list[str] = Field(
        default_factory=list,
        description="Exactly 5 flattering accessory recommendations when is_valid_face is true.",
    )
    fashion_tips: list[str] = Field(
        default_factory=list,
        description="Exactly 4 actionable styling rules when is_valid_face is true.",
    )
    final_verdict: str = Field(
        default="",
        description="One punchy summary sentence when is_valid_face is true.",
    )

    @field_validator("best_palette_hex")
    @classmethod
    def validate_palette_hexes(cls, values: list[str]) -> list[str]:
        return [_normalize_hex(item) for item in values]

    @model_validator(mode="after")
    def validate_report_when_face_is_valid(self) -> "AnalysisResult":
        if not self.is_valid_face:
            if not (self.rejection_reason and self.rejection_reason.strip()):
                self.rejection_reason = (
                    "No clear human face detected. Please upload or capture a well-lit, front-facing selfie."
                )
            return self

        self.rejection_reason = None
        if not self.season.strip():
            raise ValueError("season must be non-empty when is_valid_face is true.")
        if self.features is None:
            raise ValueError("features must be provided when is_valid_face is true.")
        if not self.final_verdict.strip():
            raise ValueError("final_verdict must be non-empty when is_valid_face is true.")

        expected_lengths = {
            "tags": 3,
            "what_this_means": 3,
            "best_palette_hex": 12,
            "dark_colors": 5,
            "light_colors": 5,
            "versatile_colors": 5,
            "colors_to_avoid": 5,
            "clothing_types": 4,
            "best_fabrics": 5,
            "accessories": 5,
            "fashion_tips": 4,
        }
        for field_name, required_len in expected_lengths.items():
            value = getattr(self, field_name)
            if len(value) != required_len:
                raise ValueError(
                    f"Field '{field_name}' must contain exactly {required_len} items, got {len(value)}."
                )
        return self
