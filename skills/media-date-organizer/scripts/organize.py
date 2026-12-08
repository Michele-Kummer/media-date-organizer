#!/usr/bin/env python3
"""
organize.py — read photo and video metadata (EXIF, MOV mvhd, HEIC TIFF) and
sort files by real Date Taken.

Every run is a dry run unless --apply is given: each phase that writes,
converts, moves, renames or deletes files lists what it would do (WOULD
WRITE, WOULD MOVE, ...) and changes nothing. Check the list, then run the
same command again with --apply to make the changes. Phases that only report
run the same either way. --dry-run is still accepted and means the default.

Phases (several can be given on one command line; they run in a fixed order
and a summary of every phase's counts and problems is printed at the end):
    --all               Shorthand for --fix-extensions --move-junk
                        --move-incomplete --fill-blanks --convert-png
                        --sync-timestamps. Add --quarantine-ads, --apply-moves
                        or --flatten to include those too.
    --fix-extensions    Rename every photo and video whose extension does not
                        match its content, read from its first bytes (a HEIC
                        photo named IMG_1.PNG becomes IMG_1.HEIC). Knows PNG,
                        JPEG, HEIC, MOV/MP4/M4V, 3GP, M2TS, MPEG, WMV, AVI,
                        GIF, WEBP, TIFF and BMP. A name already taken is a
                        COLLISION and the file keeps its name. Looks in the
                        root folder and every subfolder.
    --move-junk         Move every Windows thumbnail cache (Thumbs.db,
                        ehthumbs.db, ehthumbs_vista.db; matched by whole
                        name, so photos with "thumb" in the name are safe)
                        and every .AAE file in the root folder and every
                        subfolder straight into a "_junk" folder inside the
                        root, with no subfolders (a name already there gets
                        a _<subfolder-name> suffix: Thumbs_2020-01-01.db;
                        if that is taken too, the file stays and is listed
                        as a COLLISION). AAE files are the
                        edit-instruction sidecars iPhones export next to a
                        photo; they hold no image and nothing on Windows
                        reads them. Also moves macOS "._" sidecars
                        (._IMG_0001.png beside IMG_0001.png), which a Mac
                        writes when copying to a non-Mac drive; a file is
                        only treated as one when its contents carry the
                        AppleDouble signature as well as the name. Also
                        moves .plist and .xmp files, and every file named as
                        a photo or video (IMG_E5239.JPG) whose content is
                        really plist, XMP or other XML text. Nothing
                        is deleted: look over _junk and delete it yourself.
                        Phone gallery thumbnails are left for
                        --move-thumbnails. --delete-junk is the old name for
                        this flag and still works (it moves too).
    --move-thumbnails   Optional; not part of --all. Move every phone gallery
                        thumbnail (a JPEG named only by a number, such as
                        1234.jpg, at most 1024 pixels on its long side, with
                        no camera Make or Model) that already has a Date
                        Taken straight into a "_thumbnails" folder inside the
                        root, with no subfolders. An import can bring a
                        phone's thumbnail cache along, and a thumbnail may be
                        the only copy left of a photo, so compare them with
                        your photos before deleting any. Run it after
                        --fill-blanks: a thumbnail with no Date Taken yet is
                        left where it is and listed, so it keeps its folder's
                        date. Nothing is deleted. Also moves backup
                        thumbnails: a picture no larger than that, with no
                        camera info, named as a thumbnail
                        (IMG_1234_thumb.jpg, thumb_IMG_1234.jpg,
                        IMG_1234.thumb.jpg, tn_IMG_1234.jpg) or kept in a
                        thumbnail folder (.thumbnails, Thumbs), and thumbnail
                        cache files from iPhone backups (F1019_1.ithmb) and
                        Android (.thumbdata3--1967290299), which hold no
                        date and move as they are.
    --move-screenshots  Optional; not part of --all. Move every screenshot
                        (a PNG, JPEG or HEIC with no camera Make or Model,
                        named as phones and computers name screenshots, such
                        as Screenshot_20231220-142355.png, Screenshot (12).png
                        or Screen Shot 2023-12-20 at 2.23.55 PM.png, or
                        tagged "Screenshot" in EXIF UserComment or XMP, as
                        iPhone screenshots named IMG_1234.PNG are) that
                        already has a Date Taken straight into a
                        "_screenshots" folder inside the root, with no
                        subfolders. One with no Date Taken yet is left where
                        it is and listed. Nothing is deleted.
    --sort-pictures     Shorthand for --move-screenshots --move-thumbnails.
    --read-screenshots  Optional; not part of --all. Read the text in every
                        picture in "_screenshots" with the OCR built into
                        Windows, on this PC with no internet connection, and
                        save it in _screenshots/ScreenshotText.csv (name,
                        text, date read, size and modified time). A
                        screenshot already in that file and unchanged since
                        is skipped. One with no text gets an empty row; one
                        that cannot be read is listed as FAILED and tried
                        again next run. The screenshots are not changed or
                        moved. Run it after --move-screenshots.
    --categorize-screenshots
                        Optional; not part of --all. Move each screenshot in
                        "_screenshots" into a folder for its category inside
                        it, using the text --read-screenshots saved. The
                        categories are checked in this order, and one that
                        fits more than one goes into the first: Parenting,
                        SelfHelp, Food, Coupons, TextMessages, Health,
                        LooksLikePhoto, SecurityCamera, Weather, and
                        FacebookPosts. Most are found by words in the text;
                        LooksLikePhoto and SecurityCamera also look at the
                        picture. One that fits none stays in _screenshots
                        (UNCATEGORIZED); one not read yet stays (LEFT). A
                        name already taken in the category folder is a
                        COLLISION and the file stays. Nothing is deleted.
                        Run it after --read-screenshots.
    --audit             Audit dates: scan and write audit XLSX; make no
                        changes. Photos and videos are found in the root and
                        every subfolder at any depth. --report-only is the old
                        name for this flag and still works.
    --fill-blanks       Write DateTimeOriginal into EXIF for JPEG/PNG files that
                        are missing Date Taken. Uses a date embedded in the
                        filename (e.g. 2023-12-20_<id>-main.jpg,
                        IMG_20231220_142355.jpg) first, then the containing
                        folder's YYYY-MM-DD name at 12:00:00. The file's
                        modified time is never used — it is usually the import
                        time. JPEGs are rewritten without re-encoding. HEIC
                        and video files are written with exiftool when it is
                        installed, else flagged. Empty (0-byte) files are
                        skipped and counted. Photos and videos are found in
                        the root and every subfolder at any depth.
                        Videos (MOV/MP4/M4V/3GP) with a blank Media Created
                        get their date from the filename first; else the
                        nearest containing folder whose name holds a full
                        date (2019-08-30, 11-11-2019) at 12:00:00. A folder
                        name holding only a year ("2014") is not used; such
                        videos are listed as skipped. The time is
                        taken as local time and stored as UTC, so Explorer
                        shows it unchanged.
    --convert-png       Re-encode PNG files as JPEG at quality 95, preserving
                        EXIF. Leaves originals in place. PNGs with any
                        transparent pixels are skipped and stay PNG, as are
                        "-overlay" PNGs (Snapchat caption layers). A PNG that
                        cannot be read as a picture is reported, counted as
                        read-failed and left alone; the rest still convert.
    --convert-bmp       Not part of --all (add it to include it). Re-encode BMP
                        files as JPEG at quality 95. BMP has no field for a
                        date, so Explorer can never show one; the JPEG is
                        given the Date Taken --fill-blanks would write (the
                        date in the filename, else the folder's date at
                        12:00:00). Runs before --fill-blanks. A .bmp that is
                        really another format, or holds transparent pixels,
                        is left alone and reported. Leaves originals in
                        place for Cleanup-Pictures.ps1.
    --convert-webp      Not part of --all (add it to include it). Re-encode
                        WebP files (saved from web pages and messaging apps)
                        as JPEG at quality 95. A WebP's own Date Taken is
                        kept; one with none is given the date --fill-blanks
                        would write (the date in the filename, else the
                        folder's date at 12:00:00). Animated WebPs and ones
                        with transparent pixels stay WebP and are reported.
                        Once the JPEG is confirmed to be the same picture
                        (same size, pixels within 1%), the WebP moves
                        straight into a "_converted" folder inside the root
                        instead of being deleted. Runs before --fill-blanks.
    --apply-moves       Not part of --all (add it to include it). Move files
                        whose Date Taken does not match their current
                        folder name into a sibling folder named for the real
                        date. A file with no Date Taken or Media Created is
                        not moved, but in a YYYY-MM-DD folder it gets a
                        _<folder-date> suffix, unless its name holds a date
                        already, so the folder's date survives in the name.
                        A suffix is never added to a file that has a date
                        and never stripped from any file. Extensions are
                        left exactly as they are, case included; correcting
                        them is --fix-extensions's job. Works at any depth:
                        Trip/2019-08-30/x.jpg taken on the 31st moves to
                        Trip/2019-08-31. A file loose in the root is never
                        moved out of it.
    --compare-collisions
                        Report only; not part of --all. For every file
                        --apply-moves skips as a COLLISION (its name is
                        already taken in the folder for its real date),
                        compare it byte for byte with the file holding that
                        name and list the pair as IDENTICAL or DIFFERENT, with
                        both sizes and dates. Also covers --flatten: a file
                        it renamed with a _<date-taken> suffix, or left in
                        its subfolder, because its name was taken in the
                        root. Nothing is moved or deleted.
    --visual-compare    Report only; not part of --all. Compare the pixels of each pair of possible
                        duplicates and report DUPLICATE, DIFFERENT or UNSURE
                        with a confidence level (high, medium, low) and the
                        measured difference. Pairs are the collisions above
                        plus files in one folder that share a name and differ
                        only in extension (IMG_1.jpg / IMG_1.png). Byte-
                        identical pairs are IDENTICAL with no comparison
                        needed. A photo is compared as one picture, a video
                        by four frames and its length. Runs entirely on this
                        computer; videos need ffmpeg (pip install
                        "imageio-ffmpeg>=0.5"). The confidence level gets its own
                        column in the audit workbook's Run log. Nothing is
                        moved or deleted.
    --sync-timestamps   Set each file's "Date Created" to its EXIF Date Taken,
                        and its "Date Modified" too BUT only for files that
                        appear to be unedited (EXIF ModifyDate equals
                        DateTimeOriginal and no editor-software tag is
                        present). An edited file keeps its Date Modified and
                        is counted as created-only-edited. Date Created is
                        only settable on Windows; elsewhere just Date
                        Modified is synced, and edited files are skipped.
                        Files are found in the root and every subfolder at
                        any depth. A file whose times already match (within
                        2 seconds) is left alone and counted as
                        already-synced.
    --flatten           Move every file that has a Date Taken or Media Created
                        out of its subfolder, at any depth, and up into the
                        root folder itself, then move the subfolders left
                        empty into _empty_folders (nothing is deleted there).
                        Only dated folders (2022-02-14, Aug 19 2023), scratch
                        folders (a name holding the word Temp, Junk, Delete,
                        Weird, Review, New folder, DCIM, Camera, Unsorted,
                        To Sort, Misc, Download(s) or Import(s/ed), or a
                        camera folder such as 100APPLE, not starting with an
                        underscore)
                        and every folder below a scratch folder
                        (Temp\\5) are flattened. Any other folder (Emma,
                        Hawaii, Wedding) is left as it is and listed as KEPT
                        (named folder), with everything inside it. Files
                        with no Date Taken or Media Created stay where they are
                        (the folder name may be the only record of their date),
                        so their folders survive. A name already taken in the
                        root gets a _<date-taken> suffix. Exception: inside the
                        _ads folder every file moves up from its subfolder into
                        _ads itself, with or without a Date Taken (a name clash
                        gets a _<subfolder-name> suffix). The same holds when
                        the root is an _ads folder itself
                        (--root E:\\Pictures\\2020\\_ads) or a folder inside
                        one (--root E:\\Pictures\\_ads\\2022), and for files in
                        subfolders at any depth inside _ads. Camcorder videos
                        (.m2ts, .mts) and older MPEG, Windows Media and AVI
                        videos (.mpg, .mpeg, .wmv, .avi), which no other phase handles, are moved
                        too, going by the date in the filename
                        (20180116122434), else by the date in the subfolder
                        name (2018-01-16, 7-17-2014), which is then appended
                        to the filename; ones with neither, or holding no
                        data, stay. A file's .modd/.moff sidecars
                        move with it. A .modd/.moff in the root or one of its
                        subfolders whose file is not beside it is moved into
                        _junk (not deleted). Ends with an OPPOSITE TYPE line: how many
                        files of the less common kind the root itself then
                        holds (videos in a photo folder, or photos in a video
                        folder), also counted as videos-in-photo-folder or
                        photos-in-video-folder.
    --find-plists       Report only; not part of --all. Lists every file
                        named as a photo or video (IMG_E5239.JPG) whose
                        content is really plist, XMP or other XML text: an
                        iPhone .AAE edit file or an XMP sidecar saved under a
                        picture's name. Searches the root and every
                        subfolder, holding folders included. --move-junk
                        moves such files into _junk; every other phase
                        leaves them where they are and reports them as NOT
                        MEDIA, instead of failing on them or giving them a
                        date suffix. This report moves, renames and deletes
                        nothing.
    --opposite-type     Report only; not part of --all. Give the folder that
                        holds the year folders as --root (D:\\Videos, not
                        D:\\Videos\\2014). Lists every photo filed among the
                        videos, or video among the photos, then a count for
                        each year folder (2014, "2013 West") and a total.
                        Whichever kind the root holds more of decides what
                        it is. Each year folder is searched at every depth;
                        _ads and _incomplete are not counted. A root with no
                        year folders is reported as one folder. Nothing is
                        moved or deleted.
    --other-year        Report only; not part of --all. Lists every photo and
                        video whose Date Taken (Media Created for a video)
                        is in a different year from the year folder it is
                        filed in (OTHER YEAR (2019): ...), then a count, split
                        by year, and how many have no Date Taken. --root is
                        a year folder (D:\\Pictures\\2020) or the folder
                        holding the year folders. Searches every depth;
                        _ads and _incomplete are not counted.
                        Cleanup-Pictures.ps1 runs it last. Nothing is
                        moved or deleted.
    --final-check       Not part of --all. Give the folder that holds the
                        year folders as --root. For each year folder,
                        reports what the other phases left behind: files
                        still in an _ads folder (IN ADS), files still in an
                        _incomplete folder (INCOMPLETE), files still in a
                        _junk folder (IN JUNK), phone thumbnails still in a
                        _thumbnails folder (IN THUMBNAILS), converted WebPs
                        still in a _converted folder (IN CONVERTED), photos among videos
                        or videos among photos (as --opposite-type lists
                        them), subfolders still there after --flatten (NOT
                        FLATTENED, with how many files each holds; a named
                        folder --flatten leaves alone on purpose is listed as
                        NAMED FOLDER instead), name
                        collisions --flatten met (COLLISION, one line per
                        pair, saying whether the two files are identical or
                        different and whether the file was renamed with a
                        date or left in its subfolder) and audit
                        workbooks (AUDIT FILE). Ends with one line per year
                        folder and a FINAL CHECK total. A root with no year
                        folders is reported as one folder. Its one change:
                        an audit workbook not yet named for its folder and
                        media type is renamed so that it is
                        (2014/media_audit_2026-10-07.xlsx becomes
                        2014_videos_media_audit_2026-10-07.xlsx). Nothing
                        else is moved, renamed or deleted.
    --quarantine-ads    Move ad images and videos straight into an _ads folder
                        inside the root, with no subfolders, for the user to
                        review and delete. An ad with no Date Taken gets the
                        date of the nearest dated folder above it appended to
                        its name (2022-02-14/ad.png -> _ads/ad_2022-02-14.png),
                        unless its name holds a date already; if that name is
                        taken, it is a COLLISION and the ad stays. Any other
                        name clash gets a _<subfolder-name> suffix, as in
                        _junk. Given the
                        folder that holds the year folders (--root
                        E:\\Pictures), an ad in a year folder goes into that
                        year's own _ads instead
                        (2022/Temp/ad.png -> 2022/_ads/ad.png). Each move
                        is listed as <from> -> <to>. Ads already in an _ads
                        folder at any depth are not moved again. A file is an
                        ad only if BOTH hold:
                        its name is a UUID
                        (0c4cda27-b4cc-4e92-a446-d6b780f24a64), a 9-character
                        hex id plus a number (bed51b94a_1595), gmsnet plus an
                        optional number (gmsnet2), news_images%2F plus a number
                        (news_images%2F1714658759372), UnityAdsCache- plus a
                        64-character hex hash, a 24-character hex id plus
                        parts joined by - or _
                        (54ac2fda0a6755305200011c-b30-600,
                        55d58970f6cd4574f635d6e3_568-1443241239), a name
                        holding pixel dimensions
                        and ending in ___ plus a 6-character id
                        (Update_Now_Video_V2_720x1280_15s___fudxlv), or, for
                        videos only, 20 lowercase letters and digits
                        (32129eda9b8e718c5277, vuyyzy0brvod5gcaocnv), a
                        32-character hex hash, or a name ending
                        -<width>x<height>-Q2 or -<width>x<height>-h264-Q2; AND
                        it carries no camera info (EXIF Make/Model for a photo,
                        a device-make tag for a video). Name matches that do
                        have camera info are kept and listed. Looks in the root
                        folder and every subfolder. Nothing is deleted.
    --move-incomplete   Move incomplete media files straight into an
                        "_incomplete" folder inside the root, with no
                        subfolders. Each gets the date of the nearest dated
                        folder above it appended to its name, as an undated
                        ad does (2018-08-19/clip.mp4 ->
                        _incomplete/clip_2018-08-19.mp4). A file is
                        incomplete if it is 0 bytes, nothing but null bytes,
                        a phone transfer stub (a small MTP property list
                        left under the photo's name, with no picture in it),
                        or a video with no video header (a stub or truncated
                        copy that no player can open): the remains of a
                        failed copy or transfer. Looks in the root folder and
                        every subfolder. Nothing is deleted. An existing
                        "_no-image-data" folder from earlier versions is
                        folded into "_incomplete", flat. --flatten leaves the
                        folder alone. --move-no-data is the old name for this
                        flag and still works.

Every run appends what it reported to the "Run log" and "Run counts" sheets
of the audit workbook, dry runs included, so the workbook is a history of
everything done to the folder. It is
<root folder name>_<photos|videos>_media_audit_<date>.xlsx in the root
(2014_videos_media_audit_2026-10-07.xlsx), <date> being the day of the run
and photos or videos whichever kind the root holds more of: runs on the
same day share a workbook, a new day starts a new one. Close it in Excel
before running, or the run cannot be recorded.

Dependencies: Python 3.9+, Pillow 10.0+ (`pip install "pillow>=10.0"`) and,
for the audit workbook, openpyxl 3.1+ (`pip install "openpyxl>=3.1"`).
Scanning works without openpyxl — the XLSX step is skipped with a clear
message if it's missing. exiftool is optional:
when present (on PATH, or in winget's default folder) --fill-blanks uses it
for HEIC and video files. Install with `winget install OliverBetz.ExifTool`.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import filecmp
import io
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import traceback
from collections import Counter
from typing import Optional

if sys.version_info < (3, 9):
    sys.exit(f"Python 3.9 or later is needed; this is {sys.version.split()[0]}")

try:
    from PIL import Image, ImageChops, ImageStat
    from PIL.PngImagePlugin import PngInfo
    HAS_PIL = True
except ImportError:
    HAS_PIL = False
    print('WARNING: Pillow is not installed. Install with: pip install "pillow>=10.0"', file=sys.stderr)


# ---------------- Format detection ----------------

# ftyp brands, the four bytes after 'ftyp'. A HEIF image sequence (an iPhone
# burst) uses the hev* brands. The MP4 list holds the brands cameras and
# phones write; any other brand (AVIF, M4A audio, ...) is not named.
_HEIF_BRANDS = (b'heic', b'heix', b'mif1', b'msf1', b'hevc', b'hevx', b'heim', b'heis')
_MP4_BRANDS = (b'mp41', b'mp42', b'isom', b'iso2', b'iso4', b'iso5', b'iso6',
               b'avc1', b'mmp4', b'MSNV', b'XAVC')


def detect_type(path: str) -> Optional[str]:
    """Return the canonical lowercase extension (with dot) or None. A file
    whose container brand is not known (an AVIF photo) is None, not .mp4."""
    try:
        with open(path, 'rb') as f:
            h = f.read(16)
    except OSError:
        return None
    if len(h) < 12:
        return None
    if h[:8] == b'\x89PNG\r\n\x1a\n':
        return '.png'
    if h[:3] == b'\xff\xd8\xff':
        return '.jpg'
    if h[:4] == b'GIF8':
        return '.gif'
    if h[:2] == b'BM':
        return '.bmp'
    if h[:4] in (b'II*\x00', b'MM\x00*'):
        return '.tif'
    if h[4:8] == b'ftyp':
        brand = h[8:12]
        if brand in _HEIF_BRANDS:
            return '.heic'
        if brand == b'qt  ':
            return '.mov'
        if brand in _MP4_BRANDS:
            return '.mp4'
        if brand.startswith(b'M4V'):
            return '.m4v'
        if brand.startswith(b'3g2'):
            return '.3g2'
        if brand.startswith(b'3g'):
            return '.3gp'
        return None
    if h[:4] == b'RIFF' and h[8:12] == b'WEBP':
        return '.webp'
    return None


def not_media_kind(path: str) -> Optional[str]:
    """Return 'plist', 'binary plist', 'XMP' or 'XML' when a file named as a
    photo or video is really a text sidecar: an iPhone .AAE edit file (a
    plist) or an XMP file saved under a picture's name. None for anything
    else, real photos and videos included (they never start with '<')."""
    if detect_type(path) is not None:
        return None
    try:
        with open(path, 'rb') as f:
            head = f.read(1024)
    except OSError:
        return None
    if head.startswith(b'bplist'):
        return 'binary plist'
    text = head.lstrip(b'\xef\xbb\xbf \t\r\n')
    if not text.startswith(b'<'):
        return None
    if b'<plist' in text or b'DOCTYPE plist' in text:
        return 'plist'
    if b'x:xmpmeta' in text or b'<?xpacket' in text or b'adobe:ns:meta' in text:
        return 'XMP'
    return 'XML' if text.startswith(b'<?xml') else None


def _report_not_media(label: str, kind: str, counts: Counter) -> None:
    """Report a text sidecar named as a photo or video and count it. It is
    left where it is for --move-junk to set aside in _junk."""
    counts['not-media'] += 1
    ext = pathlib.Path(label).suffix
    print(f"NOT MEDIA ({kind} file named {ext}, left for --move-junk): {label}", file=sys.stderr)


# ---------------- Date Taken extraction ----------------

def _heic_dates(path: str) -> dict:
    """Return {DateTimeOriginal, DateTimeDigitized, DateTime, Software, Make,
    Model} strings found in a HEIC/HEIF file's embedded TIFF/EXIF block."""
    out = {}
    with open(path, 'rb') as f:
        data = f.read()
    for pat, endian in ((b'II*\x00', '<'), (b'MM\x00*', '>')):
        start = 0
        while True:
            i = data.find(pat, start)
            if i < 0:
                break
            start = i + 1
            try:
                ifd0 = struct.unpack(endian + 'I', data[i + 4:i + 8])[0]
                nentries = struct.unpack(endian + 'H', data[i + ifd0:i + ifd0 + 2])[0]
                if not (0 < nentries < 200):
                    continue
                for k in range(nentries):
                    e = i + ifd0 + 2 + k * 12
                    tag, typ, cnt = struct.unpack(endian + 'HHI', data[e:e + 8])
                    val_off = struct.unpack(endian + 'I', data[e + 8:e + 12])[0]
                    if tag == 0x0132 and typ == 2 and cnt < 32:
                        out['DateTime'] = data[i + val_off:i + val_off + cnt].rstrip(b'\x00').decode('ascii', 'replace')
                    if tag == 0x0131 and typ == 2 and cnt < 128:
                        out['Software'] = data[i + val_off:i + val_off + cnt].rstrip(b'\x00').decode('ascii', 'replace')
                    if tag in (0x010F, 0x0110) and typ == 2 and 4 < cnt < 128:
                        out['Make' if tag == 0x010F else 'Model'] = data[i + val_off:i + val_off + cnt].rstrip(b'\x00').decode('ascii', 'replace')
                    if tag == 0x8769:
                        sn = struct.unpack(endian + 'H', data[i + val_off:i + val_off + 2])[0]
                        for kk in range(sn):
                            se = i + val_off + 2 + kk * 12
                            stag, styp, scnt = struct.unpack(endian + 'HHI', data[se:se + 8])
                            svo = struct.unpack(endian + 'I', data[se + 8:se + 12])[0]
                            if stag == 0x9003 and styp == 2 and scnt < 32:
                                out['DateTimeOriginal'] = data[i + svo:i + svo + scnt].rstrip(b'\x00').decode('ascii', 'replace')
                            if stag == 0x9004 and styp == 2 and scnt < 32:
                                out['DateTimeDigitized'] = data[i + svo:i + svo + scnt].rstrip(b'\x00').decode('ascii', 'replace')
                if out:
                    return out
            except Exception:
                continue
    return out


