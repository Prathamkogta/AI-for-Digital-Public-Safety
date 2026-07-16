# """
# Reference layout of security features on Mahatma Gandhi New Series banknotes,
# based on RBI's official published feature descriptions (rbi.org.in).

# Coordinates are expressed as RATIOS (0.0-1.0) of note width/height so they
# work regardless of the captured image's resolution. Ratios below are
# approximate, based on the documented relative position of each feature on
# the obverse (front) of the note:

#     - Security thread: vertical strip, left-of-center, running top to bottom
#     - Microprint zone: small text block, lower-left area, near bleed lines
#     - Serial number panels: TWO panels -- top-left (small-to-large) and
#       bottom-right (small-to-large), both fluorescent/UV-sensitive
#     - Identification mark (tactile, for visually impaired): right-center,
#       shape varies by denomination (circle=500, horiz. rectangle=2000,
#       triangle=100, H-mark=200)
#     - Latent image: left of Gandhi portrait, denomination numeral visible
#       at 45 degrees

# IMPORTANT CALIBRATION NOTE:
# These ratios are derived from RBI's textual feature descriptions, not from
# pixel-measured note scans. Before training Stage 2 (RegionalAuthenticityScorer),
# visually verify the crops on a handful of real note images: print/display
# a known-genuine note image, run `visualize_regions()` below, and check the
# crop boxes actually land on the thread/microprint/serial areas. Adjust the
# ratios in DENOM_LAYOUTS if they're off -- note designs differ slightly in
# proportion across denominations, and scan/photo cropping varies dataset to
# dataset.
# """

# from dataclasses import dataclass
# from PIL import Image, ImageDraw


# @dataclass
# class RegionBox:
#     # ratios relative to (width, height) of the note image, 0.0-1.0
#     x_min: float
#     y_min: float
#     x_max: float
#     y_max: float


# # Layout ratios per denomination. All Mahatma Gandhi New Series notes share
# # a similar overall design grammar (portrait right-center, thread left of
# # portrait, microprint lower-left, serial panels top-left + bottom-right),
# # so a shared template works across denominations with minor adjustment for
# # notes that are wider (e.g. 2000 is the widest at 166mm vs 500's 150mm).
# _DEFAULT_LAYOUT = {
#     "security_thread": RegionBox(0.42, 0.10, 0.50, 0.85),
#     "microprint_zone": RegionBox(0.08, 0.55, 0.30, 0.75),
#     "serial_top_left": RegionBox(0.06, 0.08, 0.22, 0.18),
#     "serial_bottom_right": RegionBox(0.74, 0.78, 0.95, 0.92),
#     "identification_mark": RegionBox(0.85, 0.40, 0.97, 0.60),
#     "latent_image": RegionBox(0.55, 0.30, 0.65, 0.55),
# }

# # Rs 2000 notes withdrawn from circulation by RBI in May 2023 — not included
# DENOM_LAYOUTS = {
#     "10":  dict(_DEFAULT_LAYOUT),
#     "20":  dict(_DEFAULT_LAYOUT),
#     "50":  dict(_DEFAULT_LAYOUT),
#     "100": dict(_DEFAULT_LAYOUT),
#     "200": dict(_DEFAULT_LAYOUT),
#     "500": dict(_DEFAULT_LAYOUT),
# }

# # UV-reactive features per RBI documentation -- used ONLY for the reference
# # overlay shown to the officer/teller, never claimed as a model prediction
# # since no public dataset contains genuine UV-light captures.
# UV_REACTIVE_FEATURES = {
#     "10":  ["serial_top_left", "serial_bottom_right"],
#     "20":  ["serial_top_left", "serial_bottom_right"],
#     "50":  ["serial_top_left", "serial_bottom_right"],
#     "100": ["serial_top_left", "serial_bottom_right", "identification_mark"],
#     "200": ["serial_top_left", "serial_bottom_right", "identification_mark"],
#     "500": ["serial_top_left", "serial_bottom_right", "identification_mark"],
# }


# def crop_region(image: Image.Image, region: RegionBox) -> Image.Image:
#     w, h = image.size
#     box = (
#         int(region.x_min * w),
#         int(region.y_min * h),
#         int(region.x_max * w),
#         int(region.y_max * h),
#     )
#     return image.crop(box)


# def get_all_regions(image: Image.Image, denomination: str) -> dict:
#     """Returns {region_name: cropped PIL.Image} for the given note image."""
#     layout = DENOM_LAYOUTS.get(str(denomination), _DEFAULT_LAYOUT)
#     return {name: crop_region(image, box) for name, box in layout.items()}


