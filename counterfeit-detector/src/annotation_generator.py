# """
# Auto-generates YOLO format annotations for security feature detection training.

# HOW THIS WORKS:
#   Uses the currency_layouts.py region ratios (derived from RBI documentation)
#   to place initial bounding boxes on every training image. These are
#   APPROXIMATE annotations — good enough to bootstrap training, but you
#   should verify/correct them in CVAT or Roboflow before final training.

#   Tool recommendation: Roboflow (roboflow.com) — free tier supports
#   up to 10,000 images, has a browser-based annotation editor, and
#   exports directly to YOLOv8 format. Upload your training images,
#   import these auto-generated labels as a starting point, then
#   correct any misaligned boxes.

# OUTPUT FORMAT (YOLO):
#   For each image at data/raw/{split}/{denomination}/{filename}.jpg,
#   creates data/yolo_dataset/{split}/labels/{denomination}_{filename}.txt
#   with lines: class_id cx cy w h (all normalised 0-1)

# CLASSES:
#   0: security_thread
#   1: microprint_zone
#   2: serial_number      (covers both serial panels — two boxes per image)
#   3: identification_mark
#   4: latent_image
# """

# import os
# import shutil
# from pathlib import Path
# from PIL import Image

# from currency_layouts import DENOM_LAYOUTS, RegionBox

# # ── Class definitions ─────────────────────────────────────────────────────────
# CLASSES = [
#     "security_thread",
#     "microprint_zone",
#     "serial_number",
#     "identification_mark",
#     "latent_image",
# ]
# CLASS_TO_ID = {c: i for i, c in enumerate(CLASSES)}

# # Map layout region names → YOLO class names
# # serial_top_left and serial_bottom_right both map to class "serial_number"
# REGION_TO_CLASS = {
#     "security_thread":    "security_thread",
#     "microprint_zone":    "microprint_zone",
#     "serial_top_left":    "serial_number",
#     "serial_bottom_right":"serial_number",
#     "identification_mark":"identification_mark",
#     "latent_image":       "latent_image",
# }

# SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}
# EXCLUDE_CLASSES = {"2000", "Background"}  # 2000 withdrawn; Background has no features


# def region_to_yolo(box: RegionBox) -> tuple:
#     """Convert RegionBox (x_min, y_min, x_max, y_max ratios) to YOLO (cx, cy, w, h) ratios."""
#     cx = (box.x_min + box.x_max) / 2
#     cy = (box.y_min + box.y_max) / 2
#     w  = box.x_max - box.x_min
#     h  = box.y_max - box.y_min
#     return round(cx, 6), round(cy, 6), round(w, 6), round(h, 6)


# def generate_label_for_image(denomination: str) -> list[str]:
#     """
#     Returns YOLO annotation lines for one note image of the given denomination.
#     All boxes are derived from the layout ratios — same for every image of
#     that denomination since the security features are in fixed positions.
#     """
#     layout = DENOM_LAYOUTS.get(str(denomination))
#     if layout is None:
#         return []

#     lines = []
#     for region_name, box in layout.items():
#         class_name = REGION_TO_CLASS.get(region_name)
#         if class_name is None:
#             continue
#         class_id = CLASS_TO_ID[class_name]
#         cx, cy, w, h = region_to_yolo(box)
#         lines.append(f"{class_id} {cx} {cy} {w} {h}")

#     return lines


# def build_yolo_dataset(
#     source_root: Path,
#     output_root: Path,
#     splits: list[str] = None,
# ):
#     """
#     Walks source_root/{split}/{denomination}/*.jpg, generates YOLO labels,
#     and copies images + labels into the YOLOv8-compatible structure:

#         output_root/
#             images/train/  *.jpg
#             images/val/    *.jpg
#             labels/train/  *.txt
#             labels/val/    *.txt
#             currency_features.yaml

#     Args:
#         source_root: path to your dataset root (the folder containing
#                      training/, validation/ subfolders)
#         output_root: where to write the YOLO dataset
#         splits:      list of split names to process
#     """
#     splits = splits or ["training", "validation"]
#     split_map = {"training": "train", "validation": "val", "test": "test"}

#     # Create output dirs
#     for split in splits:
#         yolo_split = split_map.get(split, split)
#         (output_root / "images" / yolo_split).mkdir(parents=True, exist_ok=True)
#         (output_root / "labels" / yolo_split).mkdir(parents=True, exist_ok=True)

#     total_images = 0
#     total_labels = 0

#     for split in splits:
#         yolo_split = split_map.get(split, split)
#         split_dir  = source_root / split

#         if not split_dir.exists():
#             print(f"WARNING: {split_dir} not found, skipping.")
#             continue

#         for denom_dir in sorted(split_dir.iterdir()):
#             if not denom_dir.is_dir():
#                 continue
#             denomination = denom_dir.name
#             if denomination in EXCLUDE_CLASSES:
#                 print(f"  Skipping {denomination} (excluded)")
#                 continue