# A Date Taken some apps write when they have no date: 1904-01-01 00:00:00
# is time zero for QuickTime and classic Mac dates. Windows frame grabs
# (VideoCapture_*.jpg) carry it. It is read as blank, so the date in the
# filename or folder name is used instead.
PLACEHOLDER_DATES = (datetime.datetime(1904, 1, 1, 0, 0, 0),)


def _parse_exif_dt(s: str) -> Optional[datetime.datetime]:
    """Parse an EXIF "YYYY:MM:DD HH:MM:SS" date. Returns None when it is
    missing, unreadable or a placeholder (PLACEHOLDER_DATES)."""
    if not s:
        return None
    try:
        dt = datetime.datetime.strptime(s.strip(), "%Y:%m:%d %H:%M:%S")
    except (ValueError, AttributeError, TypeError):
        return None
    return None if dt in PLACEHOLDER_DATES else dt


def _local_timestamp(dt: datetime.datetime) -> float:
    """POSIX timestamp of a naive local datetime, for any year from 1601.
    datetime.timestamp() asks the C library for the local time zone, and on
    Windows that library rejects dates before 1970 (OSError: [Errno 22]).
    Windows itself stores file times back to 1601, so an earlier date is
    shifted forward by whole 28-year cycles (which keep the weekdays and
    leap years lined up) to find the time zone offset, then shifted back."""
    try:
        return dt.timestamp()
    except (OSError, OverflowError, ValueError):
        pass
    cycles = (1972 - dt.year) // 28 + 1
    try:
        shifted = dt.replace(year=dt.year + 28 * cycles)
    except ValueError:
        # 29 February in a year with no leap day 28 years on (1700, 1800, 1900)
        shifted = (dt - datetime.timedelta(days=1)).replace(year=dt.year + 28 * cycles) + datetime.timedelta(days=1)
    return shifted.timestamp() - (shifted - dt).total_seconds()


def _utc_to_local(dt: datetime.datetime) -> datetime.datetime:
    """Convert a naive UTC datetime to naive local time."""
    return dt.replace(tzinfo=datetime.timezone.utc).astimezone().replace(tzinfo=None)


def _mp4_header_atoms(path: str) -> Optional[bytes]:
    """Return the bytes of a video's top-level moov, meta and udta atoms,
    which hold its dates and device tags, skipping over the media data so a
    large video is not read in full. None if no moov atom can be reached."""
    out = b''
    found_moov = False
    with open(path, 'rb') as f:
        total = os.fstat(f.fileno()).st_size
        pos = 0
        while pos + 8 <= total:
            f.seek(pos)
            hdr = f.read(8)
            if len(hdr) < 8:
                break
            size, kind = struct.unpack('>I4s', hdr)
            hlen = 8
            if size == 1:  # 64-bit size follows the type
                ext = f.read(8)
                if len(ext) < 8:
                    break
                size = struct.unpack('>Q', ext)[0]
                hlen = 16
            elif size == 0:  # atom runs to the end of the file
                size = total - pos
            if size < hlen:
                break
            if kind in (b'moov', b'meta', b'udta'):
                out += hdr + f.read(size - hlen)
                found_moov = found_moov or kind == b'moov'
            pos += size
    return out if found_moov else None


def _mp4_times(path: str) -> dict:
    """Return {creation_time, modification_time} from the mvhd atom, plus
    {camera} when the file carries a device-make tag. The atom stores UTC;
    the times are returned in local time, which is what Windows Explorer
    shows as "Media created"."""
    out = {}
    data = _mp4_header_atoms(path)
    if data is None:
        # No moov atom found by walking the file: search all of it
        with open(path, 'rb') as f:
            data = f.read()
    for marker in (b'com.apple.quicktime.make', b'\xa9mak', b'com.android.manufacturer'):
        if marker in data:
            out['camera'] = marker.decode('latin-1')
            break
    i = data.find(b'mvhd')
    if i < 0:
        return out
    p = data[i + 4:]
    try:
        if p[0] == 1:
            ct = struct.unpack('>Q', p[4:12])[0]
            mt = struct.unpack('>Q', p[12:20])[0]
        else:
            ct = struct.unpack('>I', p[4:8])[0]
            mt = struct.unpack('>I', p[8:12])[0]
        epoch = datetime.datetime(1904, 1, 1)
        for key, v in (('creation_time', ct), ('modification_time', mt)):
            dt = epoch + datetime.timedelta(seconds=v)
            if dt.year > 1970:
                out[key] = _utc_to_local(dt)
    except Exception:
        pass
    return out


def _pil_meta(path: str) -> dict:
    """Return {DateTimeOriginal, DateTime, Software, Make, Model} from an
    image via Pillow."""
    out = {}
    if not HAS_PIL:
        return out
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            v = exif.get_ifd(0x8769).get(0x9003)
            if v:
                out['DateTimeOriginal'] = v
            v = exif.get(0x0132)
            if v:
                out['DateTime'] = v
            v = exif.get(0x0131)
            if v:
                out['Software'] = v
            v = exif.get(0x010F)
            if v:
                out['Make'] = v
            v = exif.get(0x0110)
            if v:
                out['Model'] = v
    except Exception:
        pass
    return out


def _camera(d: dict) -> Optional[str]:
    """Join EXIF Make and Model into one string, or None if both are blank."""
    parts = [str(d.get(k) or '').strip('\x00 ') for k in ('Make', 'Model')]
    return ' '.join(p for p in parts if p) or None


def read_metadata(path: str, ftype: str) -> dict:
    """Return a normalized dict of {date_taken, modify_time, software, camera}."""
    out = {'date_taken': None, 'modify_time': None, 'software': None, 'camera': None}
    if ftype == '.heic':
        d = _heic_dates(path)
        out['date_taken'] = (_parse_exif_dt(d.get('DateTimeOriginal'))
                             or _parse_exif_dt(d.get('DateTimeDigitized')))
        out['modify_time'] = _parse_exif_dt(d.get('DateTime'))
        out['software'] = d.get('Software')
        out['camera'] = _camera(d)
    elif ftype in VIDEO_EXTS:
        d = _mp4_times(path)
        out['date_taken'] = d.get('creation_time')
        out['modify_time'] = d.get('modification_time')
        out['camera'] = d.get('camera')
    elif ftype in ('.png', '.jpg', '.jpeg', '.tif', '.tiff'):
        d = _pil_meta(path)
        if not d and ftype in ('.tif', '.tiff'):
            # TIFF variants Pillow cannot open: walk the TIFF structure directly
            d = _heic_dates(path)
        out['date_taken'] = _parse_exif_dt(d.get('DateTimeOriginal'))
        out['modify_time'] = _parse_exif_dt(d.get('DateTime'))
        out['software'] = d.get('Software')
        out['camera'] = _camera(d)
    elif ftype == '.webp':
        out['camera'] = _camera(_pil_meta(path))
    return out


# ---------------- Core workflow ----------------

VIDEO_EXTS = ('.mov', '.mp4', '.m4v', '.3gp', '.3g2')

MEDIA_EXTS = {'.png', '.jpg', '.jpeg', '.heic', '.heif', *VIDEO_EXTS,
              '.tif', '.tiff', '.gif', '.bmp', '.webp'}

# Folder inside root, or inside each year folder, that --quarantine-ads moves
# ad images into. Every phase ignores it, at any depth.
QUARANTINE_DIR = '_ads'

# Folder inside root that --move-incomplete moves empty, null-filled and
# headerless files into. Every phase ignores it.
INCOMPLETE_DIR = '_incomplete'

# What INCOMPLETE_DIR was called before it also took headerless videos.
# --move-incomplete folds it into INCOMPLETE_DIR; every phase ignores it.
LEGACY_NO_DATA_DIR = '_no-image-data'

# Folder inside root that --flatten (and Cleanup-Pictures.ps1) moves the
# folders it leaves empty into, keeping their path, instead of deleting them.
# Every phase ignores it.
EMPTY_FOLDERS_DIR = '_empty_folders'

# Folder inside root that --move-junk (and --flatten, for Sony sidecars whose
# file is gone) moves junk files straight into, with no subfolders, instead
# of deleting them. Every phase ignores it.
JUNK_DIR = '_junk'

# Folder inside root that --move-junk moves phone gallery thumbnails into,
# with no subfolders. Kept apart from _junk: a thumbnail can be the only copy
# left of a photo deleted from the phone. Every phase ignores it.
THUMBNAILS_DIR = '_thumbnails'

# Folder inside root that --move-screenshots moves screenshots into, with no
# subfolders, so they can be looked through apart from the photos. Every
# phase ignores it.
SCREENSHOTS_DIR = '_screenshots'
# File inside _screenshots that --read-screenshots saves the text it read in
SCREENSHOT_TEXT_CSV = 'ScreenshotText.csv'

# Folder inside root that --convert-webp moves each WebP into, with no
# subfolders, once its JPEG is confirmed to be the same picture. Kept, not
# deleted, so the user can compare them. Every phase ignores it.
CONVERTED_DIR = '_converted'

HOLDING_DIRS = (QUARANTINE_DIR, INCOMPLETE_DIR, LEGACY_NO_DATA_DIR, EMPTY_FOLDERS_DIR, JUNK_DIR,
                THUMBNAILS_DIR, SCREENSHOTS_DIR, CONVERTED_DIR)


def _prune_holding(dirs: list) -> None:
    """Stop an os.walk from descending into the holding folders, at any
    depth: --quarantine-ads gives each year folder its own (2022/_ads)."""
    dirs[:] = [d for d in dirs if d not in HOLDING_DIRS]


def _flat_dest(holding: str, rel: str, claimed: set, undated: bool = False) -> Optional[str]:
    """Where a file at rel (relative to the folder it was found under) goes
    in the holding folder (_ads, _incomplete, _junk): straight into it, not
    into a copy of its subfolder path. A name already there, or claimed
    earlier in this run, gets a _<subfolder-name> suffix, as --flatten gives
    ads (2020-01-01/Thumbs.db -> Thumbs_2020-01-01.db). Returns None when
    that is taken too, or the file had no subfolder to name it after.
    undated is for a photo or video with no Date Taken: the date of the
    nearest folder above it is appended to its name instead, so the date
    survives leaving the folder (2018-08-19/clip.mp4 -> clip_2018-08-19.mp4),
    and only that name is tried. A name holding a date already, or a file
    with no dated folder above it, is treated as above."""
    name = os.path.basename(rel)
    folder = os.path.basename(os.path.dirname(rel))
    p = pathlib.Path(name)
    candidates = [name]
    dt = None
    if undated and _filename_date(p.stem) is None:
        dt = next((d for d in map(_folder_name_date, reversed(pathlib.Path(rel).parent.parts))
                   if d is not None), None)
    if dt is not None:
        candidates = [f"{p.stem}_{dt:%Y-%m-%d}{p.suffix}"]
    elif folder:
        candidates.append(f"{p.stem}_{folder}{p.suffix}")
    for n in candidates:
        dst = os.path.join(holding, n)
        if dst.lower() not in claimed and not os.path.lexists(dst):
            claimed.add(dst.lower())
            return dst
    return None


# AVCHD camcorder video, and the older MPEG, Windows Media and AVI video that
# cameras and phones saved before MP4. Not in MEDIA_EXTS: their dates cannot
# be read or written here, so only --flatten handles them, going by the
# filename date.
CAMCORDER_EXTS = ('.m2ts', '.mts', '.mpg', '.mpeg', '.wmv', '.avi')

# Index files Sony's import software writes next to a file, named
# <file name>.modd / <file name>.moff. --flatten moves them with their file.
SIDECAR_EXTS = ('.modd', '.moff')


# Folders that only hold photos until they are sorted. --flatten empties
# these, and every folder below them, as it does dated folders. Any other
# folder with no date in its name (a child's name, a trip, a wedding) is left
# as it is. Matched as a whole word or phrase, in any case: "Temp", "temp2",
# "To Delete", "To Review", "Weird ones", "New folder (2)", "Camera Roll" and
# "Downloads" match; "Template", "Attempt" and "Sorted" do not. A name
# starting with an underscore (_review, _duplicates) is a folder things were
# set aside in on purpose, so it never counts.
SCRATCH_WORDS = ('temp', 'junk', 'delete', 'weird', 'review', 'new folder', 'dcim', 'camera',
                 'unsorted', 'to sort', 'misc', 'download', 'downloads', 'import', 'imports', 'imported')
_SCRATCH_RE = re.compile(
    r'(?<![a-z])(?:' + '|'.join(w.replace(' ', r'[ _-]?') for w in SCRATCH_WORDS) + r')(?![a-z])',
    re.IGNORECASE)
# A camera's or phone's own folder inside DCIM, named by the DCF standard: 3
# digits from 100, then 5 letters, digits or underscores (100APPLE, 101ANDRO,
# 100MEDIA, 100_PANA, 100CANON)
_DCF_FOLDER_RE = re.compile(r'^[1-9]\d\d[a-z_][a-z0-9_]{4}$', re.IGNORECASE)


def is_scratch_folder(name: str) -> bool:
    """True for a folder that only holds photos until they are sorted (Temp,
    Junk, Delete, Weird, To Review, New folder, DCIM, 100APPLE, Camera,
    Unsorted, To Sort, Misc, Downloads, Import), so --flatten empties it."""
    return not name.startswith('_') and bool(_SCRATCH_RE.search(name) or _DCF_FOLDER_RE.match(name))


def _flatten_walk(root: str) -> tuple:
    """Return (folders, named) for --flatten. folders are the subfolders of
    root, at any depth, whose files --flatten moves up into root, each as
    (path relative to root with / separators, full path): a folder with a
    full date in its name (2022-02-14, Aug 19 2023), a scratch folder (see
    is_scratch_folder) and every folder below a scratch folder (Temp/5), or
    below a root that is one. named are the full paths of the other folders
    met (Emma, Hawaii, Wedding): they are left as they are and not looked
    into. Holding folders are skipped."""
    folders, named = [], []

    def visit(path: str, rel: str, scratch: bool) -> None:
        for d in sorted(os.listdir(path)):
            full = os.path.join(path, d)
            if not os.path.isdir(full) or d.lower() in HOLDING_DIRS:
                continue
            sub_rel = f"{rel}/{d}" if rel else d
            sub_scratch = scratch or is_scratch_folder(d)
            if sub_scratch or _folder_name_date(d) is not None:
                folders.append((sub_rel, full))
                visit(full, sub_rel, sub_scratch)
            else:
                named.append(full)

    visit(root, '', is_scratch_folder(os.path.basename(os.path.normpath(root))))
    return folders, named


def _iter_folder_files(folders: list, exts):
    """Yield (folder, filename, full_path) for every file with one of exts
    directly inside each of folders, given as _flatten_walk returns them."""
    for rel, fp in folders:
        for name in sorted(os.listdir(fp)):
            full = os.path.join(fp, name)
            if os.path.isfile(full) and pathlib.Path(name).suffix.lower() in exts:
                yield rel, name, full


def _nearest_folder_date(rel: str) -> Optional[datetime.datetime]:
    """The date in the name of the nearest folder in rel (a / separated
    path) that has one, or None: Temp/2022-02-14/5 gives 2022-02-14."""
    return next((d for d in map(_folder_name_date, reversed(rel.split('/'))) if d is not None), None)


# YYYY-MM-DD or YYYYMMDD, optionally followed by HHMMSS, not embedded in a
# longer run of digits (so "Snapchat-1234567890" does not match).
_NAME_DATE_RE = re.compile(
    r'(?<!\d)(\d{4})([-_.]?)(\d{2})\2(\d{2})'
    r'(?:[-_ T.]?(\d{2})[-_.]?(\d{2})[-_.]?(\d{2})(?![0-9A-Za-z]))?(?!\d)')


def _filename_date(stem: str) -> Optional[datetime.datetime]:
    """Return the first plausible date embedded in a filename stem, at the
    embedded time if there is one, else 12:00:00."""
    today = datetime.date.today()
    for m in _NAME_DATE_RE.finditer(stem):
        try:
            d = datetime.date(int(m[1]), int(m[3]), int(m[4]))
        except ValueError:
            continue
        if d.year < 1990 or d > today:
            continue
        if m[5]:
            try:
                return datetime.datetime.combine(d, datetime.time(int(m[5]), int(m[6]), int(m[7])))
            except ValueError:
                pass
        return datetime.datetime.combine(d, datetime.time(12, 0, 0))
    return None


def _fallback_date(name: str, folder: str) -> tuple:
    """Return (datetime, source) to use when Date Taken is blank: the date in
    the filename, else the date in the folder name at 12:00:00. The file's
    modified time is deliberately not consulted — imports reset it."""
    dt = _filename_date(pathlib.Path(name).stem)
    if dt is not None:
        return dt, 'filename'
    dt = _folder_name_date(folder)
    if dt is not None:
        return dt, 'folder'
    return None, None


# M-D-YYYY folder names, e.g. "11-11-2019", "1-30-2018" or "08.19.2026"
_FOLDER_MDY_RE = re.compile(r'(?<!\d)(\d{1,2})[-_. ](\d{1,2})[-_. ](\d{4})(?!\d)')

_MONTHS = {m: i for i, m in enumerate(
    ('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'), 1)}
_MONTH_WORD = r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?'
# "Aug 19 2026", "August 19, 2026", "aug-19-2026"
_FOLDER_MONTH_DY_RE = re.compile(
    r'(?<![a-z])' + _MONTH_WORD + r'[-_., ]+(\d{1,2})(?:st|nd|rd|th)?[-_., ]+(\d{4})(?!\d)', re.IGNORECASE)
# "19 Aug 2026", "19 August, 2026", "19-aug-2026"
_FOLDER_D_MONTH_Y_RE = re.compile(
    r'(?<!\d)(\d{1,2})(?:st|nd|rd|th)?[-_., ]+' + _MONTH_WORD + r'[-_., ]+(\d{4})(?!\d)', re.IGNORECASE)


def _plausible(y: int, m: int, d: int) -> Optional[datetime.date]:
    try:
        date = datetime.date(y, m, d)
    except ValueError:
        return None
    return date if 1990 <= date.year and date <= datetime.date.today() else None


def _folder_name_date(folder: str) -> Optional[datetime.datetime]:
    """Return the full date in a folder name at 12:00:00, or None. Accepts
    the forms _filename_date does (2019-08-30, 2019_08_30, 20190830, with or
    without a time after it, as in "2026-08-19 11-44-31"), M-D-YYYY
    (11-11-2019; read as D-M-YYYY only when the first number cannot be a
    month, as in 30-08-2019) and month names (Aug 19 2026, 19 August 2026).
    A folder name holding only a year ("2014") is not a date."""
    dt = _filename_date(folder)
    if dt is not None:
        return dt.replace(hour=12, minute=0, second=0)
    for m in _FOLDER_MDY_RE.finditer(folder):
        a, b, y = int(m[1]), int(m[2]), int(m[3])
        d = _plausible(y, a, b) or _plausible(y, b, a)
        if d:
            return datetime.datetime.combine(d, datetime.time(12, 0, 0))
    for m in _FOLDER_MONTH_DY_RE.finditer(folder):
        d = _plausible(int(m[3]), _MONTHS[m[1].lower()], int(m[2]))
        if d:
            return datetime.datetime.combine(d, datetime.time(12, 0, 0))
    for m in _FOLDER_D_MONTH_Y_RE.finditer(folder):
        d = _plausible(int(m[3]), _MONTHS[m[2].lower()], int(m[1]))
        if d:
            return datetime.datetime.combine(d, datetime.time(12, 0, 0))
    return None


def _video_fallback_date(name: str, folders: list) -> tuple:
    """Return (datetime, source) to use when a video's Media Created is
    blank. folders are the names of the folders containing the file, nearest
    first. Priority: the date in the filename; else the nearest folder whose
    name holds a full date. A folder name holding only a year ("2014",
    "2013 West") is not a date and is never used."""
    dt = _filename_date(pathlib.Path(name).stem)
    if dt is not None:
        return dt, 'filename'
    for folder in folders:
        dt = _folder_name_date(folder)
        if dt is not None:
            return dt, 'folder'
    return None, None