# def visualize_regions(image: Image.Image, denomination: str) -> Image.Image:
#     """
#     Draws the region boxes on a copy of the note image -- use this to
#     sanity-check / calibrate ratios against real note photos before
#     training Stage 2. Returns an annotated copy; does not modify input.
#     """
#     annotated = image.copy().convert("RGB")
#     draw = ImageDraw.Draw(annotated)
#     w, h = annotated.size
#     layout = DENOM_LAYOUTS.get(str(denomination), _DEFAULT_LAYOUT)

#     colors = {
#         "security_thread": (255, 0, 0),
#         "microprint_zone": (0, 200, 0),
#         "serial_top_left": (0, 100, 255),
#         "serial_bottom_right": (0, 100, 255),
#         "identification_mark": (255, 165, 0),
#         "latent_image": (200, 0, 200),
#     }

#     for name, region in layout.items():
#         box = (
#             int(region.x_min * w),
#             int(region.y_min * h),
#             int(region.x_max * w),
#             int(region.y_max * h),
#         )
#         draw.rectangle(box, outline=colors.get(name, (255, 255, 255)), width=3)
#         draw.text((box[0] + 2, box[1] + 2), name, fill=colors.get(name, (255, 255, 255)))

#     return annotated

"""
RBI-documented security feature layout for Mahatma Gandhi New Series notes.
ALL_CLASSES order matches your Roboflow data.yaml (alphabetical):
['colour_shift_numeral', 'heritage_motif', 'identification_mark', 'language_panel',
 'latent_image', 'microprint', 'portrait_intaglio', 'security_thread',
 'serial_number', 'swachh_bharat_logo', 'year_of_printing']
"""

from dataclasses import dataclass
from PIL import Image, ImageDraw

# ── Class list — ORDER MUST MATCH YOUR data.yaml EXACTLY ─────────────────────
ALL_CLASSES = [
    'colour_shift_numeral',   # 0  — FRONT
    'heritage_motif',         # 1  — BACK
    'identification_mark',    # 2  — FRONT
    'language_panel',         # 3  — BACK
    'latent_image',           # 4  — FRONT
    'microprint',             # 5  — FRONT
    'portrait_intaglio',      # 6  — FRONT
    'security_thread',        # 7  — FRONT
    'serial_number',          # 8  — FRONT
    'swachh_bharat_logo',     # 9  — BACK
    'year_of_printing',       # 10 — BACK
]

CLASS_TO_ID = {c: i for i, c in enumerate(ALL_CLASSES)}
ID_TO_CLASS = {i: c for i, c in enumerate(ALL_CLASSES)}

FRONT_FEATURES = [
    'colour_shift_numeral',
    'identification_mark',
    'latent_image',
    'microprint',
    'portrait_intaglio',
    'security_thread',
    'serial_number',
]

BACK_FEATURES = [
    'heritage_motif',
    'language_panel',
    'swachh_bharat_logo',
    'year_of_printing',
]

# Front weights sum to 1.0
FRONT_WEIGHTS = {
    'security_thread':      0.30,
    'serial_number':        0.20,
    'latent_image':         0.15,
    'identification_mark':  0.15,
    'microprint':           0.10,
    'portrait_intaglio':    0.05,
    'colour_shift_numeral': 0.05,
}

# Back weights sum to 1.0
BACK_WEIGHTS = {
    'heritage_motif':    0.45,
    'language_panel':    0.25,
    'year_of_printing':  0.15,
    'swachh_bharat_logo':0.15,
}

FRONT_COMBINED_WEIGHT = 0.65
BACK_COMBINED_WEIGHT  = 0.35
THRESHOLD_GENUINE     = 80.0
THRESHOLD_MODERATE    = 60.0


@dataclass
class RegionBox:
    x_min: float
    y_min: float
    x_max: float
    y_max: float


_DEFAULT_FRONT_LAYOUT = {
    'security_thread':      RegionBox(0.40, 0.08, 0.48, 0.92),
    'latent_image':         RegionBox(0.55, 0.30, 0.65, 0.70),
    'identification_mark':  RegionBox(0.84, 0.38, 0.96, 0.62),
    'serial_number':        RegionBox(0.05, 0.06, 0.25, 0.18),
    'microprint':           RegionBox(0.30, 0.20, 0.55, 0.40),
    'portrait_intaglio':    RegionBox(0.48, 0.15, 0.80, 0.85),
    'colour_shift_numeral': RegionBox(0.72, 0.72, 0.95, 0.90),
}

