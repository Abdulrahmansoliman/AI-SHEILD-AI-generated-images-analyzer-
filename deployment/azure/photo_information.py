"""Display-only EXIF/XMP information from the original upload. No detector inputs."""
from __future__ import annotations

import hashlib
from html import escape
from pathlib import Path

from src.ai_shield_provenance import extract_metadata

ABSENT = "No camera or editing information was found. This is common with screenshots and images shared through social platforms."
UNAVAILABLE = "Photo information could not be read. The model analysis is unaffected."
NOTE = ("Recorded fields can be changed or removed. Missing EXIF and editing-software names "
        "do not establish AI generation. Photo information does not affect the AI score.")
TIMEOUT_SECONDS = 5
MAX_BYTES = 20 * 1024 * 1024
FIELDS = {
    "Camera / device": {"Make", "Model", "CameraModelName", "DeviceManufacturer", "DeviceModelName"},
    "Lens": {"LensMake", "LensModel", "Lens"},
    "Capture date (as recorded)": {"DateTimeOriginal", "DateCreated", "OffsetTimeOriginal", "SubSecTimeOriginal"},
    "Editing software": {"Software", "CreatorTool", "ProcessingSoftware"},
}
TECHNICAL = {"ExposureTime", "FNumber", "ISO", "FocalLength", "FocalLengthIn35mmFormat",
             "ExposureProgram", "ExposureCompensation", "Flash", "WhiteBalance", "ColorSpace",
             "Orientation", "ExifImageWidth", "ExifImageHeight", "ImageWidth", "ImageHeight",
             "CreateDate", "ModifyDate", "MetadataDate", "OffsetTime", "OffsetTimeDigitized"}
ALLOWED = set().union(*FIELDS.values(), TECHNICAL)


def safe_text(value):
    # Keep both the report and HTML bounded, and exclude control characters.
    return "".join(c for c in str(value)[:1000] if c.isprintable()).strip()


def public_photo(metadata):
    status = metadata.get("status")
    if status not in {"present", "absent"}:
        return {"status": "unavailable", "message": UNAVAILABLE, "fields": {}, "details": {}, "note": NOTE}
    # Allowlist excludes GPS, serial numbers, filesystem paths, thumbnails,
    # arbitrary XMP histories and C2PA references, even from nested metadata.
    tags = {safe_text(k): safe_text(v) for k, v in metadata.get("raw_tags", {}).items()
            if k.rsplit(":", 1)[-1] in ALLOWED and "GPS" not in k.upper()
            and (k.split(":", 1)[0] in {"File", "IFD0", "IFD1", "ExifIFD", "SubIFD", "InteropIFD", "XMP"}
                 or k.startswith("XMP-"))
            and isinstance(v, (str, int, float)) and safe_text(v)}
    fields = {label: {k: v for k, v in tags.items() if k.rsplit(":", 1)[-1] in names
                     and v.casefold() not in {"n/a", "unknown", "none", "undefined"}}
              for label, names in FIELDS.items()}
    dates = fields["Capture date (as recorded)"]
    if any(k.rsplit(":", 1)[-1] == "DateTimeOriginal" for k in dates):
        fields["Capture date (as recorded)"] = {k: v for k, v in dates.items() if k.rsplit(":", 1)[-1] != "DateCreated"}
    fields = {k: v for k, v in fields.items() if v}
    return {"status": "present" if fields else "absent", "fields": fields,
            "details": tags, "message": "" if fields else ABSENT, "note": NOTE}


def read_photo(image, workspace, revision):
    """Cache per session and content; fail open without modifying the upload."""
    digest = None
    try:
        path = Path(image)
        if not 0 < path.stat().st_size <= MAX_BYTES:
            return public_photo({"status": "unavailable"})
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        cached = workspace.cached_photo(revision, digest)
        if cached is not None:
            return cached
        photo = public_photo(extract_metadata(path, include_gps=False, timeout_seconds=TIMEOUT_SECONDS))
        photo["original_sha256"] = digest
        workspace.cache_photo(revision, digest, photo)
        return photo
    except Exception:
        # Metadata is optional. Do not expose tool stderr or private file paths.
        photo = public_photo({"status": "unavailable"})
        if digest is not None:
            photo["original_sha256"] = digest
            workspace.cache_photo(revision, digest, photo)
        return photo


def photo_html(photo):
    if not photo:
        return ""
    rows = "".join(f'<div><dt>{escape(label)}</dt><dd>{escape(" · ".join(dict.fromkeys(tags.values())))}</dd></div>'
                   for label, tags in photo["fields"].items())
    body = f'<dl class="photo-fields">{rows}</dl>' if rows else f'<p>{escape(photo["message"])}</p>'
    details = "".join(f'<div><dt>{escape(k)}</dt><dd>{escape(v)}</dd></div>' for k, v in photo["details"].items())
    if details:
        body += f'<details class="photo-details"><summary>View details</summary><dl>{details}</dl></details>'
    return ('<details class="photo-information"><summary>Photo information</summary>'
            f'{body}<p class="photo-note">{escape(NOTE)}</p></details>')