def scan(root: str) -> list:
    """Return a list of plan dicts for every photo and video in root and
    every subfolder at any depth, holding folders excepted. current_folder
    is the path from root with '/' between folders, '.' for root itself.

    A file is checked against the date in the name of the folder it sits in
    (root's own name for a file loose in root). One in the wrong folder moves
    to a sibling folder named for its date: Trip/2019-08-30/x.jpg taken on
    the 31st goes to Trip/2019-08-31. A file loose in root is never moved out
    of it; one whose date differs from a dated root is listed as
    'in-root-date-differs'. One that cannot be read (locked, or too large
    to read whole) is reported and listed as 'read-failed', and left alone."""
    rows = []
    for label, name, full, ftype, folders in _iter_media_deep(root):
        parts = folders[-2::-1]            # path from root, root's own name left off
        folder = '/'.join(parts) or '.'
        folder_dt = _folder_name_date(folders[0])
        folder_date = folder_dt.date() if folder_dt else None
        kind = not_media_kind(full)
        if kind:
            # Not a photo or video: never moved or given a date suffix
            rows.append({'current_folder': folder, 'current_name': name,
                         'detected_type': kind.upper(), 'date_taken': '',
                         'target_folder': folder, 'new_name': name, 'action': 'not-media'})
            continue
        try:
            meta = read_metadata(full, ftype)
        except (OSError, MemoryError) as e:
            # Locked by another program, or too large to read whole: listed
            # in the plan and left alone, and the scan goes on
            print(f"FAILED to read {label}: {str(e) or type(e).__name__}", file=sys.stderr)
            rows.append({'current_folder': folder, 'current_name': name,
                         'detected_type': (ftype or '').lstrip('.').upper(), 'date_taken': '',
                         'target_folder': folder, 'new_name': name, 'action': 'read-failed'})
            continue
        dt = meta['date_taken']
        # The name is kept as it is: a _YYYY-MM-DD ending is never stripped,
        # and the extension is --fix-extensions's business
        p = pathlib.Path(name)
        # The same date source --fill-blanks would use
        if dt is not None:
            fill_dt, fallback_source = None, None
        elif ftype in VIDEO_EXTS:
            fill_dt, fallback_source = _video_fallback_date(name, folders)
        else:
            fill_dt, fallback_source = _fallback_date(name, folders[0])
        target_folder = folder
        new_name = name
        if fallback_source == 'filename':
            action = 'fill-blank'
        elif fallback_source == 'folder':
            action = 'fill-blank'
            # No date inside the file: the folder's date goes into the name,
            # once, so it survives the file leaving the folder
            dated = f"_{fill_dt.date().isoformat()}"
            new_name = name if p.stem.endswith(dated) else f"{p.stem}{dated}{p.suffix}"
        elif dt is None:
            action = 'skip-no-folder-date'
        elif folder_date is None or dt.date() == folder_date:
            action = 'keep'
        elif not parts:
            action = 'in-root-date-differs'
        else:
            action = 'move'
            target_folder = '/'.join(parts[:-1] + [dt.date().isoformat()])
        rows.append({
            'current_folder': folder,
            'current_name': name,
            'detected_type': (ftype or '').lstrip('.').upper(),
            'date_taken': dt.strftime('%Y-%m-%d %H:%M:%S') if dt else '',
            'target_folder': target_folder,
            'new_name': new_name,
            'action': action,
        })
    return rows


# ---------------- Apply moves ----------------

def apply_moves(root: str, plan: list, dry_run: bool = False) -> dict:
    """Execute moves and renames. A 'fill-blank' row is not moved (its date
    is for --fill-blanks to write), but one still undated here gets the
    _<folder-date> suffix the plan gave it. With dry_run, list what would be
    moved or renamed and change nothing."""
    counts = Counter()
    # Targets taken by an earlier file of this run, so a dry run reports the
    # same collisions a real run would meet
    taken = set()

    def is_taken(dst):
        return os.path.exists(dst) or os.path.normcase(dst) in taken

    for r in plan:
        src = os.path.join(root, r['current_folder'], r['current_name'])
        if r['action'] == 'fill-blank' and r['new_name'] != r['current_name']:
            dst = os.path.join(root, r['current_folder'], r['new_name'])
            if not os.path.isfile(src):
                counts['missing'] += 1
            elif is_taken(dst):
                counts['collision'] += 1
                print(f"COLLISION, skipping: {dst}", file=sys.stderr)
            else:
                if not dry_run:
                    shutil.move(src, dst)
                taken.add(os.path.normcase(dst))
                counts['suffixed-undated'] += 1
                print(f"{'WOULD RENAME' if dry_run else 'RENAMED'} (no date in file): "
                      f"{r['current_folder']}/{r['current_name']} -> {r['new_name']}")
            continue
        if r['action'] not in ('move', 'keep'):
            counts['skipped-' + r['action']] += 1
            continue
        if not os.path.isfile(src):
            counts['missing'] += 1
            continue
        tgt_dir = os.path.join(root, r['target_folder'])
        dst = os.path.join(tgt_dir, r['new_name'])
        if src == dst:
            counts['unchanged'] += 1
            continue
        if is_taken(dst):
            counts['collision'] += 1
            print(f"COLLISION, skipping: {dst}", file=sys.stderr)
            continue
        if not dry_run:
            os.makedirs(tgt_dir, exist_ok=True)
            shutil.move(src, dst)
        taken.add(os.path.normcase(dst))
        counts[r['action']] += 1
        print(f"{'WOULD MOVE' if dry_run else 'MOVED'}: {os.path.relpath(src, root)} -> {os.path.relpath(dst, root)}")
    return dict(counts)


# ---------------- Compare collisions ----------------

# The _<date-taken> suffix --flatten gives a file whose name is taken in root
_FLATTEN_SUFFIX_RE = re.compile(r'^(.+)_\d{4}-\d{2}-\d{2}$')


def _compare_pair(root: str, src: str, dst: str, counts: Counter) -> None:
    """Compare two colliding files byte for byte and report the result."""
    pair = f"{os.path.relpath(src, root)} | {os.path.relpath(dst, root)}"
    try:
        src_size, dst_size = os.path.getsize(src), os.path.getsize(dst)
        same = src_size == dst_size and filecmp.cmp(src, dst, shallow=False)
    except OSError as e:
        counts['failed'] += 1
        print(f"FAILED {pair}: {e}", file=sys.stderr)
        return
    if same:
        counts['identical'] += 1
        print(f"IDENTICAL ({src_size:,} bytes): {pair}")
        return
    dates = []
    for path in (src, dst):
        dt = read_metadata(path, detect_type(path) or pathlib.Path(path).suffix.lower())['date_taken']
        dates.append(dt.strftime('%Y-%m-%d %H:%M:%S') if dt else 'blank')
    taken = f"taken {dates[0]} vs {dates[1]}"
    if src_size == dst_size:
        counts['different-content'] += 1
        print(f"DIFFERENT (same size {src_size:,} bytes, content differs; {taken}): {pair}")
    else:
        counts['different-size'] += 1
        print(f"DIFFERENT ({src_size:,} vs {dst_size:,} bytes; {taken}): {pair}")


def _collision_pairs(root: str, plan: list):
    """Yield (file, file holding its name) for the three kinds of collision:
    a file --apply-moves skips because its name is taken in the folder for
    its real date; a file --flatten left in its subfolder because its name
    is taken in root; and a file --flatten renamed with a _<date-taken>
    suffix because its name was taken in root."""
    for r in plan:
        if r['action'] not in ('move', 'keep'):
            continue
        src = os.path.join(root, r['current_folder'], r['current_name'])
        dst = os.path.join(root, r['target_folder'], r['new_name'])
        if src == dst or not os.path.isfile(src) or not os.path.exists(dst) or os.path.samefile(src, dst):
            continue
        yield src, dst

    # Media files in root, grouped by name with any flatten suffix removed,
    # lowercased (Windows is case-insensitive)
    exts = MEDIA_EXTS | set(CAMCORDER_EXTS)
    plain, suffixed = {}, {}
    for name in sorted(os.listdir(root)):
        p = pathlib.Path(name)
        if p.suffix.lower() not in exts or not os.path.isfile(os.path.join(root, name)):
            continue
        m = _FLATTEN_SUFFIX_RE.match(p.stem)
        if m:
            suffixed.setdefault((m[1] + p.suffix).lower(), []).append(name)
        plain[name.lower()] = name
    for key, names in suffixed.items():
        if key in plain:
            for name in names:
                yield os.path.join(root, name), os.path.join(root, plain[key])
    for _folder, name, full in _iter_folder_files(_flatten_walk(root)[0], exts):
        key = name.lower()
        for peer in ([plain[key]] if key in plain else []) + suffixed.get(key, []):
            yield full, os.path.join(root, peer)


def compare_collisions(root: str, plan: list) -> dict:
    """Report whether colliding files (see _collision_pairs) are duplicates,
    comparing each pair byte for byte. Changes nothing."""
    counts = Counter()
    for src, dst in _collision_pairs(root, plan):
        _compare_pair(root, src, dst, counts)
    return dict(counts)


# ---------------- Visual duplicate check ----------------

# Frames taken from each video, as fractions of its length
VISUAL_FRAME_POSITIONS = (0.1, 0.35, 0.6, 0.85)
# Both pictures are shrunk to a square this many pixels wide before their
# pixels are compared, which hides compression noise but not content
VISUAL_COMPARE_EDGE = 128
# Most that two pictures' width/height ratios, or two videos' lengths, may
# differ and still be the same picture or recording
VISUAL_SHAPE_TOLERANCE = 0.03
# Pixel difference (percent of full scale, averaged over the picture) up to
# which a pair gets each verdict, tightest first; anything above the last is
# DIFFERENT with high confidence. Measured on real files: a re-saved or
# re-compressed copy scores under 0.5, video frames a tenth of a second apart
# 0.6 to 5, the same scene seconds apart 4 to 20, unrelated pictures over 18.
VISUAL_VERDICTS = ((1.0, 'duplicate', 'high'), (2.0, 'duplicate', 'medium'),
                   (10.0, 'unsure', 'low'), (15.0, 'different', 'medium'))


def _format_pairs(root: str):
    """Yield pairs of media files in one folder (root or a subfolder) that
    share a name and differ only in extension, e.g. IMG_1.jpg and IMG_1.png:
    the files the cleanup script treats as duplicates."""
    folders = [''] + sorted(d for d in os.listdir(root)
                            if os.path.isdir(os.path.join(root, d)) and d not in HOLDING_DIRS)
    for folder in folders:
        fp = os.path.join(root, folder)
        groups = {}
        for name in sorted(os.listdir(fp)):
            p = pathlib.Path(name)
            if p.suffix.lower() in MEDIA_EXTS and os.path.isfile(os.path.join(fp, name)):
                groups.setdefault(p.stem.lower(), []).append(name)
        for names in groups.values():
            for other in names[1:]:
                yield os.path.join(fp, other), os.path.join(fp, names[0])


def _find_ffmpeg() -> Optional[str]:
    exe = shutil.which('ffmpeg')
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _video_frames(ffmpeg: str, path: str) -> tuple:
    """Return (length in seconds, [PIL images]) for frames taken at
    VISUAL_FRAME_POSITIONS through the video."""
    probe = subprocess.run([ffmpeg, '-hide_banner', '-i', path], capture_output=True, text=True, errors='replace')
    m = re.search(r'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', probe.stderr)
    if not m:
        raise ValueError('ffmpeg could not read the video length')
    length = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    frames = []
    for pos in VISUAL_FRAME_POSITIONS:
        out = subprocess.run(
            [ffmpeg, '-hide_banner', '-loglevel', 'error', '-ss', f"{length * pos:.3f}", '-i', path,
             '-frames:v', '1', '-f', 'image2pipe', '-vcodec', 'mjpeg', '-q:v', '2', '-'],
            capture_output=True)
        if not out.stdout:
            raise ValueError(f"ffmpeg could not extract the frame at {length * pos:.1f}s")
        frames.append(Image.open(io.BytesIO(out.stdout)))
    return length, frames


def _visual_pictures(ffmpeg: Optional[str], path: str) -> tuple:
    """Return (video length or None, [PIL images]) to compare a file by: the
    picture itself for a photo, sampled frames for a video."""
    ftype = detect_type(path) or pathlib.Path(path).suffix.lower()
    if ftype in VIDEO_EXTS:
        if ffmpeg is None:
            raise ValueError('ffmpeg is needed to compare videos (pip install "imageio-ffmpeg>=0.5")')
        return _video_frames(ffmpeg, path)
    with Image.open(path) as img:
        return None, [img.convert('RGB')]


def _pixel_difference(a, b) -> float:
    """Return how far apart two pictures are, 0 (same) to 100 (opposite):
    the mean difference of their pixels once both are shrunk to one size."""
    size = (VISUAL_COMPARE_EDGE, VISUAL_COMPARE_EDGE)
    diff = ImageChops.difference(a.convert('RGB').resize(size), b.convert('RGB').resize(size))
    return sum(ImageStat.Stat(diff).mean) / 3 / 255 * 100


def _visual_verdict(ffmpeg: Optional[str], src: str, dst: str) -> tuple:
    """Return (verdict, confidence, reason) for whether two files show the
    same picture or recording."""
    src_len, src_pics = _visual_pictures(ffmpeg, src)
    dst_len, dst_pics = _visual_pictures(ffmpeg, dst)
    if (src_len is None) != (dst_len is None):
        return 'different', 'high', 'one is a photo, the other a video'
    if src_len is not None and abs(src_len - dst_len) > max(0.2, VISUAL_SHAPE_TOLERANCE * max(src_len, dst_len)):
        return 'different', 'high', f"video lengths differ, {src_len:.1f}s vs {dst_len:.1f}s"
    a, b = src_pics[0], dst_pics[0]
    if abs(a.width / a.height - b.width / b.height) > VISUAL_SHAPE_TOLERANCE * (a.width / a.height):
        return 'different', 'high', f"shapes differ, {a.width}x{a.height} vs {b.width}x{b.height}"
    # Judge a video by its least alike pair of frames
    worst = max(_pixel_difference(x, y) for x, y in zip(src_pics, dst_pics))
    what = f"pixel difference {worst:.1f}%"
    if src_len is not None:
        what += f" at the least alike of {len(src_pics)} frames, both {src_len:.1f}s long"
    if (a.width, a.height) != (b.width, b.height):
        what += f", sizes {a.width}x{a.height} vs {b.width}x{b.height}"
    for limit, verdict, confidence in VISUAL_VERDICTS:
        if worst <= limit:
            return verdict, confidence, what
    return 'different', 'high', what


def visual_compare(root: str, plan: list) -> dict:
    """Report only: judge whether pairs of files are duplicates by comparing
    their pixels, and report a verdict with a confidence level. Changes
    nothing and sends nothing anywhere. Covers every collision pair (see
    _collision_pairs) and every pair of same-named files in different formats
    (see _format_pairs). Byte-identical pairs need no pixel comparison."""
    counts = Counter()
    if not HAS_PIL:
        print("FAILED: Pillow is needed to compare pictures (pip install \"pillow>=10.0\")", file=sys.stderr)
        return {'failed': 1}
    ffmpeg = _find_ffmpeg()
    seen = set()
    for src, dst in list(_collision_pairs(root, plan)) + list(_format_pairs(root)):
        key = frozenset((os.path.normcase(src), os.path.normcase(dst)))
        if key in seen:
            continue
        seen.add(key)
        pair = f"{os.path.relpath(src, root)} | {os.path.relpath(dst, root)}"
        try:
            if os.path.getsize(src) == os.path.getsize(dst) and filecmp.cmp(src, dst, shallow=False):
                counts['identical'] += 1
                print(f"IDENTICAL (confidence certain, byte for byte): {pair}")
                continue
            verdict, confidence, reason = _visual_verdict(ffmpeg, src, dst)
        except Exception as e:
            counts['failed'] += 1
            print(f"FAILED {pair}: {e}", file=sys.stderr)
            continue
        counts[f"{verdict}-{confidence}"] += 1
        print(f"{verdict.upper()} (confidence {confidence}): {pair} - {reason}")
    return dict(counts)


# ---------------- Fill blank Date Taken ----------------

def _jpeg_set_exif(path: str, exif_bytes: bytes) -> None:
    """Replace (or insert) the EXIF APP1 segment of a JPEG, leaving the
    compressed image data byte-for-byte untouched."""
    if len(exif_bytes) > 65533:
        raise ValueError("EXIF block too large for a JPEG APP1 segment")
    with open(path, 'rb') as f:
        data = f.read()
    if data[:2] != b'\xff\xd8':
        raise ValueError("not a JPEG file")
    pos = insert_at = 2
    old = []
    while pos + 4 <= len(data) and data[pos] == 0xFF:
        marker = data[pos + 1]
        if marker in (0xDA, 0xD9):  # start of scan / end of image
            break
        end = pos + 2 + struct.unpack('>H', data[pos + 2:pos + 4])[0]
        if marker == 0xE0 and pos == insert_at:
            insert_at = end  # keep JFIF header(s) first
        elif marker == 0xE1 and data[pos + 4:pos + 10] == b'Exif\x00\x00':
            old.append((pos, end))
        pos = end
    segment = b'\xff\xe1' + struct.pack('>H', len(exif_bytes) + 2) + exif_bytes
    out = bytearray(data[:insert_at]) + segment
    cur = insert_at
    for s, e in old:
        out += data[cur:s]
        cur = e
    out += data[cur:]
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(out)
    os.replace(tmp, path)


def _write_exif_date_image(path: str, dt: datetime.datetime) -> None:
    """Write EXIF DateTime/DateTimeOriginal/DateTimeDigitized on JPEG or PNG.
    JPEGs get the EXIF segment swapped in place (no re-encode, no quality
    loss); other formats are re-saved through Pillow."""
    if not HAS_PIL:
        raise RuntimeError("Pillow is required to write EXIF; pip install \"pillow>=10.0\"")
    ds = dt.strftime("%Y:%m:%d %H:%M:%S")
    tmp = path + '.tmp'
    with Image.open(path) as img:
        fmt = (img.format or '').upper()
        exif = img.getexif()
        exif[0x0132] = ds
        sub = exif.get_ifd(0x8769)
        sub[0x9003] = ds
        sub[0x9004] = ds
        exif_bytes = exif.tobytes()
        if fmt not in ('JPEG', 'MPO'):
            img.load()
            save_kwargs = {'exif': exif_bytes}
            if 'icc_profile' in img.info:
                save_kwargs['icc_profile'] = img.info['icc_profile']
            if fmt == 'PNG' and getattr(img, 'text', None):
                # Keep the PNG's text and XMP (an iPhone screenshot's
                # "Screenshot" tag lives there), which a plain re-save drops
                info = PngInfo()
                for key, value in img.text.items():
                    info.add_itxt(key, value)
                save_kwargs['pnginfo'] = info
            img.save(tmp, format=fmt, **save_kwargs)
    if fmt in ('JPEG', 'MPO'):
        _jpeg_set_exif(path, exif_bytes)
    else:
        os.replace(tmp, path)


def _find_exiftool() -> Optional[str]:
    """Return the path to exiftool, or None if it is not installed."""
    exe = shutil.which('exiftool')
    if exe:
        return exe
    # winget's default location, for terminals opened before it was on PATH
    local = os.environ.get('LOCALAPPDATA')
    if local:
        exe = os.path.join(local, 'Programs', 'ExifTool', 'ExifTool.exe')
        if os.path.isfile(exe):
            return exe
    return None