_SERIAL_BOTTOM_RIGHT = RegionBox(0.74, 0.78, 0.95, 0.92)

_DEFAULT_BACK_LAYOUT = {
    'heritage_motif':    RegionBox(0.25, 0.10, 0.90, 0.75),
    'language_panel':    RegionBox(0.02, 0.12, 0.22, 0.88),
    'year_of_printing':  RegionBox(0.02, 0.80, 0.20, 0.95),
    'swachh_bharat_logo':RegionBox(0.24, 0.78, 0.55, 0.95),
}

FRONT_LAYOUTS = {d: dict(_DEFAULT_FRONT_LAYOUT) for d in ["10","20","50","100","200","500"]}
BACK_LAYOUTS  = {d: dict(_DEFAULT_BACK_LAYOUT)  for d in ["10","20","50","100","200","500"]}

UV_REACTIVE_FEATURES = {
    "10":  ["serial_number"],
    "20":  ["serial_number"],
    "50":  ["serial_number"],
    "100": ["serial_number", "identification_mark", "security_thread"],
    "200": ["serial_number", "identification_mark", "security_thread"],
    "500": ["serial_number", "identification_mark", "security_thread", "colour_shift_numeral"],
}


def get_front_regions(image: Image.Image, denomination: str) -> dict:
    layout = FRONT_LAYOUTS.get(str(denomination), _DEFAULT_FRONT_LAYOUT)
    W, H   = image.size
    return {
        name: image.crop((int(b.x_min*W), int(b.y_min*H), int(b.x_max*W), int(b.y_max*H)))
        for name, b in layout.items()
    }


def get_back_regions(image: Image.Image, denomination: str) -> dict:
    layout = BACK_LAYOUTS.get(str(denomination), _DEFAULT_BACK_LAYOUT)
    W, H   = image.size
    return {
        name: image.crop((int(b.x_min*W), int(b.y_min*H), int(b.x_max*W), int(b.y_max*H)))
        for name, b in layout.items()
    }


def visualize_regions(image: Image.Image, denomination: str, side: str = "front") -> Image.Image:
    annotated = image.copy().convert("RGB")
    draw      = ImageDraw.Draw(annotated)
    W, H      = annotated.size

    layout = (
        FRONT_LAYOUTS.get(str(denomination), _DEFAULT_FRONT_LAYOUT)
        if side == "front" else
        BACK_LAYOUTS.get(str(denomination), _DEFAULT_BACK_LAYOUT)
    )

    colors = {
        'security_thread':      (255, 50,  50),
        'latent_image':         (180, 50,  220),
        'identification_mark':  (255, 165, 0),
        'serial_number':        (50,  100, 255),
        'microprint':           (50,  200, 50),
        'portrait_intaglio':    (0,   200, 200),
        'colour_shift_numeral': (255, 220, 0),
        'heritage_motif':       (220, 80,  80),
        'language_panel':       (80,  160, 255),
        'year_of_printing':     (160, 220, 80),
        'swachh_bharat_logo':   (255, 140, 80),
    }

    for name, box in layout.items():
        x1 = int(box.x_min*W); y1 = int(box.y_min*H)
        x2 = int(box.x_max*W); y2 = int(box.y_max*H)
        color = colors.get(name, (255,255,255))
        draw.rectangle([x1,y1,x2,y2], outline=color, width=3)
        label = name.replace("_"," ")
        tb    = draw.textbbox((x1, max(0,y1-16)), label)
        draw.rectangle(tb, fill=color)
        draw.text((x1, max(0,y1-16)), label, fill=(255,255,255))

    return annotated


if __name__ == "__main__":
    # Calibration helper -- point this at a real note image you have
    # locally (NOT included in this repo) to visually verify region boxes.
    import sys

    if len(sys.argv) < 3:
        print("Usage: python currency_layouts.py <image_path> <denomination>")
        print("Example: python currency_layouts.py sample_500.jpg 500")
        sys.exit(0)

    img_path, denom = sys.argv[1], sys.argv[2]
    img = Image.open(img_path)
    annotated = visualize_regions(img, denom)
    out_path = f"region_check_{denom}.png"
    annotated.save(out_path)
    print(f"Saved annotated region preview to {out_path}")
    print("Inspect it and adjust ratios in DENOM_LAYOUTS if boxes are misaligned.")