#             annotation_lines = generate_label_for_image(denomination)
#             if not annotation_lines:
#                 print(f"  WARNING: No layout found for denomination '{denomination}', skipping.")
#                 continue

#             img_files = [f for f in denom_dir.iterdir()
#                          if f.suffix.lower() in SUPPORTED_EXTS]

#             for img_path in img_files:
#                 # Unique filename: denom_originalname to avoid collisions
#                 safe_name = f"{denomination}_{img_path.stem}"

#                 # Copy image
#                 dst_img = output_root / "images" / yolo_split / f"{safe_name}{img_path.suffix}"
#                 shutil.copy2(img_path, dst_img)

#                 # Write label
#                 dst_lbl = output_root / "labels" / yolo_split / f"{safe_name}.txt"
#                 dst_lbl.write_text("\n".join(annotation_lines))

#                 total_images += 1
#                 total_labels += 1

#             print(f"  {split}/{denomination}: {len(img_files)} images → {len(annotation_lines)} boxes each")

#     # Write YAML config for YOLOv8 training
#     yaml_content = f"""# YOLOv8 dataset config — Indian Currency Security Features
# path: {output_root.resolve()}
# train: images/train
# val:   images/val

# nc: {len(CLASSES)}
# names: {CLASSES}

# # NOTE: Annotations were auto-generated from RBI-documented region ratios.
# # Verify/correct boxes in Roboflow or CVAT before final training.
# # Recommend spending 1-2 hours adjusting boxes on 50-100 images per denomination.
# """
#     (output_root / "currency_features.yaml").write_text(yaml_content)

#     print(f"\nDone: {total_images} images, {total_labels} label files")
#     print(f"YAML config: {output_root / 'currency_features.yaml'}")
#     print(f"\nNEXT STEP: Open Roboflow or CVAT, import these images + labels,")
#     print(f"verify the boxes align with actual security features, correct any")
#     print(f"misaligned boxes, then export back in YOLOv8 format.")
#     return output_root


# if __name__ == "__main__":
#     # Run from counterfeit-detector/src/
#     base = Path(__file__).resolve().parent.parent
#     source = base / "data" / "Indian currency dataset v1"
#     output = base / "data" / "yolo_dataset"

#     if not source.exists():
#         print(f"Dataset not found at {source}")
#         print("Update the 'source' path to point to your dataset root")
#     else:
#         build_yolo_dataset(source, output)

"""
Generates YOLO annotations for both FRONT and BACK note images.

Dataset structure expected:
    data/raw/Indian currency dataset v1/
        training/
            10/   *.jpg   (mixed front+back — we auto-label side from filename if possible,
                           otherwise assign all as 'front' and you correct in Roboflow)
            ...

Output:
    data/yolo_dataset_v2/
        images/train/front/   *.jpg
        images/train/back/    *.jpg
        images/val/front/     *.jpg
        images/val/back/      *.jpg
        labels/train/front/   *.txt
        labels/train/back/    *.txt
        labels/val/front/     *.txt
        labels/val/back/      *.txt
        currency_features_v2.yaml

NOTE ON ANNOTATION WORKFLOW:
  The auto-generated boxes are starting points derived from RBI layout ratios.
  For best YOLO performance, you should manually verify and correct these in Roboflow:
    1. Upload images to roboflow.com (free account)
    2. Import these auto-generated labels as starting annotations
    3. Correct any misaligned boxes (~1-2 hours for 240 images)
    4. Export as YOLOv8 format and replace this dataset

  For the 10 FRONT + 10 BACK per denomination approach:
    - Pick 10 front-facing images per denomination from your training set
    - Pick 10 back-facing images per denomination
    - Annotate FRONT images with FRONT_FEATURES classes only
    - Annotate BACK images with BACK_FEATURES classes only
"""

import os
import shutil
from pathlib import Path
from PIL import Image

from currency_layouts import (
    FRONT_LAYOUTS, BACK_LAYOUTS, CLASS_TO_ID,
    FRONT_FEATURES, BACK_FEATURES
)

SUPPORTED_EXTS   = {".jpg", ".jpeg", ".png", ".bmp"}
EXCLUDE_CLASSES  = {"2000", "Background"}
SPLITS           = {"training": "train", "validation": "val"}


def region_to_yolo(box, is_second_serial=False) -> tuple:
    cx = (box.x_min + box.x_max) / 2
    cy = (box.y_min + box.y_max) / 2
    w  = box.x_max - box.x_min
    h  = box.y_max - box.y_min
    return round(cx, 6), round(cy, 6), round(w, 6), round(h, 6)