def _write_date_exiftool(exiftool: str, path: str, ftype: str, dt: datetime.datetime) -> None:
    """Write Date Taken with exiftool, for formats Pillow cannot write
    (HEIC, video). The file is rewritten in place; image data is not
    re-encoded."""
    ds = dt.strftime("%Y:%m:%d %H:%M:%S")
    if ftype in VIDEO_EXTS:
        # QuickTimeUTC: dt is local time, the container stores UTC
        tags = ['-api', 'QuickTimeUTC=1',
                '-QuickTime:CreateDate=' + ds, '-QuickTime:ModifyDate=' + ds,
                '-TrackCreateDate=' + ds, '-MediaCreateDate=' + ds]
    else:
        tags = ['-AllDates=' + ds]
    r = subprocess.run(
        [exiftool, '-charset', 'filename=utf8', '-overwrite_original', '-m', *tags, path],
        capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0 or '1 image files updated' not in r.stdout:
        msg = (r.stderr or r.stdout).strip().splitlines()
        raise RuntimeError(msg[-1] if msg else f"exiftool exited {r.returncode}")


def _iter_media_deep(root: str):
    """Yield (label, name, full_path, ftype, folders) for every file
    --fill-blanks and --sync-timestamps consider: photos and videos in root
    and every subfolder at any depth. folders are the names of the containing folders, nearest
    first, ending with root's own name."""
    root_name = os.path.basename(os.path.abspath(root))
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        rel = os.path.relpath(dirpath, root)
        parts = [] if rel == '.' else rel.split(os.sep)
        for name in sorted(files):
            ext = pathlib.Path(name).suffix.lower()
            if ext not in MEDIA_EXTS:
                continue
            full = os.path.join(dirpath, name)
            ftype = detect_type(full) or ext
            yield '/'.join(parts + [name]), name, full, ftype, parts[::-1] + [root_name]


def fill_blanks(root: str, dry_run: bool = False) -> dict:
    counts = Counter()
    exiftool = _find_exiftool()
    verb = 'WOULD WRITE' if dry_run else 'WROTE'
    for label, name, full, ftype, folders in _iter_media_deep(root):
        if os.path.getsize(full) == 0:
            # A failed copy or transfer: there is no image to write a date into
            counts['empty-file'] += 1
            continue
        kind = not_media_kind(full)
        if kind:
            _report_not_media(label, kind, counts)
            continue
        try:
            meta = read_metadata(full, ftype)
        except (OSError, MemoryError) as e:
            counts['read-failed'] += 1
            print(f"FAILED to read {label}: {str(e) or type(e).__name__}", file=sys.stderr)
            continue
        if meta['date_taken'] is not None:
            counts['already-dated'] += 1
            continue
        if ftype in VIDEO_EXTS:
            field = 'Media Created'
            fill_dt, source = _video_fallback_date(name, folders)
        else:
            field = 'Date Taken'
            fill_dt, source = _fallback_date(name, folders[0])
        if fill_dt is None:
            counts['no-date-source'] += 1
            if ftype in VIDEO_EXTS:
                print(f"SKIPPED (no date in filename or folder names): {label}", file=sys.stderr)
            continue
        wrote = f"{verb} {field} {fill_dt:%Y-%m-%d %H:%M:%S} (from {source}"
        if ftype in ('.jpg', '.jpeg', '.png', '.tif', '.tiff'):
            try:
                if not dry_run:
                    try:
                        _write_exif_date_image(full, fill_dt)
                    except Exception:
                        # e.g. a TIFF variant Pillow cannot open
                        if not exiftool:
                            raise
                        _write_date_exiftool(exiftool, full, ftype, fill_dt)
                counts['written-from-' + source] += 1
                print(f"{wrote}): {label}")
            except Exception as e:
                counts['write-failed'] += 1
                print(f"FAILED to write {label}: {e}", file=sys.stderr)
        elif ftype in ('.heic', '.heif') + VIDEO_EXTS:
            if not exiftool:
                counts['heic-mov-needs-exiftool'] += 1
                print(f"SKIPPED (needs exiftool): {label}", file=sys.stderr)
                continue
            try:
                if not dry_run:
                    _write_date_exiftool(exiftool, full, ftype, fill_dt)
                counts['written-from-' + source] += 1
                print(f"{wrote}, exiftool): {label}")
            except Exception as e:
                counts['write-failed'] += 1
                print(f"FAILED to write {label}: {e}", file=sys.stderr)
        else:
            # GIF, BMP, WEBP: no Date Taken field this script can write
            counts['unsupported-format'] += 1
            if ftype == '.bmp':
                counts['bmp-needs-convert'] += 1
            elif ftype == '.webp':
                counts['webp-needs-convert'] += 1
    if counts['empty-file']:
        print(f"NOTE: {counts['empty-file']} file(s) are empty (0 bytes) and were skipped.", file=sys.stderr)
    if counts['bmp-needs-convert']:
        print(f"NOTE: {counts['bmp-needs-convert']} BMP file(s) cannot hold a Date Taken; "
              "--convert-bmp turns them into dated JPEGs.", file=sys.stderr)
    if counts['webp-needs-convert']:
        print(f"NOTE: {counts['webp-needs-convert']} WebP file(s) were not given a Date Taken; "
              "--convert-webp turns them into dated JPEGs.", file=sys.stderr)
    return dict(counts)


# ---------------- Convert PNG to JPEG ----------------

def _has_transparency(img) -> bool:
    """True when an image has at least one pixel that is not fully opaque.
    An alpha channel that is opaque throughout does not count."""
    if img.mode == 'P' and 'transparency' in img.info:
        img = img.convert('RGBA')
    if img.mode not in ('RGBA', 'LA', 'PA'):
        return 'transparency' in img.info
    return img.getchannel('A').getextrema()[0] < 255


def convert_pngs(root: str, dry_run: bool = False) -> dict:
    """Convert each PNG to a JPEG beside it. With dry_run, read each PNG and
    list the ones that would be converted, writing nothing."""
    return _convert_to_jpeg(root, '.png', dry_run)


def convert_bmps(root: str, dry_run: bool = False) -> dict:
    """Convert each BMP to a JPEG beside it. BMP has nowhere to keep a date,
    so the JPEG is given the Date Taken --fill-blanks would write: the date
    in the filename, else the folder's date. With dry_run, write nothing."""
    return _convert_to_jpeg(root, '.bmp', dry_run)


def convert_webps(root: str, dry_run: bool = False) -> dict:
    """Convert each WebP to a JPEG beside it. A WebP's Date Taken is kept;
    one with none is given the date --fill-blanks would use, as for BMP.
    Animated WebPs and ones with transparent pixels stay WebP. Once the JPEG
    is confirmed to be the same picture, the WebP moves into root/_converted
    (not deleted). With dry_run, write and move nothing."""
    return _convert_to_jpeg(root, '.webp', dry_run)


# Largest pixel difference, in percent, at which a converted JPEG counts as
# the same picture as its original: the DUPLICATE, high confidence limit of
# --visual-compare, and Cleanup-Pictures.ps1's default.
CONVERT_MAX_PIXEL_DIFFERENCE = 1.0


def _same_picture(original: str, jpeg: str) -> Optional[str]:
    """None when jpeg shows the same picture as original (same size, pixels
    within CONVERT_MAX_PIXEL_DIFFERENCE), else the reason it does not."""
    try:
        with Image.open(original) as a, Image.open(jpeg) as b:
            if a.size != b.size:
                return f"sizes differ, {a.width}x{a.height} vs {b.width}x{b.height}"
            diff = _pixel_difference(a, b)
    except (OSError, SyntaxError, ValueError) as e:
        return f"cannot read the JPEG: {str(e) or type(e).__name__}"
    if diff > CONVERT_MAX_PIXEL_DIFFERENCE:
        return f"pixel difference {diff:.1f}%"
    return None


def _convert_to_jpeg(root: str, ext: str, dry_run: bool) -> dict:
    """Convert every <ext> file in root and every subfolder, holding folders
    excepted, to a JPEG of the same name at quality 95, keeping its EXIF.
    A PNG or BMP original is left for Cleanup-Pictures.ps1 to move into
    root/_converted; a WebP original moves there now, once the JPEG is
    confirmed to be the same picture."""
    counts = Counter()
    claimed = set()
    kind_name = ext.lstrip('.').upper()
    if not HAS_PIL:
        print(f'Pillow required for {kind_name} conversion; pip install "pillow>=10.0"', file=sys.stderr)
        return {}
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        for name in sorted(files):
            if not name.lower().endswith(ext):
                continue
            if ext == '.png' and pathlib.Path(name).stem.lower().endswith('-overlay'):
                # Snapchat caption layer: transparent, flattens to a blank image
                counts['skipped-overlay'] += 1
                continue
            p = os.path.join(dirpath, name)
            rel = os.path.relpath(p, root)
            new = str(pathlib.Path(p).with_suffix('.jpg'))
            if os.path.exists(new):
                if ext == '.webp':
                    # A converted WebP has moved into _converted, so this
                    # JPEG is most likely a different picture of that name
                    counts['jpg-name-taken'] += 1
                    print(f"SKIPPED ({os.path.basename(new)} already exists): {rel}", file=sys.stderr)
                else:
                    counts['already-converted'] += 1
                continue
            kind = not_media_kind(p)
            if kind:
                _report_not_media(rel, kind, counts)
                continue
            real = detect_type(p)
            if ext in ('.bmp', '.webp') and real != ext:
                # --fix-extensions gives it its real extension first
                counts[f'not-{ext[1:]}'] += 1
                print(f"NOT A {kind_name} (really {real or 'unknown'}, left alone): {rel}", file=sys.stderr)
                continue
            dated = ''
            fill_dt = None
            try:
                with Image.open(p) as img:
                    img.load()
                    if getattr(img, 'is_animated', False):
                        # A JPEG would keep only the first frame
                        counts['skipped-animated'] += 1
                        print(f"SKIPPED (animated, stays {kind_name}): {rel}", file=sys.stderr)
                        continue
                    if _has_transparency(img):
                        # JPEG has no transparency; flattening would change the picture
                        counts['skipped-transparent'] += 1
                        if ext == '.webp':
                            print(f"SKIPPED (has transparent pixels, stays WEBP): {rel}", file=sys.stderr)
                        continue
                    exif = img.getexif()
                    if ext == '.webp':
                        # Pillow keeps a WebP's EXIF without the JPEG "Exif"
                        # header, so it is rebuilt rather than copied
                        exif_bytes = exif.tobytes() if len(exif) else b''
                    else:
                        exif_bytes = img.info.get('exif', b'')
                    # BMP holds no date, and a WebP often has none: the JPEG
                    # gets the one --fill-blanks would write
                    if ext in ('.bmp', '.webp'):
                        kept = _parse_exif_dt(exif.get_ifd(0x8769).get(0x9003))
                        if kept is not None:
                            dated = f" (Date Taken {kept:%Y-%m-%d %H:%M:%S} kept)"
                        else:
                            fill_dt, source = _fallback_date(name, os.path.basename(os.path.abspath(dirpath)))
                            if fill_dt is not None:
                                dated = f" (Date Taken {fill_dt:%Y-%m-%d %H:%M:%S} from {source})"
                    if not dry_run:
                        # The XMP goes along too (an iPhone screenshot's
                        # "Screenshot" tag); Pillow before 11 leaves it out
                        xmp = img.info.get('XML:com.adobe.xmp') or img.info.get('xmp')
                        img.convert('RGB').save(new, 'JPEG', quality=95, exif=exif_bytes, optimize=True,
                                                **({'xmp': xmp.encode('utf-8') if isinstance(xmp, str) else xmp}
                                                   if xmp else {}))
                if not dry_run and fill_dt is not None:
                    _write_exif_date_image(new, fill_dt)
            except (OSError, SyntaxError, ValueError, MemoryError) as e:
                # Not a picture despite the name (a macOS "._" sidecar, a
                # truncated download): report it and carry on with the rest
                counts['read-failed'] += 1
                print(f"FAILED to convert {os.path.relpath(p, root)}: {str(e) or type(e).__name__}", file=sys.stderr)
                if not dry_run and os.path.exists(new):
                    # A half-written JPEG would pass for a finished conversion
                    os.remove(new)
                continue
            counts['converted'] += 1
            if ext in ('.bmp', '.webp'):
                counts['converted-dated' if dated else 'converted-undated'] += 1
            print(f"{'WOULD CONVERT' if dry_run else 'CONVERTED'}: {rel} -> "
                  f"{os.path.basename(new)}{dated}")
            if ext != '.webp':
                continue
            # The original is set aside here, and only once the JPEG is
            # known to match it
            differs = None if dry_run else _same_picture(p, new)
            if differs:
                counts['kept-differs'] += 1
                print(f"KEPT (the JPEG is not the same picture, {differs}): {rel}", file=sys.stderr)
                continue
            dst = _move_to_junk(root, p, counts, dry_run, claimed, CONVERTED_DIR)
            if dst is not None:
                counts['moved-to-converted'] += 1
                print(f"{'WOULD MOVE' if dry_run else 'MOVED'} (converted to {os.path.basename(new)}): "
                      f"{rel} -> {dst}")
    return dict(counts)


# ---------------- Sync timestamps (safe-only) ----------------

EDITOR_SOFTWARE_HINTS = ('photoshop', 'lightroom', 'camera raw', 'gimp',
                         'affinity', 'luminar', 'pixelmator', 'snapseed',
                         'vsco', 'instagram')


def _is_unedited(meta: dict) -> bool:
    """Heuristic for 'has NOT been manually modified since capture.'
    True when:
      - the EXIF file-level DateTime equals DateTimeOriginal (iOS updates
        DateTime when the user edits a photo), OR DateTime is missing;
      - the Software tag does not match a known editor.
    """
    sw = (meta.get('software') or '').lower()
    for hint in EDITOR_SOFTWARE_HINTS:
        if hint in sw:
            return False
    dt = meta.get('date_taken')
    mt = meta.get('modify_time')
    if dt is None:
        return False
    if mt is None:
        return True
    # Equal within one minute of tolerance (iOS may differ by seconds)
    return abs((mt - dt).total_seconds()) < 60


def _set_creation_time(path: str, ts: float) -> bool:
    """Set the filesystem "Date Created" to the POSIX timestamp ts.
    os.utime only covers accessed/modified, so this goes through the Win32
    SetFileTime API. Returns False on platforms where it isn't supported."""
    if os.name != 'nt':
        return False
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL('kernel32', use_last_error=True)
    k32.CreateFileW.restype = wintypes.HANDLE
    k32.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
                                wintypes.HANDLE)
    k32.SetFileTime.restype = wintypes.BOOL
    k32.SetFileTime.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.FILETIME),
                                ctypes.POINTER(wintypes.FILETIME),
                                ctypes.POINTER(wintypes.FILETIME))
    k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    # FILETIME = 100ns ticks since 1601-01-01 UTC
    ticks = int(round((ts + 11644473600) * 10_000_000))
    ft = wintypes.FILETIME(ticks & 0xFFFFFFFF, ticks >> 32)
    # FILE_WRITE_ATTRIBUTES, share read/write/delete, OPEN_EXISTING
    handle = k32.CreateFileW(os.path.abspath(path), 0x0100, 0x7, None, 3, 0x80, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not k32.SetFileTime(handle, ctypes.byref(ft), None, None):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        k32.CloseHandle(handle)
    return True


# How far apart two file times can be and still count as the same. FAT32 and
# exFAT store Date Modified in 2-second steps, so a time written there can
# come back up to 2 seconds off.
SYNC_TOLERANCE_SECONDS = 2


def _already_synced(full: str, ts: float, unedited: bool) -> bool:
    """True when the file's times already match the POSIX timestamp ts, within
    SYNC_TOLERANCE_SECONDS: Date Created on Windows (the only place it can be
    set), and Date Modified too when the file is unedited. An edited file away
    from Windows has nothing that can be set, so it never counts as synced."""
    st = os.stat(full)
    checks = []
    if os.name == 'nt':
        created = getattr(st, 'st_birthtime', None)
        checks.append(st.st_ctime if created is None else created)
    if unedited:
        checks.append(st.st_mtime)
    return bool(checks) and all(abs(t - ts) <= SYNC_TOLERANCE_SECONDS for t in checks)


def sync_timestamps(root: str, dry_run: bool = False) -> dict:
    """Set Date Created to Date Taken on every dated file in root and every
    subfolder at any depth, and Date Modified too on unedited ones. An edited
    file keeps its Date Modified, which is when it was edited. A file whose
    times already match is left alone and counted as already-synced, so a
    second run lists only what changed. With dry_run, list what would be set
    and change nothing."""
    counts = Counter()
    for label, name, full, ftype, _folders in _iter_media_deep(root):
        try:
            meta = read_metadata(full, ftype)
        except (OSError, MemoryError) as e:
            # Locked by another program, or too large to read whole
            counts['read-failed'] += 1
            print(f"FAILED to read {label}: {str(e) or type(e).__name__}", file=sys.stderr)
            continue
        if meta['date_taken'] is None:
            counts['no-date-taken'] += 1
            continue
        try:
            if _already_synced(full, _local_timestamp(meta['date_taken']), _is_unedited(meta)):
                counts['already-synced'] += 1
                continue
        except Exception:
            # Leave it to the steps below, which report the problem
            pass
        if dry_run:
            when = f"{meta['date_taken']:%Y-%m-%d %H:%M:%S}"
            if _is_unedited(meta):
                counts['synced'] += 1
                print(f"WOULD SYNC {when}: {label}")
            elif os.name == 'nt':
                counts['created-only-edited'] += 1
                print(f"WOULD SYNC created only (edited) {when}: {label}")
            else:
                counts['skipped-edited'] += 1
                print(f"SKIP (edited): {label}")
            continue
        if not _is_unedited(meta):
            try:
                ts = _local_timestamp(meta['date_taken'])
                if _set_creation_time(full, ts):
                    counts['created-only-edited'] += 1
                    print(f"SYNCED created only (edited) {meta['date_taken']:%Y-%m-%d %H:%M:%S}: {label}")
                else:
                    counts['skipped-edited'] += 1
                    print(f"SKIP (edited): {label}")
            except Exception as e:
                counts['failed'] += 1
                print(f"FAILED {label}: {e}", file=sys.stderr)
            continue
        try:
            ts = _local_timestamp(meta['date_taken'])
            os.utime(full, (ts, ts))
            if not _set_creation_time(full, ts):
                counts['created-unsupported'] += 1
            counts['synced'] += 1
            print(f"SYNCED {meta['date_taken']:%Y-%m-%d %H:%M:%S}: {label}")
        except Exception as e:
            counts['failed'] += 1
            print(f"FAILED {label}: {e}", file=sys.stderr)
    return dict(counts)


# ---------------- Flatten into root ----------------

def _iter_ads(ads: str, exts):
    """Yield (folder, filename, full_path) for every file with one of exts in
    a subfolder of ads at any depth, folder being its path relative to ads
    with / separators. Files loose in ads itself are already flat."""
    for dirpath, dirs, files in os.walk(ads):
        dirs[:] = sorted(d for d in dirs if d not in HOLDING_DIRS)
        if dirpath == ads:
            continue
        folder = os.path.relpath(dirpath, ads).replace(os.sep, '/')
        for name in sorted(files):
            if pathlib.Path(name).suffix.lower() in exts:
                yield folder, name, os.path.join(dirpath, name)


def flatten(root: str, dry_run: bool = False) -> dict:
    """Move dated files up into root from its dated and scratch subfolders at
    any depth (see _flatten_walk), then move the subfolders that end up empty
    into _empty_folders. Named folders (Emma, Hawaii, Wedding) are left as
    they are and listed as KEPT. Undated files are left
    in place, except inside the _ads folder: ads rarely have a Date Taken, so
    there every file moves up from its subfolder into _ads itself, dated or
    not. A root that is itself an _ads folder (E:\\Pictures\\2020\\_ads) is
    flattened the same way, and its emptied subfolders go into the
    _empty_folders beside it, as they would from a run on its parent. So is a
    root anywhere inside an _ads folder (E:\\Pictures\\_ads\\2022), whose
    emptied subfolders go into its own _empty_folders."""
    counts = Counter()
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    gone = set()  # paths moved or removed, so a dry run can tell what empties
    root_names = set()
    # One spelling of root (no trailing slash, native separators), so the
    # paths in gone match the ones os.walk gives back
    root = os.path.normpath(root)
    root_is_ads = os.path.basename(root).lower() == QUARANTINE_DIR
    ads_root = any(part.lower() == QUARANTINE_DIR for part in pathlib.Path(root).parts)
    if ads_root:
        ads = root
        bases = (ads,)
    else:
        ads = os.path.join(root, QUARANTINE_DIR)
        bases = (root, ads)
    # The folders root's files move up from, and the named ones left alone
    flat_folders, named = ([], []) if ads_root else _flatten_walk(root)
    for path in named:
        n = _count_files(path)
        if n:
            counts['named-folders-kept'] += 1
            rel = os.path.relpath(path, root).replace(os.sep, '/')
            print(f"KEPT (named folder): {rel} ({n:,} file(s))")
    for base in bases:
        if not os.path.isdir(base):
            continue
        in_ads = base == ads
        # Named after the folder files move into: _ads/, or 2022/ for a root
        # inside _ads (E:\Pictures\_ads\2022)
        prefix = os.path.basename(ads) + '/' if in_ads else ''
        # Names already claimed in base, lowercased (Windows is case-insensitive)
        taken = {n.lower() for n in os.listdir(base)}
        if not in_ads:
            root_names = taken
        if in_ads:
            # Ads sit at any depth: older versions of --quarantine-ads kept
            # their subfolder path (_ads/Temp/2020-01-06), and a game's .raw
            # dumps are ads too
            files = _iter_ads(base, MEDIA_EXTS | {'.raw'})
        else:
            files = _iter_folder_files(flat_folders, MEDIA_EXTS | set(CAMCORDER_EXTS))
        for folder, name, full in files:
            from_folder = False
            if in_ads:
                # The subfolder name is the only date an ad has
                suffix = folder.rsplit('/', 1)[-1]
            elif pathlib.Path(name).suffix.lower() in CAMCORDER_EXTS:
                dt = _filename_date(pathlib.Path(name).stem)
                if dt is None:
                    # The folder's date goes into the name, so it survives
                    # the file leaving the folder
                    dt = _nearest_folder_date(folder)
                    from_folder = dt is not None
                if dt is None:
                    counts['left-undated'] += 1
                    print(f"LEFT (no date in filename or folder name): {folder}/{name}")
                    continue
                if _has_no_data(full):
                    counts['left-no-data'] += 1
                    print(f"LEFT (no video data): {folder}/{name}", file=sys.stderr)
                    continue
                suffix = f"{dt:%Y-%m-%d}"
            else:
                ftype = detect_type(full) or pathlib.Path(name).suffix.lower()
                dt = read_metadata(full, ftype)['date_taken']
                if dt is None:
                    counts['left-undated'] += 1
                    print(f"LEFT (no Date Taken): {folder}/{name}")
                    continue
                suffix = f"{dt:%Y-%m-%d}"
            new_name = name
            if from_folder or new_name.lower() in taken:
                p = pathlib.Path(name)
                new_name = f"{p.stem}_{suffix}{p.suffix}"
                if new_name.lower() in taken:
                    counts['collision'] += 1
                    print(f"COLLISION, skipping: {prefix}{folder}/{name}", file=sys.stderr)
                    continue
                counts['dated-from-folder' if from_folder else 'renamed'] += 1
            if not dry_run:
                try:
                    shutil.move(full, os.path.join(base, new_name))
                except OSError as e:
                    counts['failed'] += 1
                    print(f"FAILED {prefix}{folder}/{name}: {e}", file=sys.stderr)
                    continue
            taken.add(new_name.lower())
            gone.add(full)
            counts['ads-moved' if in_ads else 'moved'] += 1
            print(f"{verb}: {prefix}{folder}/{name} -> {prefix}{new_name}")
            for ext in SIDECAR_EXTS:
                # Sidecars follow their file, taking its new name if it changed
                side = full + ext
                if not os.path.isfile(side):
                    continue
                side_dst = os.path.join(base, new_name + ext)
                if (new_name + ext).lower() in taken:
                    counts['collision'] += 1
                    print(f"COLLISION, skipping: {prefix}{folder}/{name}{ext}", file=sys.stderr)
                    continue
                if not dry_run:
                    try:
                        shutil.move(side, side_dst)
                    except OSError as e:
                        counts['failed'] += 1
                        print(f"FAILED {prefix}{folder}/{name}{ext}: {e}", file=sys.stderr)
                        continue
                taken.add((new_name + ext).lower())
                gone.add(side)
                counts['sidecars-moved'] += 1

    # Videos in a photo folder (or photos in a video folder) are easy to lose
    # sight of once everything is in one place: say how many of the less
    # common kind root itself holds after the moves
    kinds = Counter()
    for n in root_names:
        ext = pathlib.Path(n).suffix
        if ext in VIDEO_EXTS + CAMCORDER_EXTS:
            kinds['video'] += 1
        elif ext in MEDIA_EXTS:
            kinds['photo'] += 1
    if kinds:
        major, minor = ('photo', 'video') if kinds['photo'] >= kinds['video'] else ('video', 'photo')
        counts[f'{minor}s-in-{major}-folder'] = kinds[minor]
        print(f"OPPOSITE TYPE: {kinds[minor]:,} {minor}(s) in this {major} folder "
              f"({kinds[major]:,} {major}(s)){' once flattened' if dry_run else ''}")

    # A sidecar is only any use beside the file it describes: move the ones
    # in root and its subfolders whose file is not there into _junk
    # (not in _ads, which a run on its parent leaves alone too)
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    claimed = set()
    for folder in ([] if ads_root else [''] + [rel for rel, _path in flat_folders]):
        fp = os.path.join(root, folder)
        for name in sorted(os.listdir(fp)):
            p = pathlib.Path(name)
            full = os.path.join(fp, name)
            if p.suffix.lower() not in SIDECAR_EXTS or full in gone or not os.path.isfile(full):
                continue
            if os.path.exists(os.path.join(fp, p.stem)):
                continue
            rel = f"{folder}/{name}" if folder else name
            dst = _move_to_junk(root, full, counts, dry_run, claimed)
            if dst is None:
                continue
            gone.add(full)
            counts['orphan-sidecars-moved'] += 1
            print(f"{verb} (sidecar with no file): {rel} -> {dst.replace(os.sep, '/')}")

    # The other holding folders are for the user to look over, not flatten
    kept = tuple(os.path.join(root, d) + os.sep
                 for d in (INCOMPLETE_DIR, LEGACY_NO_DATA_DIR, EMPTY_FOLDERS_DIR, JUNK_DIR, THUMBNAILS_DIR,
                           SCREENSHOTS_DIR))
    # So are named folders holding any file; one holding none is set aside
    # like any other empty folder
    kept += tuple(p + os.sep for p in named if _count_files(p))
    empty = []
    for dirpath, _dirs, _files in os.walk(root, topdown=False):
        if dirpath in (root, ads) or (dirpath + os.sep).startswith(kept):
            continue
        if any(os.path.join(dirpath, e) not in gone for e in os.listdir(dirpath)):
            counts['folders-kept'] += 1
            continue
        gone.add(dirpath)
        empty.append(dirpath)
    # An _ads root's emptied folders go beside it, as from a run on its
    # parent; a root inside _ads keeps its own
    _quarantine_empty_folders(os.path.dirname(ads) if root_is_ads else root, empty, dry_run, counts)
    return dict(counts)


def _quarantine_empty_folders(root: str, empty: list, dry_run: bool, counts: Counter) -> None:
    """Move the folders in empty (each holding nothing but other folders in
    empty) into root/_empty_folders at their path relative to root, instead
    of deleting them. Only the topmost of a nested run is moved; its empty
    subfolders go with it. A path already taken in _empty_folders gets a
    " (2)", " (3)" ... ending."""
    verb = 'WOULD MOVE EMPTY' if dry_run else 'MOVED EMPTY'
    empty_set = set(empty)
    for d in sorted(empty):
        if os.path.dirname(d) in empty_set:
            continue
        rel = os.path.relpath(d, root)
        dst = base = os.path.join(root, EMPTY_FOLDERS_DIR, rel)
        n = 2
        while os.path.exists(dst):
            dst = f"{base} ({n})"
            n += 1
        nested = sum(1 for e in empty_set if e == d or e.startswith(d + os.sep))
        if not dry_run:
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.move(d, dst)
            except OSError as e:
                counts['folders-kept'] += nested
                print(f"FAILED to move {d}: {e}", file=sys.stderr)
                continue
        counts['empty-folders-moved'] += nested
        print(f"{verb}: {rel} -> {os.path.relpath(dst, root)}")


# ---------------- Opposite type report ----------------

# A year folder: "2014", "2013 West"
_YEAR_FOLDER_RE = re.compile(r'^(19|20)\d{2}(?!\d)')


def _is_year_folder(name: str) -> bool:
    """True for a year folder name ("2014", "2013 West", "2002 - 2003") but
    not a day folder ("2022-02-14", "2022_02_14")."""
    return bool(_YEAR_FOLDER_RE.match(name)) and not re.match(r'^\d{4}[-_.]\d', name)


def _year_folders(root: str) -> list:
    """Return (label, path) for each year folder in root, or root itself as
    the one folder if it holds none."""
    years = sorted(d for d in os.listdir(root)
                   if _YEAR_FOLDER_RE.match(d) and os.path.isdir(os.path.join(root, d)))
    return [(y, os.path.join(root, y)) for y in years] or [(os.path.basename(os.path.normpath(root)), root)]


def _media_by_kind(root: str, tops: list) -> tuple:
    """Return (found, major, minor): found maps each year folder to
    {'photo': [paths relative to root], 'video': [...]}, searched at every
    depth with holding folders left out; major is the kind there is more of
    in all, minor the other."""
    found = {}
    for label, top in tops:
        kinds = found[label] = {'photo': [], 'video': []}
        for dirpath, dirs, files in os.walk(top):
            dirs[:] = sorted(d for d in dirs if d not in HOLDING_DIRS)
            for name in sorted(files):
                ext = pathlib.Path(name).suffix.lower()
                if ext in VIDEO_EXTS + CAMCORDER_EXTS:
                    kind = 'video'
                elif ext in MEDIA_EXTS:
                    kind = 'photo'
                else:
                    continue
                rel = os.path.relpath(os.path.join(dirpath, name), root)
                kinds[kind].append(rel.replace(os.sep, '/'))
    total = {k: sum(len(kinds[k]) for kinds in found.values()) for k in ('photo', 'video')}
    major, minor = ('photo', 'video') if total['photo'] >= total['video'] else ('video', 'photo')
    return found, major, minor


def opposite_type(root: str) -> dict:
    """Report photos filed among videos, or videos among photos, one year
    folder at a time. Whichever kind root holds more of decides what it is.
    Each year folder is searched at every depth, holding folders excepted.
    With no year folders in root, root itself is reported as one folder.
    Nothing is changed."""
    tops = _year_folders(root)
    found, major, minor = _media_by_kind(root, tops)
    total = {k: sum(len(kinds[k]) for kinds in found.values()) for k in ('photo', 'video')}
    counts = {f'{minor}s-in-{major}-folders': total[minor],
              'year-folders': len(tops),
              f'year-folders-with-{minor}s': sum(1 for kinds in found.values() if kinds[minor])}
    for label, kinds in found.items():
        for rel in kinds[minor]:
            print(f"{minor.upper()} IN {major.upper()} FOLDER: {rel}")
    for label, kinds in found.items():
        counts[label] = len(kinds[minor])
        print(f"{label}: {len(kinds[minor]):,} {minor}(s), {len(kinds[major]):,} {major}(s)")
    print(f"OPPOSITE TYPE: {total[minor]:,} {minor}(s) among {total[major]:,} {major}(s), in "
          f"{counts[f'year-folders-with-{minor}s']} of {len(tops)} year folder(s)")
    return counts


# ---------------- Other year ----------------

def other_year(root: str) -> dict:
    """Report photos and videos whose Date Taken (Media Created for a video)
    is in a different year from the year folder they are filed in. root is
    a year folder (D:\\Pictures\\2020, "2013 West"), or the folder holding
    the year folders, each then checked against its own year. Searched at
    every depth, holding folders excepted. A file with no Date Taken has no
    year to compare and is counted apart. Nothing is changed."""
    name = os.path.basename(os.path.normpath(os.path.abspath(root)))
    if _YEAR_FOLDER_RE.match(name):
        tops = [(name, root, '')]
    else:
        tops = [(y, p, f'{y}/') for y, p in _year_folders(root) if _YEAR_FOLDER_RE.match(y)]
    counts = Counter({'other-year': 0, 'no-date-taken': 0, 'media-checked': 0})
    years = Counter()
    for label, top, prefix in tops:
        year = int(label[:4])
        found = 0
        for rel, _name, full, ftype, _folders in _iter_media_deep(top):
            if not_media_kind(full):
                continue
            counts['media-checked'] += 1
            dt = read_metadata(full, ftype)['date_taken']
            if dt is None:
                counts['no-date-taken'] += 1
            elif dt.year != year:
                found += 1
                years[dt.year] += 1
                print(f"OTHER YEAR ({dt.year}): {prefix}{rel}")
        counts['other-year'] += found
        if prefix:
            print(f"{label}: {found:,} from another year")
    for y in sorted(years):
        counts[f'from-{y}'] = years[y]
    if not tops:
        print(f"OTHER YEAR: {name} is not a year folder and holds none; nothing to compare")
        return dict(counts)
    split = ', '.join(f'{y}: {n:,}' for y, n in sorted(years.items()))
    print(f"OTHER YEAR: {counts['other-year']:,} of {counts['media-checked']:,} media item(s) "
          f"are from a different year{f' ({split})' if split else ''}; "
          f"{counts['no-date-taken']:,} have no Date Taken")
    return dict(counts)


# ---------------- Find plist files ----------------

def find_plists(root: str) -> dict:
    """Report every file in root and every subfolder at any depth that is
    named as a photo or video but holds a plist, XMP or other XML text: an
    iPhone .AAE edit file or an XMP sidecar saved under a picture's name.
    Holding folders (_ads, _incomplete, _empty_folders) are searched too.
    Nothing is moved, renamed or deleted; the user decides what to do."""
    counts = Counter()
    exts = MEDIA_EXTS | set(CAMCORDER_EXTS)
    for dirpath, dirs, files in os.walk(root):
        dirs.sort()
        for name in sorted(files):
            if pathlib.Path(name).suffix.lower() not in exts:
                continue
            full = os.path.join(dirpath, name)
            kind = not_media_kind(full)
            if kind:
                counts[kind.replace(' ', '-') + '-files'] += 1
                rel = os.path.relpath(full, root).replace(os.sep, '/')
                print(f"NOT MEDIA ({kind} file named {pathlib.Path(name).suffix}): {rel}")
    total = sum(counts.values())
    counts['not-media'] = total
    print(f"FOUND {total:,} file(s) named as a photo or video that hold plist or XMP text. "
          "Nothing was changed; --move-junk sets them aside in _junk.")
    return dict(counts)


# ---------------- Final check report ----------------

# An audit workbook, whatever was put before or after "media_audit"
_AUDIT_FILE_RE = re.compile(r'media_audit.*\.xlsx$', re.IGNORECASE)

def _count_files(folder: str, skip_holding: bool = False) -> int:
    """Count the files in folder at every depth."""
    n = 0
    for _dirpath, dirs, files in os.walk(folder):
        if skip_holding:
            dirs[:] = [d for d in dirs if d not in HOLDING_DIRS]
        # The OCR text --read-screenshots saves is not a leftover file
        n += sum(1 for f in files if f != SCREENSHOT_TEXT_CSV)
    return n


def _media_type(folder: str) -> str:
    """Return 'photos' or 'videos', whichever kind folder holds more of at
    any depth (holding folders left out), or '' if it holds neither."""
    n = Counter()
    for _dirpath, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in HOLDING_DIRS]
        for name in files:
            ext = pathlib.Path(name).suffix.lower()
            if ext in VIDEO_EXTS + CAMCORDER_EXTS:
                n['videos'] += 1
            elif ext in MEDIA_EXTS:
                n['photos'] += 1
    if not n:
        return ''
    return 'photos' if n['photos'] >= n['videos'] else 'videos'


def _audit_prefix(folder: str) -> str:
    """Return the prefix an audit workbook in folder carries,
    "<folder name>_<photos|videos>_" (2014_videos_). A drive root has no
    name and a folder with no media no type; either part is then left out."""
    name = os.path.basename(os.path.normpath(os.path.abspath(folder)))
    return ''.join(f"{part}_" for part in (name, _media_type(folder)) if part)


def final_check(root: str, own_xlsx: Optional[str] = None, dry_run: bool = False) -> dict:
    """Report what the other phases left behind, one year folder at a time:
    files still in _ads, _incomplete and _junk, photos among videos (or
    videos among photos), subfolders --flatten did not remove, and audit
    workbooks. own_xlsx is the workbook this run is recorded in, which is
    not reported. With no year folders in root, root itself is reported as
    one folder. The only change made: an audit workbook whose name does not
    start with its folder's name and media type is renamed so that it does."""
    tops = _year_folders(root)
    found, major, minor = _media_by_kind(root, tops)
    opposite = f'{minor}s-in-{major}-folders'
    counts = Counter({'ads-files': 0, 'incomplete-files': 0, 'junk-files': 0, 'thumbnail-files': 0, opposite: 0,
                      'folders-not-flattened': 0, 'collisions': 0, 'collisions-identical': 0,
                      'collisions-different': 0, 'audit-files': 0,
                      'year-folders': len(tops), 'year-folders-with-oddities': 0})

    def is_audit(folder: str, name: str) -> bool:
        full = os.path.join(folder, name)
        return (bool(_AUDIT_FILE_RE.search(name)) and os.path.isfile(full)
                and not (own_xlsx and os.path.exists(own_xlsx) and os.path.samefile(full, own_xlsx)))

    def report_audit(folder: str, name: str, tally: Counter) -> None:
        """List one audit workbook, giving it its folder's name and media
        type as a prefix (2014_videos_) if it has none, so workbooks from
        different folders can be told apart once they are gathered in one
        place."""
        tally['audit-files'] += 1
        rel = os.path.relpath(os.path.join(folder, name), root).replace(os.sep, '/')
        new_name = _audit_prefix(folder) + name[name.lower().index('media_audit'):]
        if new_name.lower() == name.lower():
            print(f"AUDIT FILE: {rel}")
            return
        if os.path.exists(os.path.join(folder, new_name)):
            tally['audit-files-not-renamed'] += 1
            print(f"AUDIT FILE: {rel}")
            print(f"COLLISION, not renaming: {rel} ({new_name} exists)", file=sys.stderr)
            return
        if not dry_run:
            try:
                os.rename(os.path.join(folder, name), os.path.join(folder, new_name))
            except OSError as e:
                tally['failed'] += 1
                print(f"AUDIT FILE: {rel}")
                print(f"FAILED to rename {rel}: {e}", file=sys.stderr)
                return
        tally['audit-files-renamed'] += 1
        print(f"{'WOULD RENAME' if dry_run else 'RENAMED'} AUDIT FILE: {rel} -> {new_name}")

    if tops[0][1] != root:
        # Workbooks from runs on root itself sit beside the year folders
        for name in sorted(os.listdir(root)):
            if is_audit(root, name):
                report_audit(root, name, counts)
    summary = []
    for label, top in tops:
        year = Counter()
        for dirpath, dirs, files in os.walk(top):
            for name in sorted(files):
                if is_audit(dirpath, name):
                    report_audit(dirpath, name, year)
            for d in sorted(dirs):
                if d not in HOLDING_DIRS:
                    continue
                n = _count_files(os.path.join(dirpath, d))
                if not n:
                    continue
                key, tag = {QUARANTINE_DIR: ('ads-files', 'IN ADS'),
                            JUNK_DIR: ('junk-files', 'IN JUNK'),
                            THUMBNAILS_DIR: ('thumbnail-files', 'IN THUMBNAILS'),
                            SCREENSHOTS_DIR: ('screenshot-files', 'IN SCREENSHOTS'),
                            CONVERTED_DIR: ('converted-files', 'IN CONVERTED')}.get(d, ('incomplete-files', 'INCOMPLETE'))
                year[key] += n
                rel = os.path.relpath(os.path.join(dirpath, d), root).replace(os.sep, '/')
                print(f"{tag}: {rel} ({n:,} file(s))")
                if d == SCREENSHOTS_DIR:
                    # How many --categorize-screenshots put in each category
                    for _label, sub, _fits in SCREENSHOT_CATEGORIES:
                        cat = os.path.join(dirpath, d, sub)
                        n = _count_files(cat) if os.path.isdir(cat) else 0
                        if n:
                            year[f'screenshots-{_category_key(sub)}'] += n
                            print(f"SCREENSHOT CATEGORY {sub}: {rel}/{sub} ({n:,} file(s))")
            dirs[:] = [d for d in dirs if d not in HOLDING_DIRS]
        for rel in found[label][minor]:
            print(f"{minor.upper()} IN {major.upper()} FOLDER: {rel}")
        year[opposite] = len(found[label][minor])
        # Name clashes --flatten met: no plan is given, so the ones only
        # --apply-moves would meet (which need every file's date) are left out
        for src, dst in _collision_pairs(top, []):
            how = 'renamed with a date' if os.path.dirname(src) == top else 'left in its subfolder'
            try:
                same = os.path.getsize(src) == os.path.getsize(dst) and filecmp.cmp(src, dst, shallow=False)
            except OSError as e:
                year['failed'] += 1
                print(f"FAILED to compare {os.path.relpath(src, root)}: {e}", file=sys.stderr)
                continue
            verdict = 'identical' if same else 'different'
            year['collisions'] += 1
            year[f'collisions-{verdict}'] += 1
            pair = ' | '.join(os.path.relpath(p, root).replace(os.sep, '/') for p in (src, dst))
            print(f"COLLISION, {verdict} files ({how}): {pair}")
        named = set(_flatten_walk(top)[1])
        for d in sorted(os.listdir(top)):
            sub = os.path.join(top, d)
            if not os.path.isdir(sub) or d in HOLDING_DIRS:
                continue
            # With no year folders, root's own subfolders are named as they are
            rel = d if top == root else f"{label}/{d}"
            if sub in named:
                # --flatten leaves named folders (Emma, Hawaii) alone on purpose
                counts['named-folders'] += 1
                print(f"NAMED FOLDER (left as is): {rel} ({_count_files(sub, skip_holding=True):,} file(s))")
                continue
            year['folders-not-flattened'] += 1
            print(f"NOT FLATTENED: {rel} ({_count_files(sub, skip_holding=True):,} file(s))")
        counts.update(year)
        if any(year.values()):
            counts['year-folders-with-oddities'] += 1
        summary.append(
            f"{label}: {year['ads-files']:,} in _ads, {year['incomplete-files']:,} in _incomplete, "
            f"{year['junk-files']:,} in _junk, "
            # Only named when there are some, as few years have any
            + (f"{year['thumbnail-files']:,} in _thumbnails, " if year['thumbnail-files'] else '')
            + (f"{year['screenshot-files']:,} in _screenshots, " if year['screenshot-files'] else '')
            + (f"{year['converted-files']:,} in _converted, " if year['converted-files'] else '')
            + f"{year[opposite]:,} {minor}(s) among {major}s, "
            f"{year['folders-not-flattened']:,} folder(s) not flattened, "
            f"{year['collisions']:,} collision(s), "
            f"{year['audit-files']:,} audit file(s)" if any(year.values())
            else f"{label}: clean")
    for line in summary:
        print(line)
    print(f"FINAL CHECK: {counts['ads-files']:,} in _ads, {counts['incomplete-files']:,} in _incomplete, "
          f"{counts['junk-files']:,} in _junk, "
          + (f"{counts['thumbnail-files']:,} in _thumbnails, " if counts['thumbnail-files'] else '')
          + (f"{counts['screenshot-files']:,} in _screenshots, " if counts['screenshot-files'] else '')
          + (f"{counts['converted-files']:,} in _converted, " if counts['converted-files'] else '')
          + f"{counts[opposite]:,} {minor}(s) among {major}s, "
          f"{counts['folders-not-flattened']:,} folder(s) not flattened, "
          f"{counts['collisions']:,} collision(s) "
          f"({counts['collisions-identical']:,} identical, {counts['collisions-different']:,} different), "
          f"{counts['audit-files']:,} audit file(s); "
          f"{counts['year-folders-with-oddities']} of {len(tops)} year folder(s) have something left")
    return dict(counts)


# ---------------- Quarantine ad images and videos ----------------

# Filename stems that ad images and videos are saved under:
#   0c4cda27-b4cc-4e92-a446-d6b780f24a64   UUID
#   bed51b94a_1595                         9-char hex id (with a letter, so
#                                          20231220_142355 is safe) + number
#   gmsnet2                                gmsnet + optional number
#   news_images%2F1714658759372            news_images + URL-encoded "/" + number
#   UnityAdsCache-3d4c8e33...b18d2091      UnityAdsCache- + 64-char hex hash
#   54ac2fda0a6755305200011c-b30-600       24-char hex id + one or more
#   55d58970f6cd4574f635d6e3_568-1443241239
#                                          -/_ separated letter-digit parts
#   Update_Now_Video_V2_720x1280_15s___fudxlv
#                                          pixel dimensions somewhere in the
#                                          name, ending ___ + 6-char id
#   492887-1648448524975-3d62u             id + 13-digit millisecond time
#                                          + 5-char id (game ad creatives)
#   __d2duuy9yo5pldo.cloudfront.net_codigames_6e945046-...
#                                          a CDN address saved as the name
#   lbay6fy2_fftxeca_itehyhqsmpyyszx7      8, 7 and 16 lowercase letters and
#                                          digits joined by _
#   icon                                   an app's icon
#   scribble2mammoth_over@2x               a kids' app button image: any
#                                          name ending _over@2x
#   glority_cache_1656951098314            a plant-ID app's cache: anything
#                                          starting glority_cach
#   2#xff0000ff#0#1, 32#xffa2defe          a number, #x + 8-digit ARGB colour,
#                                          then optional #<number> parts
# optionally followed by the _YYYY-MM-DD suffix --flatten or --apply-moves
# adds, or a " (2)" copy marker.
_AD_NAME_RE = re.compile(
    r'(?:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
    r'|(?=\d*[a-f])[0-9a-f]{9}_\d+'
    r'|gmsnet\d*'
    r'|news_images%2F\d+'
    r'|UnityAdsCache-[0-9a-f]{64}'
    r'|(?=\d*[a-f])[0-9a-f]{24}(?:[-_][0-9a-z]+)+'
    r'|.*(?<!\d)\d{3,4}x\d{3,4}(?!\d).*___[0-9a-z]{6}'
    r'|\d{4,7}-1\d{12}-[0-9a-z]{5}'
    r'|_*[0-9a-z-]+\.cloudfront\.net_.+'
    r'|(?=[0-9_]*[a-z])[0-9a-z]{8}_[0-9a-z]{7}_[0-9a-z]{16}'
    r'|icon'
    r'|.+_over@2x'
    r'|glority_cach.*'
    r'|\d+#x[0-9a-f]{8}(?:#\d+)*)'
    r'(?:_\d{4}-\d{2}-\d{2})?(?: \(\d+\))?',
    re.IGNORECASE)

# Stems that mark a .raw file as an ad: raw pixel dumps games write
# (draw_title.raw, draw_subtitle.raw). Only when the file is not a camera RAW,
# which starts with a TIFF or Panasonic header.
_AD_RAW_NAME_RE = re.compile(r'draw_[a-z_]+(?:_\d{4}-\d{2}-\d{2})?(?: \(\d+\))?', re.IGNORECASE)
_CAMERA_RAW_HEADERS = (b'II*\x00', b'MM\x00*', b'IIU\x00')


# Stems that mark a video (only) as an ad, with the same optional suffixes:
#   32129eda9b8e718c5277, vuyyzy0brvod5gcaocnv, agqnsutqkbwulksalejd
#       20 lowercase letters and digits with at least one letter. Lowercase
#       only, so camera names such as VID20231220142355123 are safe.
#   313e81d7...daa11f.mp4-720x1280-h264-Q2, peacock_..._rev-720x1280-Q2
#       ends in -<width>x<height>-Q2 or -<width>x<height>-h264-Q2, the
#       transcode tag ad networks append
#   d5a210d011c47b8300bb8034048719a9
#       32-character lowercase hex hash
_AD_VIDEO_NAME_RE = re.compile(
    r'(?:(?=\d*[a-z])[0-9a-z]{20}'
    r'|[0-9a-f]{32}'
    r'|.*-\d{3,4}x\d{3,4}(?:-h264)?-Q2)'
    r'(?:_\d{4}-\d{2}-\d{2})?(?: \(\d+\))?')