def make_front_labels(denomination: str) -> list[str]:
    layout = FRONT_LAYOUTS.get(str(denomination), {})
    lines  = []
    for feat, box in layout.items():
        if feat not in CLASS_TO_ID:
            continue
        cls_id       = CLASS_TO_ID[feat]
        cx, cy, w, h = region_to_yolo(box)
        lines.append(f"{cls_id} {cx} {cy} {w} {h}")

    # Add second serial number box (bottom-right)
    from currency_layouts import _SERIAL_BOTTOM_RIGHT, RegionBox
    serial_id = CLASS_TO_ID.get("serial_number")
    if serial_id is not None:
        cx, cy, w, h = region_to_yolo(_SERIAL_BOTTOM_RIGHT)
        lines.append(f"{serial_id} {cx} {cy} {w} {h}")

    return lines


def make_back_labels(denomination: str) -> list[str]:
    layout = BACK_LAYOUTS.get(str(denomination), {})
    lines  = []
    for feat, box in layout.items():
        if feat not in CLASS_TO_ID:
            continue
        cls_id       = CLASS_TO_ID[feat]
        cx, cy, w, h = region_to_yolo(box)
        lines.append(f"{cls_id} {cx} {cy} {w} {h}")
    return lines


def build_yolo_dataset_v2(
    source_root: Path,
    output_root: Path,
    front_per_denom: int = 10,
    back_per_denom:  int = 10,
):
    """
    Selects front_per_denom images per denomination and labels them as FRONT,
    and back_per_denom images and labels them as BACK.

    Since your dataset doesn't have explicit front/back labels, this script:
      - Takes the FIRST front_per_denom images from each denom folder → FRONT
      - Takes the NEXT back_per_denom images → BACK
      - You should then correct any mislabelled images in Roboflow

    This is a starting point — manual verification in Roboflow is the key step.
    """
    from currency_layouts import ALL_CLASSES

    for split_src, split_dst in SPLITS.items():
        for side in ["front", "back"]:
            (output_root / "images" / split_dst / side).mkdir(parents=True, exist_ok=True)
            (output_root / "labels" / split_dst / side).mkdir(parents=True, exist_ok=True)

    total_front = total_back = 0

    for split_src, split_dst in SPLITS.items():
        split_dir = source_root / split_src
        if not split_dir.exists():
            continue

        for denom_dir in sorted(split_dir.iterdir()):
            if not denom_dir.is_dir():
                continue
            denomination = denom_dir.name
            if denomination in EXCLUDE_CLASSES:
                continue

            img_files = sorted([
                f for f in denom_dir.iterdir()
                if f.suffix.lower() in SUPPORTED_EXTS
            ])

            front_imgs = img_files[:front_per_denom]
            back_imgs  = img_files[front_per_denom:front_per_denom + back_per_denom]

            front_labels = make_front_labels(denomination)
            back_labels  = make_back_labels(denomination)

            for imgs, labels, side, counter_ref in [
                (front_imgs, front_labels, "front", None),
                (back_imgs,  back_labels,  "back",  None),
            ]:
                for img_path in imgs:
                    safe_name = f"{denomination}_{img_path.stem}"

                    dst_img = output_root / "images" / split_dst / side / f"{safe_name}{img_path.suffix}"
                    dst_lbl = output_root / "labels" / split_dst / side / f"{safe_name}.txt"

                    shutil.copy2(img_path, dst_img)
                    dst_lbl.write_text("\n".join(labels))

                if side == "front":
                    total_front += len(imgs)
                    print(f"  {split_src}/{denomination}/FRONT: {len(imgs)} images, {len(front_labels)} boxes each")
                else:
                    total_back += len(imgs)
                    print(f"  {split_src}/{denomination}/BACK:  {len(imgs)} images, {len(back_labels)} boxes each")

    # Write YAML — YOLOv8 trains on combined front+back
    yaml_path = output_root / "currency_features_v2.yaml"
    yaml_content = f"""# YOLOv8 dataset — Indian Currency Security Features (Front + Back)
path: {output_root.resolve()}
train: images/train
val:   images/val

nc: {len(ALL_CLASSES)}
names: {ALL_CLASSES}

# Front classes (IDs 0-6):  security features on obverse
# Back classes  (IDs 7-10): visible features on reverse
#
# IMPORTANT: Before training, verify boxes in Roboflow.
# Upload images + labels, correct misaligned boxes,
# then export as YOLOv8 format and replace this dataset.
"""
    yaml_path.write_text(yaml_content)

    print(f"\nTotal: {total_front} front images, {total_back} back images")
    print(f"YAML: {yaml_path}")
    print(f"\nNEXT STEP: Open roboflow.com, upload {output_root}/images/")
    print("Import labels from {output_root}/labels/ as starting annotations")
    print("Correct misaligned boxes, export as YOLOv8 format")


if __name__ == "__main__":
    base   = Path(__file__).resolve().parent.parent
    source = base / "data" / "currency_clean"
    output = base / "data" / "yolo_dataset_final"

    if not source.exists():
        print(f"Dataset not found at {source}")
    else:
        build_yolo_dataset_v2(source, output, front_per_denom=10, back_per_denom=10)