def is_ad_name(name: str) -> bool:
    p = pathlib.Path(name)
    ext = p.suffix.lower()
    if ext == '.raw':
        return _AD_RAW_NAME_RE.fullmatch(p.stem) is not None
    if _AD_NAME_RE.fullmatch(p.stem):
        return True
    # No rule for BMP: numbered BMPs (8824_1269.bmp, imagebmp (5).bmp) are as
    # often the user's own pictures as game ads, and names cannot tell them apart
    return ext in VIDEO_EXTS and _AD_VIDEO_NAME_RE.fullmatch(p.stem) is not None


def _is_camera_raw(path: str) -> bool:
    try:
        with open(path, 'rb') as f:
            return f.read(4) in _CAMERA_RAW_HEADERS
    except OSError:
        return True  # cannot tell: leave it alone


def quarantine_ads(root: str, dry_run: bool = False) -> dict:
    """Move ad images and videos from root and every subfolder straight into
    root/_ads, flat (see _flat_dest). A file is an ad only if its name matches
    AND it has no camera info (EXIF Make/Model for a photo, a device-make tag
    for a video); name matches with camera info are kept and listed. Given the
    folder that holds the year folders (E:\\Pictures), an ad in a year folder
    goes into that year's own _ads (2022/Temp/ad.png -> 2022/_ads/ad.png),
    not one _ads for every year.
    Emptied folders are left for --flatten or the cleanup script."""
    counts = Counter()
    claimed = set()
    if not HAS_PIL:
        # Without Pillow the camera check cannot run, and name alone is not enough
        print('Pillow required to check for camera info; pip install "pillow>=10.0"', file=sys.stderr)
        return {}
    verb = 'WOULD QUARANTINE' if dry_run else 'QUARANTINED'
    root = os.path.normpath(root)
    # A root that is a year folder itself splits no further: its 2022-02-14
    # day folders are not years
    years = set() if _is_year_folder(os.path.basename(root)) else {
        d for d in os.listdir(root) if _is_year_folder(d) and os.path.isdir(os.path.join(root, d))}
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        for name in sorted(files):
            ext = pathlib.Path(name).suffix.lower()
            if (ext not in MEDIA_EXTS and ext != '.raw') or not is_ad_name(name):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if ext == '.raw':
                # A game's raw pixel dump has no metadata to check; a camera
                # RAW is recognised by its header and kept
                camera = 'camera RAW header' if _is_camera_raw(full) else None
                taken = None
            else:
                ftype = detect_type(full) or ext
                meta = read_metadata(full, ftype)
                camera, taken = meta['camera'], meta['date_taken']
            if camera:
                counts['kept-camera-info'] += 1
                print(f"KEPT (camera: {camera}): {rel}")
                continue
            year, _, rest = rel.partition(os.sep)
            if rest and year in years:
                dst = _flat_dest(os.path.join(root, year, QUARANTINE_DIR), rest, claimed, taken is None)
            else:
                dst = _flat_dest(os.path.join(root, QUARANTINE_DIR), rel, claimed, taken is None)
            if dst is None:
                counts['collision'] += 1
                print(f"COLLISION, skipping: {rel}", file=sys.stderr)
                continue
            if not dry_run:
                try:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.move(full, dst)
                except OSError as e:
                    counts['failed'] += 1
                    print(f"FAILED {rel}: {e}", file=sys.stderr)
                    continue
            counts['quarantined'] += 1
            print(f"{verb}: {rel.replace(os.sep, '/')} -> {os.path.relpath(dst, root).replace(os.sep, '/')}")
    return dict(counts)


# ---------------- Move incomplete files ----------------

def _has_no_data(path: str) -> bool:
    """True when a file is 0 bytes or contains nothing but null bytes."""
    with open(path, 'rb') as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                return True
            if chunk.count(0) != len(chunk):
                return False


# Byte width of each fixed-size MTP data type (int8 to uint128). 0xFFFF is a
# string: a 1-byte character count, then that many UTF-16 characters.
_MTP_TYPE_WIDTHS = {1: 1, 2: 1, 3: 2, 4: 2, 5: 4, 6: 4, 7: 8, 8: 8, 9: 16, 10: 16}
_MTP_MAX_SIZE = 64 * 1024


def _is_mtp_prop_list(path: str) -> bool:
    """True when a file is an MTP object property list rather than media.
    When a copy from a phone over MTP fails, Windows can leave the object's
    property list (date created, file name, size, ...) under the photo's own
    name, with none of the picture's bytes. The list is a 4-byte count, then
    that many entries of handle (4 bytes), property code (2), data type (2)
    and value. It must parse to the exact end of the file, with every
    property code in the MTP range 0xD000 to 0xDFFF."""
    size = os.path.getsize(path)
    if size < 16 or size > _MTP_MAX_SIZE:
        return False
    with open(path, 'rb') as f:
        data = f.read()
    count = struct.unpack_from('<I', data, 0)[0]
    if count == 0 or count * 12 > len(data):
        return False
    pos = 4
    for _ in range(count):
        if pos + 8 > len(data):
            return False
        code, dtype = struct.unpack_from('<HH', data, pos + 4)
        pos += 8
        if not 0xD000 <= code <= 0xDFFF:
            return False
        if dtype == 0xFFFF:
            if pos >= len(data):
                return False
            pos += 1 + 2 * data[pos]
        elif dtype in _MTP_TYPE_WIDTHS:
            pos += _MTP_TYPE_WIDTHS[dtype]
        else:
            return False
    return pos == len(data)


def _incomplete_kind(path: str) -> Optional[str]:
    """Return why a media file is incomplete, or None if it is not: 'empty'
    (0 bytes), 'null-filled' (nothing but null bytes), 'transfer-stub' (an
    MTP property list left by a failed phone copy, see _is_mtp_prop_list),
    or 'no-video-header' (a video with no moov atom: a stub or a truncated
    copy, which no player can open)."""
    if os.path.getsize(path) == 0:
        return 'empty'
    if _is_mtp_prop_list(path):
        return 'transfer-stub'
    if pathlib.Path(path).suffix.lower() in VIDEO_EXTS:
        if _mp4_header_atoms(path) is not None:
            return None
        if _has_no_data(path):
            return 'null-filled'
        # A photo wearing a video extension is misnamed, not incomplete
        return 'no-video-header' if detect_type(path) in (None,) + VIDEO_EXTS else None
    return 'null-filled' if _has_no_data(path) else None


def _fold_legacy_no_data(root: str, dry_run: bool, counts: Counter, claimed: set) -> None:
    """Move what an earlier version put in root/_no-image-data straight into
    root/_incomplete, flat (see _flat_dest)."""
    legacy = os.path.join(root, LEGACY_NO_DATA_DIR)
    if not os.path.isdir(legacy):
        return
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    for dirpath, dirs, files in os.walk(legacy, topdown=False):
        for name in sorted(files):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, legacy)
            dst = _flat_dest(os.path.join(root, INCOMPLETE_DIR), rel, claimed, True)
            if dst is None:
                counts['collision'] += 1
                print(f"COLLISION, skipping: {LEGACY_NO_DATA_DIR}{os.sep}{rel}", file=sys.stderr)
                continue
            if not dry_run:
                try:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.move(full, dst)
                except OSError as e:
                    counts['failed'] += 1
                    print(f"FAILED {LEGACY_NO_DATA_DIR}{os.sep}{rel}: {e}", file=sys.stderr)
                    continue
            counts['moved-from-' + LEGACY_NO_DATA_DIR] += 1
        if not dry_run and not os.listdir(dirpath):
            os.rmdir(dirpath)
    n = counts['moved-from-' + LEGACY_NO_DATA_DIR]
    if n:
        print(f"{verb}: {n} file(s) from {LEGACY_NO_DATA_DIR} into {INCOMPLETE_DIR}")


def move_incomplete(root: str, dry_run: bool = False) -> dict:
    """Move incomplete media files (see _incomplete_kind) from root and every
    subfolder straight into root/_incomplete, flat (see _flat_dest). Emptied
    folders are left for --flatten or the cleanup script."""
    counts = Counter()
    claimed = set()
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    _fold_legacy_no_data(root, dry_run, counts, claimed)
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        for name in sorted(files):
            if pathlib.Path(name).suffix.lower() not in MEDIA_EXTS:
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            try:
                kind = _incomplete_kind(full)
            except OSError as e:
                counts['failed'] += 1
                print(f"FAILED {rel}: {e}", file=sys.stderr)
                continue
            if kind is None:
                continue
            try:
                ftype = detect_type(full) or pathlib.Path(name).suffix.lower()
                taken = read_metadata(full, ftype)['date_taken']
            except Exception:
                taken = None  # a broken file's metadata is often unreadable
            dst = _flat_dest(os.path.join(root, INCOMPLETE_DIR), rel, claimed, taken is None)
            if dst is None:
                counts['collision'] += 1
                print(f"COLLISION, skipping: {rel}", file=sys.stderr)
                continue
            if not dry_run:
                try:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.move(full, dst)
                except OSError as e:
                    counts['failed'] += 1
                    print(f"FAILED {rel}: {e}", file=sys.stderr)
                    continue
            counts['moved-' + kind] += 1
            print(f"{verb} ({kind}): {rel} -> {os.path.relpath(dst, root)}")
    return dict(counts)


# ---------------- Fix extensions ----------------

# The extensions that name the same format as each one _detect_format
# returns. A file already carrying one of them is left alone.
EXT_EQUIVALENTS = {
    '.jpg': ('.jpg', '.jpeg'),
    '.tif': ('.tif', '.tiff'),
    '.heic': ('.heic', '.heif'),
    '.m2ts': ('.m2ts', '.mts'),
    # DVD (.vob) and JVC/Panasonic camcorder (.mod) files are MPEG too
    '.mpg': ('.mpg', '.mpeg', '.mpe', '.vob', '.mod'),
    # The same container holds Windows Media audio
    '.wmv': ('.wmv', '.asf', '.wma'),
    '.avi': ('.avi', '.divx'),
}

# Files --fix-extensions looks at: those named as a photo or video, and
# those with no extension at all. Anything else (an .m4a song, a .docx) is
# never renamed, whatever its first bytes say.
_RENAMEABLE_EXTS = (MEDIA_EXTS | set(CAMCORDER_EXTS)
                    | {e for same in EXT_EQUIVALENTS.values() for e in same} | {''})


def _detect_format(path: str) -> Optional[str]:
    """detect_type, plus the camcorder and older video formats that only
    --fix-extensions and --flatten deal with (M2TS, MPEG, WMV, AVI)."""
    real = detect_type(path)
    if real:
        return real
    try:
        with open(path, 'rb') as f:
            h = f.read(200)
    except OSError:
        return None
    if len(h) < 12:
        return None
    # AVCHD: 192-byte packets, sync byte 0x47 after a 4-byte timecode
    if len(h) >= 197 and h[4] == 0x47 and h[196] == 0x47:
        return '.m2ts'
    # MPEG program stream (pack header) or bare video stream (sequence header)
    if h[:3] == b'\x00\x00\x01' and h[3] in (0xBA, 0xB3):
        return '.mpg'
    # ASF container header GUID
    if h[:8] == b'\x30\x26\xb2\x75\x8e\x66\xcf\x11':
        return '.wmv'
    if h[:4] == b'RIFF' and h[8:12] == b'AVI ':
        return '.avi'
    return None


def fix_extensions(root: str, dry_run: bool = False) -> dict:
    """Rename every photo and video in root and every subfolder, holding
    folders excepted, whose extension does not match the format its first
    bytes show (a HEIC named IMG_1.PNG becomes IMG_1.HEIC), keeping the
    extension's case. A name that is already taken, or that another file in
    the folder is being renamed to, is a COLLISION and the file is left
    alone. Empty files, unknown formats and plist or XMP text named as a
    photo are reported and left alone."""
    counts = Counter()
    verb = 'WOULD RENAME' if dry_run else 'RENAMED'
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        claimed = set()
        for name in sorted(files):
            p = pathlib.Path(name)
            ext = p.suffix.lower()
            if ext not in _RENAMEABLE_EXTS:
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if _is_appledouble(full):
                continue  # --move-junk sets these aside
            try:
                size = os.path.getsize(full)
            except OSError as e:
                counts['failed'] += 1
                print(f"FAILED {rel}: {e}", file=sys.stderr)
                continue
            if size == 0:
                if ext:
                    counts['empty'] += 1
                    print(f"EMPTY (0 bytes, left for --move-incomplete): {rel}", file=sys.stderr)
                continue
            real = _detect_format(full)
            if real is None:
                kind = not_media_kind(full)
                if kind:
                    _report_not_media(rel, kind, counts)
                elif ext in MEDIA_EXTS and _is_mtp_prop_list(full):
                    counts['transfer-stub'] += 1
                    print(f"TRANSFER STUB (no picture, left for --move-incomplete): {rel}", file=sys.stderr)
                elif ext in MEDIA_EXTS or ext in CAMCORDER_EXTS:
                    counts['unknown-format'] += 1
                    print(f"UNKNOWN FORMAT (left alone): {rel}", file=sys.stderr)
                continue
            if ext in EXT_EQUIVALENTS.get(real, (real,)):
                counts['correct'] += 1
                continue
            new_ext = real.upper() if p.suffix.upper() == p.suffix else real
            new_name = (p.stem if ext else name) + new_ext
            dst = os.path.join(dirpath, new_name)
            if new_name.lower() in claimed or os.path.lexists(dst):
                counts['collision'] += 1
                print(f"COLLISION, not renaming: {rel} ({new_name} is taken)", file=sys.stderr)
                continue
            if not dry_run:
                try:
                    os.rename(full, dst)
                except OSError as e:
                    counts['failed'] += 1
                    print(f"FAILED to rename {rel}: {e}", file=sys.stderr)
                    continue
            claimed.add(new_name.lower())
            counts['renamed'] += 1
            print(f"{verb}: {rel} -> {new_name} (really {real.lstrip('.').upper()})")
    return dict(counts)


# ---------------- Move junk files aside ----------------

# Thumbnail caches Windows leaves in picture folders (usually hidden). Whole
# names, not a pattern: "west sucking thumb.jpg" is a photo.
THUMBS_NAMES = ('thumbs.db', 'ehthumbs.db', 'ehthumbs_vista.db')

# Phone gallery thumbnails are named by number and are at most 1024 pixels
# on the long side (most are 512 to 640); a real photo or screenshot is
# larger. Older phones number them from 1 (1234.jpg); Android 11 and later
# number media from 1000000000 (1000000714.jpg, BUG-41). Longer numbers,
# such as the 19 digit names some apps give full size photos, are not
# thumbnails. A _<date> suffix is allowed, as --flatten adds one when the
# name is already taken (1000000127_2024-10-15.jpg).
PHONE_THUMB_MAX_EDGE = 1024
_PHONE_THUMB_NAME_RE = re.compile(r'^\d{1,10}(?:_\d{4}-\d{2}-\d{2})?(?: \(\d+\))?$')

# Thumbnails a backup, gallery or web album saves beside or apart from the
# photo, named for it (thumb_IMG_1234.jpg, IMG_1234_thumb.jpg,
# IMG_1234.thumb.jpg, IMG_1234-thumbnail.jpg, tn_IMG_1234.jpg). The marker
# must be joined to the name by _ - or . so "west sucking thumb.jpg" is safe.
_THUMB_MARKER_RE = re.compile(
    r'^(?:thumb|thumbnail|tn)[_.-].|[_.-](?:thumb|thumbs|thumbnail)(?: \(\d+\))?$', re.IGNORECASE)
# Folders a phone, backup or photo app keeps thumbnails in (Android
# DCIM/.thumbnails, an iPhone backup's Thumbnails, a web album's thumbs).
# Any small picture with no camera info inside one, at any depth, is a
# thumbnail.
THUMB_FOLDER_NAMES = ('.thumbnails', 'thumbnails', '.thumbs', 'thumbs', '.thumb', 'thumb')
# Thumbnail extensions --move-thumbnails looks at by name and size
THUMB_PICTURE_EXTS = ('.jpg', '.jpeg', '.png')
# Thumbnail cache files that hold many thumbnails in a format nothing on
# Windows opens: iTunes' iPhone and iPod "Photo Cache" (F1019_1.ithmb), and
# Android's gallery cache (.thumbdata3--1967290299). Moved with no date
# check, since no step can date them.
_THUMB_CACHE_RE = re.compile(r'(?:\.ithmb|^\.?thumbdata\d*(?:-.*)?)$', re.IGNORECASE)

# Screenshots, by the names phones and computers give them (each may carry a
# copy marker or more after the part shown):
#   Android, Samsung, Pixel, Xiaomi  Screenshot_20231220-142355.png,
#                                    Screenshot_20231220_142355_Chrome.jpg
#   Windows                          Screenshot (12).png,
#                                    Screenshot 2023-12-20 142355.png
#   macOS                            Screen Shot 2023-12-20 at 2.23.55 PM.png,
#                                    Screenshot 2023-12-20 at 14.23.55.png
#   Linux (GNOME)                    Screenshot from 2023-12-20 14-23-55.png
#   other tools                      screencap, Screen Capture, ScreenClip
#   macOS in other languages         Bildschirmfoto, Capture d'écran,
#                                    Captura de pantalla, Schermata,
#                                    Schermafbeelding, Skärmavbild,
#                                    Снимок экрана, スクリーンショット, 截屏
# iPhone screenshots are named IMG_1234.PNG like photos, so they are found by
# the "Screenshot" tag iOS (and macOS) writes in EXIF UserComment or XMP.
_SCREENSHOT_NAME_RE = re.compile(
    r"^(?:screen[ _-]?shots?|screen[ _-]?cap(?:ture)?|screen[ _-]?clip|bildschirmfoto"
    r"|capture[ _-]d[’'`]?[ _-]?[ée]cran|captura[ _-]de[ _-]pantalla|schermata|schermafbeelding"
    r"|sk[äa]rmavbild|снимок[ _-]экрана|スクリーンショット|截屏|屏幕截图|屏幕快照)(?![a-z])",
    re.IGNORECASE)
_SCREENSHOT_XMP_RE = re.compile(r'UserComment.{0,400}?Screenshot', re.IGNORECASE | re.DOTALL)
SCREENSHOT_EXTS = ('.png', '.jpg', '.jpeg', '.heic')

# Text sidecars that hold no image: an Apple property list, or an XMP
# metadata file an editor such as Lightroom writes beside a photo
JUNK_TEXT_EXTS = ('.plist', '.xmp')

# First four bytes of an AppleDouble file, the "._name" sidecar macOS writes
# beside every file it copies to a non-Mac drive
APPLEDOUBLE_MAGIC = b'\x00\x05\x16\x07'


def _is_appledouble(full: str) -> bool:
    """True for a macOS "._" sidecar. The name alone is not trusted: the file
    must also open with the AppleDouble signature, so a picture that merely
    starts with "._" is kept."""
    if not os.path.basename(full).startswith('._'):
        return False
    try:
        with open(full, 'rb') as f:
            return f.read(4) == APPLEDOUBLE_MAGIC
    except OSError:
        return False


def _move_to_junk(root: str, full: str, counts: Counter, dry_run: bool, claimed: set,
                  holding: str = JUNK_DIR) -> Optional[str]:
    """Move full straight into root/_junk (or the holding folder given),
    flat (see _flat_dest), so the user can look it over and delete it. Never
    overwrites: when both names are taken there it is reported as a
    COLLISION and the file stays. Returns the path in the holding folder
    relative to root if the file was (or, in a dry run, would be) moved,
    else None."""
    rel = os.path.relpath(full, root)
    dst = _flat_dest(os.path.join(root, holding), rel, claimed)
    if dst is None:
        counts['collision'] += 1
        print(f"COLLISION, skipping: {rel} (its name is taken in {holding})", file=sys.stderr)
        return None
    if not dry_run:
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.rename(full, dst)
        except OSError:
            try:
                # Another drive, or a read-only Thumbs.db: copy then remove
                shutil.move(full, dst)
            except OSError as e:
                counts['failed'] += 1
                print(f"FAILED {rel}: {e}", file=sys.stderr)
                return None
    return os.path.relpath(dst, root)


def is_phone_thumbnail(full: str) -> bool:
    """True for a preview a phone's gallery made of a photo or video
    (DCIM/.thumbnails/1234.jpg), which an import can bring along loose in a
    dated folder: a JPEG named only by a number (a copy ending such as
    " (2)" allowed), no larger than PHONE_THUMB_MAX_EDGE on its long side,
    with no camera Make or Model. A Date Taken does not count against it,
    since --fill-blanks may already have written the folder's date."""
    p = pathlib.Path(full)
    if p.suffix.lower() not in ('.jpg', '.jpeg') or not _PHONE_THUMB_NAME_RE.match(p.stem) or not HAS_PIL:
        return False
    try:
        with Image.open(full) as img:
            # Pillow calls a JPEG with a second picture inside it MPO
            if img.format not in ('JPEG', 'MPO') or max(img.size) > PHONE_THUMB_MAX_EDGE:
                return False
    except Exception:
        return False
    return _camera(_pil_meta(full)) is None


def _small_picture_without_camera(full: str) -> bool:
    """True for a JPEG or PNG no larger than PHONE_THUMB_MAX_EDGE on its long
    side, with no camera Make or Model."""
    if not HAS_PIL:
        return False
    try:
        with Image.open(full) as img:
            if img.format not in ('JPEG', 'MPO', 'PNG') or max(img.size) > PHONE_THUMB_MAX_EDGE:
                return False
    except Exception:
        return False
    return _camera(_pil_meta(full)) is None


def thumbnail_kind(full: str, root: str) -> Optional[str]:
    """What kind of thumbnail full is, or None for anything else:
    'phone' for a phone gallery thumbnail (see is_phone_thumbnail);
    'backup' for a small picture with no camera info that is named as a
    thumbnail (IMG_1234_thumb.jpg, thumb_IMG_1234.jpg) or sits in a thumbnail
    folder (.thumbnails, Thumbs) below root; 'cache' for a thumbnail cache
    file (F1019_1.ithmb, .thumbdata3--1967290299)."""
    p = pathlib.Path(full)
    if _THUMB_CACHE_RE.search(p.name):
        return 'cache'
    if p.suffix.lower() not in THUMB_PICTURE_EXTS:
        return None
    if is_phone_thumbnail(full):
        return 'phone'
    folders = pathlib.Path(os.path.relpath(full, root)).parent.parts
    if ((_THUMB_MARKER_RE.search(p.stem) or any(f.lower() in THUMB_FOLDER_NAMES for f in folders))
            and _small_picture_without_camera(full)):
        return 'backup'
    return None


def _screenshot_tag(full: str) -> bool:
    """True when the picture carries the "Screenshot" tag iOS and macOS write
    in EXIF UserComment, or in XMP."""
    if not HAS_PIL:
        return False
    try:
        with Image.open(full) as img:
            comment = img.getexif().get_ifd(0x8769).get(0x9286)
            if isinstance(comment, bytes):
                # The first 8 bytes name the character set (ASCII, UNICODE)
                comment = comment[8:].decode('utf-16' if comment[:7] == b'UNICODE' else 'latin-1', 'replace')
            if comment and comment.strip('\x00 ').lower() == 'screenshot':
                return True
            xmp = img.info.get('XML:com.adobe.xmp') or img.info.get('xmp') or ''
            if isinstance(xmp, bytes):
                xmp = xmp.decode('utf-8', 'replace')
            return bool(_SCREENSHOT_XMP_RE.search(xmp))
    except Exception:
        return False


def screenshot_reason(full: str) -> Optional[str]:
    """Why full is a screenshot ('name' or 'tag'), or None: a PNG, JPEG or
    HEIC with no camera Make or Model whose name is one phones and computers
    give screenshots (see _SCREENSHOT_NAME_RE), or that carries the
    "Screenshot" tag iPhones write. A picture with camera info is a photo,
    whatever it is called."""
    p = pathlib.Path(full)
    if p.suffix.lower() not in SCREENSHOT_EXTS:
        return None
    if _SCREENSHOT_NAME_RE.match(p.stem):
        reason = 'name'
    elif _screenshot_tag(full):
        reason = 'tag'
    else:
        return None
    return reason if _camera(_pil_meta(full)) is None else None


def move_junk(root: str, dry_run: bool = False) -> dict:
    """Move every .AAE file (iPhone edit sidecar), Windows thumbnail cache
    (Thumbs.db), macOS "._" sidecar, .plist and .xmp file, and every file
    named as a photo or video that is really plist, XMP or XML text (see
    not_media_kind) in root and every subfolder straight into root/_junk,
    flat. Nothing is deleted: the user looks them over and deletes them.
    Emptied folders are left for --flatten or the cleanup script. Phone
    gallery thumbnails are left alone: --move-thumbnails sets them aside once
    they have a date (BUG-34)."""
    counts = Counter()
    claimed = set()
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    media_exts = MEDIA_EXTS | set(CAMCORDER_EXTS)
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        for name in sorted(files):
            full = os.path.join(dirpath, name)
            ext = pathlib.Path(name).suffix
            # Checked first: "._IMG_0001.AAE" is a sidecar, not an AAE file
            if _is_appledouble(full):
                kind, label = 'moved-mac-sidecars', 'Mac sidecar'
            elif ext.lower() == '.aae':
                kind, label = 'moved-aae', 'AAE'
            elif name.lower() in THUMBS_NAMES:
                kind, label = 'moved-thumbs', 'thumbnail cache'
            elif ext.lower() in JUNK_TEXT_EXTS:
                kind, label = 'moved-plist-xmp', ext.lstrip('.').upper() + ' file'
            elif ext.lower() in media_exts and (text_kind := not_media_kind(full)):
                kind, label = 'moved-not-media', f"{text_kind} file named {ext}"
            else:
                continue
            dst = _move_to_junk(root, full, counts, dry_run, claimed)
            if dst is None:
                continue
            counts[kind] += 1
            print(f"{verb} ({label}): {os.path.relpath(full, root)} -> {dst}")
    return dict(counts)


_THUMBNAIL_LABELS = {
    'phone': ('moved-phone-thumbnails', 'phone thumbnail'),
    'backup': ('moved-backup-thumbnails', 'backup thumbnail'),
    'cache': ('moved-thumbnail-caches', 'thumbnail cache file'),
}


def _date_taken(full: str) -> Optional[datetime.datetime]:
    """The file's Date Taken, as every other phase reads it."""
    ftype = detect_type(full)
    return read_metadata(full, ftype).get('date_taken') if ftype else None


def move_thumbnails(root: str, dry_run: bool = False) -> dict:
    """Move every thumbnail (see thumbnail_kind) in root and every subfolder
    straight into root/_thumbnails, flat, for the user to compare with their
    photos. Optional and not part of --all. A thumbnail picture with no Date
    Taken yet is left where it is: once it leaves its dated folder every step
    skips it, so its date would be lost (BUG-34). Run --fill-blanks first.
    Thumbnail cache files cannot be dated, so they move as they are. Nothing
    is deleted."""
    counts = Counter()
    claimed = set()
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        for name in sorted(files):
            full = os.path.join(dirpath, name)
            kind = thumbnail_kind(full, root)
            if kind is None:
                continue
            rel = os.path.relpath(full, root)
            if kind != 'cache' and _date_taken(full) is None:
                counts['left-undated'] += 1
                print(f"LEFT (no Date Taken yet; run --fill-blanks first): {rel}", file=sys.stderr)
                continue
            dst = _move_to_junk(root, full, counts, dry_run, claimed, THUMBNAILS_DIR)
            if dst is None:
                continue
            key, label = _THUMBNAIL_LABELS[kind]
            counts[key] += 1
            print(f"{verb} ({label}): {rel} -> {dst}")
    return dict(counts)


def move_screenshots(root: str, dry_run: bool = False) -> dict:
    """Move every screenshot (see screenshot_reason) in root and every
    subfolder straight into root/_screenshots, flat, so they can be looked
    through apart from the photos. Optional and not part of --all. As with
    thumbnails, one with no Date Taken yet is left where it is and listed, so
    it keeps its folder's date: run --fill-blanks first. Nothing is
    deleted."""
    counts = Counter()
    claimed = set()
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    for dirpath, dirs, files in os.walk(root):
        _prune_holding(dirs)
        dirs.sort()
        for name in sorted(files):
            full = os.path.join(dirpath, name)
            reason = screenshot_reason(full)
            if reason is None:
                continue
            rel = os.path.relpath(full, root)
            if _date_taken(full) is None:
                counts['left-undated'] += 1
                print(f"LEFT (no Date Taken yet; run --fill-blanks first): {rel}", file=sys.stderr)
                continue
            dst = _move_to_junk(root, full, counts, dry_run, claimed, SCREENSHOTS_DIR)
            if dst is None:
                continue
            counts['moved-screenshots'] += 1
            print(f"{verb} (screenshot, by {reason}): {rel} -> {dst}")
    return dict(counts)


# Pictures in _screenshots that --read-screenshots reads the text in
OCR_EXTS = SCREENSHOT_EXTS + ('.bmp', '.gif', '.tif', '.tiff', '.webp')
SCREENSHOT_TEXT_COLUMNS = ('Name', 'Text', 'Date read', 'Size', 'Modified')
# Screenshots read per call of the OCR helper; the CSV is saved after each,
# so a run stopped part way keeps what it has read
OCR_BATCH = 100
_OCR_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Read-ScreenshotText.ps1')


class OcrUnavailable(Exception):
    """The OCR engine could not be started at all (as opposed to one picture
    that could not be read)."""


def _windows_ocr(paths: list) -> dict:
    """Read the text in each picture with the OCR built into Windows, on this
    PC with no internet connection. Returns {path: (text, error)}, where
    error is None when the picture was read (text may be ''). Raises
    OcrUnavailable when Windows OCR cannot be used at all."""
    # Only Windows PowerShell 5.1 can load the WinRT OCR types; pwsh cannot
    exe = shutil.which('powershell') if os.name == 'nt' else None
    if not exe:
        raise OcrUnavailable('Windows OCR needs Windows PowerShell (powershell.exe), '
                             'which is only on Windows')
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.txt', delete=False) as f:
        f.write('\n'.join(paths))
        listfile = f.name
    try:
        r = subprocess.run([exe, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', _OCR_SCRIPT,
                            '-ListFile', listfile],
                           capture_output=True, timeout=60 + 10 * len(paths))
    except (OSError, subprocess.TimeoutExpired) as e:
        raise OcrUnavailable(f'Windows OCR did not run: {e}')
    finally:
        os.unlink(listfile)
    if r.returncode != 0:
        err = r.stderr.decode('utf-8', 'replace').strip() or f'exit code {r.returncode}'
        raise OcrUnavailable(f'Windows OCR did not run: {err}')
    found = {}
    for line in r.stdout.decode('utf-8', 'replace').splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        found[item['path']] = (item.get('text') or '', item.get('error'))
    return {p: found.get(p, ('', 'no result from Windows OCR')) for p in paths}


def _read_screenshot_text(csv_path: str) -> dict:
    """The rows of ScreenshotText.csv, keyed by lowercased name."""
    rows = {}
    if os.path.isfile(csv_path):
        with open(csv_path, newline='', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                if row.get('Name'):
                    rows[row['Name'].lower()] = {c: row.get(c) or '' for c in SCREENSHOT_TEXT_COLUMNS}
    return rows


def _screenshot_stamp(full: str) -> tuple:
    """The size and modified time ScreenshotText.csv records for a picture,
    to tell whether it has changed since its text was read."""
    st = os.stat(full)
    return (str(st.st_size), datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M:%S'))


def _write_screenshot_text(csv_path: str, rows: dict) -> None:
    # utf-8-sig so Excel opens the text with its accents and symbols intact
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=SCREENSHOT_TEXT_COLUMNS)
        w.writeheader()
        for key in sorted(rows):
            w.writerow(rows[key])


def read_screenshots(root: str, dry_run: bool = False, ocr=None) -> dict:
    """Read the text in every picture in root/_screenshots with OCR and save it
    beside them in _screenshots/ScreenshotText.csv: one row per screenshot
    with its name, the text read, the date it was read, and its size and
    modified time when read. A screenshot already in the file and unchanged
    since is skipped, so a second run only reads new ones. One with no text
    found gets a row with empty text; one that cannot be read is listed as
    FAILED, gets no row (so the next run tries it again), and does not stop
    the run. The screenshots themselves are not changed, converted or
    moved. Optional and not part of --all; run it after --move-screenshots.
    ocr (for tests) takes a list of paths and returns {path: (text, error)};
    by default it is Windows' own OCR, which runs on this PC only."""
    counts = Counter()
    folder = os.path.join(root, SCREENSHOTS_DIR)
    if not os.path.isdir(folder):
        print(f"NOTE: no {SCREENSHOTS_DIR} folder in {root}; run --move-screenshots first", file=sys.stderr)
        return dict(counts)
    csv_path = os.path.join(folder, SCREENSHOT_TEXT_CSV)
    try:
        rows = _read_screenshot_text(csv_path)
    except (OSError, csv.Error, UnicodeDecodeError) as e:
        counts['failed'] += 1
        print(f"FAILED to read {SCREENSHOT_TEXT_CSV}: {e}", file=sys.stderr)
        return dict(counts)

    todo = []
    for name in sorted(os.listdir(folder)):
        # Windows OCR needs a full path with backslashes
        full = os.path.abspath(os.path.join(folder, name))
        if not os.path.isfile(full) or os.path.splitext(name)[1].lower() not in OCR_EXTS:
            continue
        stamp = _screenshot_stamp(full)
        old = rows.get(name.lower())
        if old and (old['Size'], old['Modified']) == stamp:
            counts['already-read'] += 1
            continue
        todo.append((name, full, stamp, old is not None))
    if dry_run:
        for name, _full, _stamp, changed in todo:
            counts['would-read'] += 1
            print(f"WOULD READ{' (changed since it was read)' if changed else ''}: {name}")
        return dict(counts)
    if not todo:
        return dict(counts)
    try:
        # Find out now, before any OCR, if the file is open in Excel
        if os.path.isfile(csv_path):
            open(csv_path, 'a').close()
    except OSError as e:
        counts['failed'] += len(todo)
        print(f"FAILED: cannot write {SCREENSHOT_TEXT_CSV} ({e}); close it in Excel and run again", file=sys.stderr)
        return dict(counts)

    ocr = ocr or _windows_ocr
    for start in range(0, len(todo), OCR_BATCH):
        batch = todo[start:start + OCR_BATCH]
        try:
            results = ocr([full for _name, full, _stamp, _changed in batch])
        except OcrUnavailable as e:
            counts['failed'] += len(todo) - start
            print(f"FAILED: could not read the text in {len(todo) - start:,} screenshot(s): {e}", file=sys.stderr)
            break
        when = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        for name, full, (size, modified), _changed in batch:
            text, error = results.get(full, ('', 'no result from OCR'))
            if error:
                counts['failed'] += 1
                print(f"FAILED to read the text in {name}: {' '.join(error.split())}", file=sys.stderr)
                continue
            text = text.strip()
            rows[name.lower()] = {'Name': name, 'Text': text, 'Date read': when,
                                  'Size': size, 'Modified': modified}
            if text:
                counts['read'] += 1
                print(f"READ: {name} ({len(text):,} characters)")
            else:
                counts['read-no-text'] += 1
                print(f"READ (no text found): {name}")
        _write_screenshot_text(csv_path, rows)
    return dict(counts)


# ---------------- Group screenshots into categories ----------------

def _words(*patterns):
    """A category test that fits when the text read holds any of patterns
    (regular expressions), each matched as whole words with case ignored."""
    rx = re.compile(r'(?<!\w)(?:' + '|'.join(patterns) + r')(?!\w)', re.IGNORECASE)
    return lambda text, picture: bool(rx.search(text))


# The date and time a security camera burns into its picture, with seconds:
# 2023-12-20 14:23:55, 12/20/2023 02:23:55 PM, 2023-12-20 Wed 14:23:55
_CAMERA_TIME_RE = re.compile(
    r'(?<!\d)(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4})\s*'
    r'(?:[A-Za-z]{3}\s+)?\d{1,2}:\d{2}:\d{2}(?!\d)')
# Words a security camera app or camera puts on the screen
_security_words = _words(r'arlo', r'wyze', r'eufy(?:cam)?', r'blink camera', r'nest cam', r'ring doorbell',
                         r'video doorbell', r'doorbell', r'security camera', r'live view', r'motion detected',
                         r'person detected', r'motion alert', r'cam\s?\d{1,2}', r'camera\s?\d{1,2}')
# A screenshot of a photo has at most this many words read in it
PHOTO_MAX_WORDS = 5
# Shades a picture shrunk to 64 x 64 (16 shades a channel) must have to look
# like a photo, and the share of it one shade may cover at most: a phone or
# computer screen is mostly flat background
PHOTO_MIN_COLORS = 200
PHOTO_MAX_FLAT = 0.2


def _photo_like(full: str) -> bool:
    """True when the picture looks like a photo rather than a phone or
    computer screen: many shades and no large flat background."""
    if not HAS_PIL:
        return False
    try:
        with Image.open(full) as img:
            small = img.convert('RGB').resize((64, 64)).point(lambda v: v & 0xF0)
    except Exception:
        return False
    colors = small.getcolors(64 * 64)
    return len(colors) >= PHOTO_MIN_COLORS and max(colors)[0] <= PHOTO_MAX_FLAT * 64 * 64


class _Picture:
    """A screenshot's picture, looked at only when a category needs it."""

    def __init__(self, full: str):
        self.full = full
        self._photo_like = None

    @property
    def photo_like(self) -> bool:
        if self._photo_like is None:
            self._photo_like = _photo_like(self.full)
        return self._photo_like


def _security_camera(text: str, picture: _Picture) -> bool:
    """A security camera app's words, or a camera's burnt in date and time
    on a picture that looks like a photo."""
    return _security_words(text, picture) or (bool(_CAMERA_TIME_RE.search(text)) and picture.photo_like)


def _looks_like_photo(text: str, picture: _Picture) -> bool:
    """A picture that looks like a photo, with little text read in it and no
    sign of a security camera."""
    return (len(re.findall(r'\w+', text)) <= PHOTO_MAX_WORDS and not _CAMERA_TIME_RE.search(text)
            and not _security_words(text, picture) and picture.photo_like)


# The categories --categorize-screenshots sorts screenshots into, in the
# order they are checked: one that fits more than one goes into the first.
# Each is (name, folder inside _screenshots, test); a test takes the text
# read in the screenshot and its _Picture. Add or move a category here.
SCREENSHOT_CATEGORIES = (
    ('Parenting', 'Parenting',
     _words(r'parent(?:s|ing|hood)', r'toddlers?', r'your (?:child|kids?|baby)', r'children', r'newborns?',
            r'tantrums?', r'bedtime routine', r'potty training', r'breastfeeding', r'daycare', r'preschool')),
    ('Self help', 'SelfHelp',
     _words(r'self[- ]?(?:help|care|esteem|worth|love|improvement)', r'mindset', r'mindfulness', r'gratitude',
            r'affirmations?', r'motivation(?:al)?', r'boundaries', r'personal growth', r'inner peace',
            r'journaling', r'manifest(?:ing|ation)')),
    ('Food', 'Food',
     _words(r'recipes?', r'ingredients', r'tbsp', r'tsp', r'tablespoons?', r'teaspoons?', r'preheat',
            r'bake', r'baking', r'servings', r'prep time', r'cook time', r'oven',
            r'cups? (?:of )?(?:flour|sugar|milk|butter|water)')),
    ('Coupons', 'Coupons',
     _words(r'coupons?', r'\d+\s?% off', r'\$\d+(?:\.\d{2})? off', r'promo code', r'discount code',
            r'offer code', r'bogo', r'buy one,? get one', r'offer valid', r'redeem', r'save \$\d+')),
    ('Text messages', 'TextMessages',
     _words(r'imessage', r'text message', r'delivered', r'read \d{1,2}:\d{2}(?:\s?[ap]m)?', r'type a message',
            r'sms', r'mms', r'rcs message')),
    ('Health', 'Health',
     _words(r'doctor', r'symptoms?', r'blood pressure', r'heart rate', r'medications?', r'prescriptions?',
            r'pharmacy', r'diagnosis', r'mychart', r'patient', r'lab results', r'vaccines?', r'dosage',
            r'\d+\s?mg')),
    ('Appears to be a photo', 'LooksLikePhoto', _looks_like_photo),
    ('Security camera', 'SecurityCamera', _security_camera),
    ('Weather', 'Weather',
     _words(r'weather', r'forecast', r'humidity', r'precipitation', r'uv index', r'feels like',
            r'chance of rain', r'wind chill', r'heat index', r'dew point', r'\d+\s?°[FC]?', r'\d+\s?mph')),
    ('Facebook posts', 'FacebookPosts',
     _words(r'facebook', r'like\s+comment\s+share', r'write a comment', r'most relevant', r'view more comments',
            r'see translation', r'shared a (?:post|memory)')),
)


def _category_key(folder: str) -> str:
    """The count name for a category folder: SelfHelp -> self-help."""
    return re.sub(r'(?<!^)(?=[A-Z])', '-', folder).lower()


def screenshot_category(text: str, full: str) -> Optional[tuple]:
    """The first category in SCREENSHOT_CATEGORIES the screenshot at full,
    with text read in it, fits, as (name, folder); or None."""
    picture = _Picture(full)
    for label, folder, fits in SCREENSHOT_CATEGORIES:
        if fits(text or '', picture):
            return label, folder
    return None


def categorize_screenshots(root: str, dry_run: bool = False) -> dict:
    """Move each screenshot in root/_screenshots into a folder for its
    category inside _screenshots (see SCREENSHOT_CATEGORIES), using the text
    --read-screenshots saved in ScreenshotText.csv. One that fits no
    category stays in _screenshots and is listed as UNCATEGORIZED; one whose
    text has not been read, or that changed since it was read, stays and is
    listed as LEFT. A name already taken in the category folder is a
    COLLISION and the file stays. Nothing is deleted. Optional and not part
    of --all; run it after --read-screenshots."""
    counts = Counter()
    folder = os.path.join(root, SCREENSHOTS_DIR)
    if not os.path.isdir(folder):
        print(f"NOTE: no {SCREENSHOTS_DIR} folder in {root}; run --move-screenshots first", file=sys.stderr)
        return dict(counts)
    try:
        rows = _read_screenshot_text(os.path.join(folder, SCREENSHOT_TEXT_CSV))
    except (OSError, csv.Error, UnicodeDecodeError) as e:
        counts['failed'] += 1
        print(f"FAILED to read {SCREENSHOT_TEXT_CSV}: {e}", file=sys.stderr)
        return dict(counts)
    verb = 'WOULD MOVE' if dry_run else 'MOVED'
    for name in sorted(os.listdir(folder)):
        full = os.path.join(folder, name)
        if not os.path.isfile(full) or os.path.splitext(name)[1].lower() not in OCR_EXTS:
            continue
        row = rows.get(name.lower())
        if row is None:
            counts['left-not-read'] += 1
            print(f"LEFT (no text read yet; run --read-screenshots first): {name}", file=sys.stderr)
            continue
        if (row['Size'], row['Modified']) != _screenshot_stamp(full):
            counts['left-changed'] += 1
            print(f"LEFT (changed since its text was read; run --read-screenshots first): {name}", file=sys.stderr)
            continue
        found = screenshot_category(row['Text'], full)
        if found is None:
            counts['uncategorized'] += 1
            print(f"UNCATEGORIZED: {name}")
            continue
        label, sub = found
        rel_dst = os.path.join(SCREENSHOTS_DIR, sub, name)
        dst = os.path.join(root, rel_dst)
        if os.path.lexists(dst):
            counts['collision'] += 1
            print(f"COLLISION, skipping: {name} (its name is taken in {os.path.join(SCREENSHOTS_DIR, sub)})",
                  file=sys.stderr)
            continue
        if not dry_run:
            try:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                os.rename(full, dst)
            except OSError as e:
                counts['failed'] += 1
                print(f"FAILED {name}: {e}", file=sys.stderr)
                continue
        counts[_category_key(sub)] += 1
        print(f"{verb} ({label}): {name} -> {rel_dst}")
    return dict(counts)


# ---------------- Reporting ----------------

def write_xlsx(root: str, plan: list, output: str) -> None:
    try:
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("openpyxl not installed; skipping XLSX report. (pip install \"openpyxl>=3.1\")", file=sys.stderr)
        return
    # Keep the run log sheets of an existing workbook; only the scan sheets
    # are rebuilt
    wb = _open_audit(output)
    for title in ('Summary', 'Plan', 'Only moves'):
        if title in wb.sheetnames:
            del wb[title]
    header_fill = PatternFill('solid', start_color='305496')
    header_font = Font(name='Arial', bold=True, color='FFFFFF', size=11)
    body_font = Font(name='Arial', size=10)
    thin = Side(border_style='thin', color='BFBFBF')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    def style(ws, ncols, widths):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=1, column=c)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='left', vertical='center')
            cell.border = border
        for r in range(2, ws.max_row + 1):
            for c in range(1, ncols + 1):
                cell = ws.cell(row=r, column=c)
                cell.font = body_font
                cell.alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
                cell.border = border
        ws.freeze_panes = 'A2'
        ws.row_dimensions[1].height = 22
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w

    ws = wb.create_sheet('Summary', 0)
    ws.append(['Metric', 'Value'])
    ws.append(['Files scanned', len(plan)])
    ws.append(['Keep in place', sum(1 for r in plan if r['action'] == 'keep')])
    ws.append(['Move to date-matched folder', sum(1 for r in plan if r['action'] == 'move')])
    ws.append(['Blank Date Taken (would fill)', sum(1 for r in plan if r['action'] == 'fill-blank')])
    ws.append(['Could not be read', sum(1 for r in plan if r['action'] == 'read-failed')])
    style(ws, 2, [44, 10])

    ws2 = wb.create_sheet('Plan', 1)
    cols = ['Current folder', 'Current name', 'Detected type', 'Date Taken',
            'Target folder', 'New name', 'Action']
    ws2.append(cols)
    for r in plan:
        ws2.append([r['current_folder'], r['current_name'], r['detected_type'],
                    r['date_taken'], r['target_folder'], r['new_name'], r['action']])
    style(ws2, len(cols), [14, 32, 10, 22, 14, 32, 24])

    ws3 = wb.create_sheet('Only moves', 2)
    ws3.append(['From folder', 'Current name', 'Date Taken', 'Target folder', 'New name'])
    for r in plan:
        if r['action'] == 'move':
            ws3.append([r['current_folder'], r['current_name'], r['date_taken'],
                        r['target_folder'], r['new_name']])
    style(ws3, 5, [14, 32, 22, 14, 32])

    _save_audit(wb, output)


# Sheets every run appends to, so the workbook is a history of what was done
LOG_SHEET = 'Run log'
COUNTS_SHEET = 'Run counts'

# A reported line: its action is the leading run of capitalised words
# ("MOVED", "WOULD WRITE", "FAILED"), the rest is the detail
_AUDIT_LINE_RE = re.compile(r'^([A-Z]{2,}(?: [A-Z]{2,})*)\b[ ,:]*(.*)$')
# The confidence level --visual-compare gives its verdicts, for its own column
_AUDIT_CONFIDENCE_RE = re.compile(r'^\(confidence (\w+)')
_XLSX_BAD_CHARS = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


def _open_audit(path: str):
    """Load the audit workbook, or start an empty one if there is none."""
    from openpyxl import Workbook, load_workbook
    if os.path.isfile(path):
        try:
            return load_workbook(path)
        except Exception as e:
            print(f"Could not read {path} ({e}); starting a new audit workbook.", file=sys.stderr)
    wb = Workbook()
    wb.remove(wb.active)
    return wb


def _save_audit(wb, path: str) -> bool:
    try:
        wb.save(path)
        return True
    except PermissionError:
        print(f"Could not write {path}: close it in Excel and run again. "
              "This run is NOT recorded in the audit workbook.", file=sys.stderr)
        return False


def append_audit_log(xlsx: str, started: datetime.datetime, runs: list) -> None:
    """Append what each phase reported to the audit workbook. runs is a list
    of (phase, dry_run, counts, lines); every line that starts with an action
    word becomes a row of the Run log sheet, every count a row of Run counts."""
    try:
        from openpyxl.styles import Font
    except ImportError:
        print("openpyxl not installed; run not recorded in the audit workbook. (pip install \"openpyxl>=3.1\")", file=sys.stderr)
        return
    wb = _open_audit(xlsx)

    def sheet(title, header, widths):
        if title in wb.sheetnames:
            return wb[title]
        ws = wb.create_sheet(title)
        ws.append(header)
        for cell in ws[1]:
            cell.font = Font(name='Arial', bold=True)
        ws.freeze_panes = 'A2'
        for col, w in zip('ABCDEF', widths):
            ws.column_dimensions[col].width = w
        return ws

    log = sheet(LOG_SHEET, ['Run started', 'Phase', 'Dry run', 'Action', 'Detail', 'Confidence'], [20, 18, 9, 22, 110, 12])
    if log.cell(row=1, column=6).value is None:
        # A workbook started before --visual-compare existed
        log.cell(row=1, column=6, value='Confidence').font = Font(name='Arial', bold=True)
        log.column_dimensions['F'].width = 12
    tally = sheet(COUNTS_SHEET, ['Run started', 'Phase', 'Dry run', 'Count', 'Value'], [20, 18, 9, 34, 10])
    when = started.strftime('%Y-%m-%d %H:%M:%S')
    for phase, dry_run, counts, lines in runs:
        dry = 'yes' if dry_run else 'no'
        for k, v in counts.items():
            tally.append([when, phase, dry, k, v])
        for ln in lines:
            m = _AUDIT_LINE_RE.match(ln.strip())
            if m:
                conf = _AUDIT_CONFIDENCE_RE.match(m[2])
                log.append([when, phase, dry, m[1], _XLSX_BAD_CHARS.sub('?', m[2]), conf[1] if conf else None])
    if _save_audit(wb, xlsx):
        print(f"Audit workbook: {xlsx}")


# ---------------- CLI ----------------

# Order phases run in when several are given on one command line: clear out
# junk first, then date, convert, move, sync, and flatten last (once files are
# in the root the other phases no longer see them).
PHASE_ORDER = ('fix_extensions', 'move_junk', 'move_incomplete', 'quarantine_ads', 'convert_bmp', 'convert_webp',
               'fill_blanks', 'convert_png',
               'move_thumbnails', 'move_screenshots', 'read_screenshots', 'categorize_screenshots', 'apply_moves', 'compare_collisions', 'visual_compare', 'sync_timestamps', 'flatten',
               'opposite_type', 'other_year', 'find_plists', 'final_check')
ALL_PHASES = ('fix_extensions', 'move_junk', 'move_incomplete', 'fill_blanks', 'convert_png', 'sync_timestamps')
# Phases that only report. Every other phase changes files, and only when
# --apply is given; without it, it lists what it would do.
REPORT_PHASES = ('audit', 'compare_collisions', 'visual_compare', 'opposite_type', 'other_year',
                 'find_plists')


def _default_xlsx(root: str, rename: bool = True) -> str:
    """Return today's audit workbook name for root,
    <root folder name>_<photos|videos>_media_audit_<date>.xlsx
    (2014_videos_media_audit_2026-10-07.xlsx). A workbook from earlier today
    under the old name, with no prefix, is renamed to it so the day's runs
    stay in one workbook. Without rename (a dry run), the old name is kept
    and returned, so the run is recorded there and nothing is renamed."""
    plain = f'media_audit_{datetime.date.today():%Y-%m-%d}.xlsx'
    if not os.path.isdir(root):
        return plain
    # Today's workbook keeps the name it was started under, even if the
    # folder's media type has changed since
    folder = os.path.basename(os.path.normpath(os.path.abspath(root)))
    for name in sorted(os.listdir(root)):
        if folder and name.lower().startswith(f"{folder}_".lower()) and name.lower().endswith(f"_{plain}"):
            return name
    name = _audit_prefix(root) + plain
    old, new = os.path.join(root, plain), os.path.join(root, name)
    if name != plain and os.path.isfile(old) and not os.path.exists(new):
        if not rename:
            return plain
        try:
            os.rename(old, new)
        except OSError:
            pass  # open in Excel: it stays, and the final check reports it
    return name

# Most problem lines repeated per phase in the closing summary
MAX_SUMMARY_ISSUES = 50


class _IssueTee:
    """Pass a stream through unchanged while keeping a copy of each line, so
    the problems a phase reported can be repeated in the closing summary and
    everything it reported can be recorded in the audit workbook."""

    def __init__(self, stream, log=None):
        self.stream = stream
        self.text = ''
        # Shared list that completed lines are also appended to, in the
        # order written, for the audit workbook
        self.log = log
        self._partial = ''

    def write(self, s):
        self.text += s
        if self.log is not None:
            *done, self._partial = (self._partial + s).split('\n')
            self.log.extend(ln for ln in done if ln.strip())
        return self.stream.write(s)

    def flush(self):
        self.stream.flush()

    def lines(self) -> list:
        return [ln for ln in self.text.splitlines() if ln.strip()]


def _run_phase(phase: str, args) -> dict:
    dry_run = not args.apply
    if phase == 'fix_extensions':
        return fix_extensions(args.root, dry_run)
    if phase == 'move_junk':
        return move_junk(args.root, dry_run)
    if phase == 'move_thumbnails':
        return move_thumbnails(args.root, dry_run)
    if phase == 'move_screenshots':
        return move_screenshots(args.root, dry_run)
    if phase == 'read_screenshots':
        return read_screenshots(args.root, dry_run)
    if phase == 'categorize_screenshots':
        return categorize_screenshots(args.root, dry_run)
    if phase == 'move_incomplete':
        return move_incomplete(args.root, dry_run)
    if phase == 'quarantine_ads':
        return quarantine_ads(args.root, dry_run)
    if phase == 'fill_blanks':
        return fill_blanks(args.root, dry_run)
    if phase == 'convert_png':
        return convert_pngs(args.root, dry_run)
    if phase == 'convert_bmp':
        return convert_bmps(args.root, dry_run)
    if phase == 'convert_webp':
        return convert_webps(args.root, dry_run)
    if phase == 'sync_timestamps':
        return sync_timestamps(args.root, dry_run)
    if phase == 'flatten':
        return flatten(args.root, dry_run)
    if phase == 'find_plists':
        return find_plists(args.root)
    if phase == 'opposite_type':
        return opposite_type(args.root)
    if phase == 'other_year':
        return other_year(args.root)
    if phase == 'final_check':
        return final_check(args.root, os.path.join(args.root, args.xlsx), dry_run)
    if phase == 'compare_collisions':
        return compare_collisions(args.root, scan(args.root))
    if phase == 'visual_compare':
        return visual_compare(args.root, scan(args.root))
    # audit and apply-moves both need the scanned plan
    plan = scan(args.root)
    out_xlsx = os.path.join(args.root, args.xlsx)
    write_xlsx(args.root, plan, out_xlsx)
    if phase == 'apply_moves':
        return apply_moves(args.root, plan, dry_run)
    return dict(Counter(r['action'] for r in plan))


def _print_summary(results: list) -> None:
    """Print every phase's counts and reported problems together, so a run of
    several phases can be read from the end of the output."""
    print()
    print('=' * 24 + ' Summary of this run ' + '=' * 24)
    for key, counts, issues, _log in results:
        print(f"\n{key}")
        if not counts:
            print("    nothing to do")
        width = max((len(k) for k in counts), default=0)
        for k, v in counts.items():
            print(f"    {k:<{width}}  {v:>7}")
        if issues:
            print(f"    problems reported: {len(issues)}")
            for ln in issues[:MAX_SUMMARY_ISSUES]:
                print(f"      {ln}")
            if len(issues) > MAX_SUMMARY_ISSUES:
                print(f"      ... and {len(issues) - MAX_SUMMARY_ISSUES} more (see above)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', required=True, help='Photo folder root (e.g. D:\\Pictures\\2026)')
    ap.add_argument('--audit', '--report-only', action='store_true', help='Audit dates: scan and write audit XLSX; no changes. Cannot be combined with other phases. --report-only is the old name for this flag and still works.')
    ap.add_argument('--all', action='store_true', help='Run --fix-extensions, --move-junk, --move-incomplete, --fill-blanks, --convert-png and --sync-timestamps in that order, then print one summary of all of them. Add --quarantine-ads, --apply-moves or --flatten to include those too.')
    ap.add_argument('--fill-blanks', action='store_true', help='Write Date Taken into EXIF for files whose Date Taken is blank, and Media Created into videos whose Media Created is blank, in the root and every subfolder at any depth, using the date in the filename, else the folder date.')
    ap.add_argument('--convert-png', action='store_true', help='Convert PNG files to JPEG (preserving EXIF).')
    ap.add_argument('--convert-bmp', action='store_true', help='Convert BMP files to JPEG at quality 95. BMP cannot hold a Date Taken, so each JPEG gets the date in the filename, else the folder date. Originals are left for Cleanup-Pictures.ps1. Not part of --all; add it to include it.')
    ap.add_argument('--convert-webp', action='store_true', help='Convert WebP files to JPEG at quality 95. A WebP\'s Date Taken is kept; one with none gets the date in the filename, else the folder date. Animated WebPs and ones with transparent pixels stay WebP. Once the JPEG is confirmed to be the same picture, the WebP moves into _converted (not deleted). Not part of --all; add it to include it.')
    ap.add_argument('--apply-moves', action='store_true', help='Move files whose Date Taken differs from the folder name. Not part of --all; add it to include it.')
    ap.add_argument('--compare-collisions', action='store_true', help='Report only: compare each file --apply-moves skips as a COLLISION with the file already holding its name in the target folder, and list the pair as IDENTICAL or DIFFERENT. Also covers files --flatten renamed with a _<date-taken> suffix or left in their subfolder. Changes nothing. Not part of --all.')
    ap.add_argument('--visual-compare', action='store_true', help='Report only: compare the pixels of each pair of possible duplicates (collision pairs, and same-named files in different formats) and report DUPLICATE, DIFFERENT or UNSURE with a confidence level. Runs entirely on this computer; videos need ffmpeg (pip install "imageio-ffmpeg>=0.5"). Changes nothing. Not part of --all.')
    ap.add_argument('--sync-timestamps', action='store_true', help='Set Date Created to Date Taken, and Date Modified too for files that have not been edited, in the root and every subfolder at any depth.')
    ap.add_argument('--flatten', action='store_true', help='Move files that have a Date Taken up out of their dated and scratch (Temp, Junk, Delete, Weird, Review, New folder, DCIM, 100APPLE, Camera, Unsorted, To Sort, Misc, Downloads, Import) subfolders, at any depth, into the root, then move the emptied subfolders into _empty_folders (not deleted). Named folders (Emma, Hawaii) are left as they are. Inside _ads, or with an _ads folder as the root, files move up into _ads itself even with no Date Taken.')
    ap.add_argument('--find-plists', action='store_true', help='Report only: list every file named as a photo or video (IMG_E5239.JPG) that really holds plist, XMP or other XML text, such as an iPhone .AAE edit file saved under a picture name. --move-junk moves these into _junk; every other phase leaves them alone and reports them as NOT MEDIA. Changes nothing. Not part of --all.')
    ap.add_argument('--opposite-type', action='store_true', help='Report only: give the folder that holds the year folders (D:\\Videos) as --root. Lists every photo filed among the videos, or video among the photos, with a count for each year folder. Changes nothing. Not part of --all.')
    ap.add_argument('--other-year', action='store_true', help='Report only: list every photo and video whose Date Taken (Media Created for a video) is in a different year from its year folder, with a count. Give a year folder (D:\\Pictures\\2020) or the folder that holds them as --root. Cleanup-Pictures.ps1 runs it at the end. Changes nothing. Not part of --all.')
    ap.add_argument('--final-check', action='store_true', help='Give the folder that holds the year folders (D:\\Videos) as --root. For each year folder, reports files still in _ads, _incomplete and _junk, photos among videos (or videos among photos), subfolders not flattened and audit workbooks. Renames an audit workbook not yet named for its folder and media type; changes nothing else. Not part of --all.')
    ap.add_argument('--quarantine-ads', action='store_true', help='Move ad images and videos (ad-style filename AND no camera info) from the root and every subfolder straight into an _ads folder, with no subfolders, for review. Nothing is deleted.')
    ap.add_argument('--move-incomplete', '--move-no-data', action='store_true', help='Move incomplete media files (0 bytes, all null bytes, a phone transfer stub, or a video with no video header) from the root and every subfolder straight into an _incomplete folder, with no subfolders. Nothing is deleted.')
    ap.add_argument('--fix-extensions', action='store_true', help='Rename every photo and video whose extension does not match its content (a HEIC photo named .PNG becomes .HEIC), reading its first bytes, in the root and every subfolder. A name already taken is reported as a COLLISION and left alone.')
    ap.add_argument('--move-junk', '--delete-junk', action='store_true', help='Move every .AAE file (iPhone edit sidecar), Windows thumbnail cache (Thumbs.db), macOS "._" sidecar, .plist and .xmp file, and file named as a photo or video that really holds plist or XMP text (IMG_E5239.JPG) in the root and every subfolder straight into a _junk folder, with no subfolders, for you to look over and delete. Phone gallery thumbnails are left for --move-thumbnails. Nothing is deleted. --delete-junk is the old name for this flag and still works.')
    ap.add_argument('--move-thumbnails', action='store_true', help='Move every thumbnail that already has a Date Taken (a phone gallery thumbnail such as 1234.jpg, or a backup thumbnail named IMG_1234_thumb.jpg or thumb_IMG_1234.jpg or kept in a .thumbnails or Thumbs folder; each at most 1024 pixels, with no camera info), and every thumbnail cache file (.ithmb, .thumbdata), from the root and every subfolder straight into a _thumbnails folder, with no subfolders, to compare with your photos. A thumbnail with no Date Taken yet is left where it is and listed: run --fill-blanks first so it keeps its folder\'s date. Nothing is deleted. Not part of --all; add it to include it, and it runs after --fill-blanks.')
    ap.add_argument('--move-screenshots', action='store_true', help='Move every screenshot (PNG, JPEG or HEIC with no camera info, named as phones and computers name screenshots, such as Screenshot_20231220-142355.png or Screen Shot 2023-12-20 at 2.23.55 PM.png, or tagged "Screenshot" as iPhone screenshots are) that already has a Date Taken from the root and every subfolder straight into a _screenshots folder, with no subfolders. One with no Date Taken yet is left where it is and listed: run --fill-blanks first. Nothing is deleted. Not part of --all; add it to include it, and it runs after --fill-blanks.')
    ap.add_argument('--sort-pictures', action='store_true', help='Shorthand for --move-screenshots --move-thumbnails: sort screenshots into _screenshots and thumbnails into _thumbnails. Not part of --all; add it to include it.')
    ap.add_argument('--read-screenshots', action='store_true', help='Read the text in every picture in _screenshots with the OCR built into Windows, on this PC with no internet connection, and save it in _screenshots/ScreenshotText.csv with a row for each screenshot (name, text, date read). A screenshot already in that file and unchanged since is skipped, so a second run only reads new ones. One with no text gets an empty row; one that cannot be read is listed as FAILED and does not stop the run. The screenshots are not changed or moved. Not part of --all; add it to include it, and it runs after --move-screenshots.')
    ap.add_argument('--categorize-screenshots', action='store_true', help='Move each screenshot in _screenshots into a folder for its category inside _screenshots, using the text --read-screenshots saved: Parenting, SelfHelp, Food, Coupons, TextMessages, Health, LooksLikePhoto, SecurityCamera, Weather, and FacebookPosts, checked in that order, so one that fits more than one goes into the first. One that fits none stays in _screenshots and is listed as UNCATEGORIZED; one whose text has not been read yet stays and is listed as LEFT. A name already taken in the category folder is a COLLISION and the file stays. Nothing is deleted. Not part of --all; add it to include it, and it runs after --read-screenshots.')
    ap.add_argument('--apply', action='store_true', help='Make the changes. Without it, every phase that writes, converts, moves, renames or deletes files only lists what it would do, and changes nothing.')
    ap.add_argument('--dry-run', action='store_true', help='Preview without changing anything. This is the default; the option is kept so older command lines still work. Cannot be combined with --apply.')
    ap.add_argument('--xlsx', help='Audit workbook filename (relative to root). Defaults to <root folder name>_<photos|videos>_media_audit_<today>.xlsx (2014_videos_media_audit_2026-10-07.xlsx), so each folder and each day gets its own workbook. Every run appends what it did to the Run log and Run counts sheets.')
    ap.add_argument('--audit-log', metavar='NAME', help='Record lines read from standard input in the audit workbook as phase NAME, then exit. Used by Cleanup-Pictures.ps1.')
    args = ap.parse_args(argv)
    if args.apply and args.dry_run:
        ap.error('--apply and --dry-run cannot be combined: leave out --dry-run to make the changes')
    if args.xlsx is None:
        args.xlsx = _default_xlsx(args.root, rename=args.apply)
    started = datetime.datetime.now()
    out_xlsx = os.path.join(args.root, args.xlsx)

    if args.audit_log:
        if not os.path.isdir(args.root):
            print(f"Not a directory: {args.root}", file=sys.stderr)
            return 2
        lines = sys.stdin.buffer.read().decode('utf-8-sig', 'replace').splitlines()
        append_audit_log(out_xlsx, started, [(args.audit_log, not args.apply, {}, lines)])
        return 0

    if args.sort_pictures:
        args.move_screenshots = args.move_thumbnails = True
    phases = [p for p in PHASE_ORDER
              if getattr(args, p) or (args.all and p in ALL_PHASES)]
    if args.audit:
        if phases:
            ap.error('--audit cannot be combined with other phases')
        phases = ['audit']
    if not phases:
        ap.error('choose at least one phase (e.g. --audit, --fill-blanks, --all)')

    if not os.path.isdir(args.root):
        print(f"Not a directory: {args.root}", file=sys.stderr)
        return 2

    # A phase that only reports runs the same either way
    dry = {p: not args.apply and p not in REPORT_PHASES for p in phases}
    results = []
    stopped = None
    for phase in phases:
        key = phase + '_dry_run' if dry[phase] else phase
        if len(phases) > 1:
            print(f"\n----- {key} -----")
        log = []
        tee = _IssueTee(sys.stderr, log)
        out = _IssueTee(sys.stdout, log)
        sys.stderr, sys.stdout = tee, out
        try:
            counts = _run_phase(phase, args)
        except Exception as e:
            # Still record this step and the ones before it in the audit
            # workbook, and run no more steps on a folder in an unknown state
            traceback.print_exc()
            print(f"FAILED: {key} stopped with {type(e).__name__}: {e}", file=sys.stderr)
            counts = {'step-failed': 1}
            stopped = phase
        finally:
            sys.stderr, sys.stdout = tee.stream, out.stream
        print(json.dumps({key: counts}, indent=2))
        results.append((key, counts, tee.lines(), log))
        if stopped:
            break
    if len(phases) > 1:
        _print_summary(results)
    append_audit_log(out_xlsx, started,
                     [(phase, dry[phase], counts, log)
                      for phase, (_key, counts, _issues, log) in zip(phases, results)])
    if stopped:
        skipped = phases[phases.index(stopped) + 1:]
        if skipped:
            print(f"\nNOTE: {stopped} failed, so these steps were not run: {', '.join(skipped)}.",
                  file=sys.stderr)
        return 1
    if any(dry.values()):
        print("\nDRY RUN: nothing was changed. Run the same command again with --apply to make these changes.")
        if len([p for p in phases if dry[p]]) > 1:
            print("Each phase was previewed against the folder as it is now, so a later phase may "
                  "do more once the earlier ones have run.")
    if args.all and args.apply and 'apply_moves' not in phases:
        print("\nNOTE: --all does not update the audit workbook's Summary, Plan and Only-moves sheets. "
              "Run --audit when you want them to show the folder as it is now.")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
