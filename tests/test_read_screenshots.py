"""--read-screenshots reads the text in each screenshot in _screenshots with
OCR and saves it in _screenshots/ScreenshotText.csv (US-61, #110).
Run with: py -m unittest tests.test_read_screenshots -v"""

import contextlib
import csv
import datetime
import io
import os
import pathlib
import shutil
import tempfile
import unittest

from PIL import Image, ImageDraw, ImageFont

from test_smoke import make_image, names, organize, run


class FakeOcr:
    """Stands in for Windows OCR: gives each picture the text in self.texts
    (by name), or an error for a name in self.errors, and records what it
    was asked to read."""

    def __init__(self, texts=None, errors=None):
        self.texts = texts or {}
        self.errors = errors or {}
        self.asked = []

    def __call__(self, paths):
        out = {}
        for p in paths:
            name = os.path.basename(p)
            self.asked.append(name)
            if name in self.errors:
                out[p] = ('', self.errors[name])
            else:
                out[p] = (self.texts.get(name, ''), None)
        return out


def rows(root):
    with open(root / '_screenshots' / organize.SCREENSHOT_TEXT_CSV, newline='', encoding='utf-8-sig') as f:
        return {r['Name']: r for r in csv.DictReader(f)}


class ReadScreenshotsTests(unittest.TestCase):

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix='media-date-organizer-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.shots = self.root / '_screenshots'

    def shot(self, name, fmt='PNG'):
        make_image(self.shots / name, fmt=fmt)
        return self.shots / name

    def read(self, ocr, dry_run=False):
        return organize.read_screenshots(str(self.root), dry_run=dry_run, ocr=ocr)

    def test_reads_the_text_and_saves_it_beside_the_screenshots(self):
        self.shot('Screenshot_20231220-142355.png')
        self.shot('Screenshot (12).jpg', fmt='JPEG')
        before = {n: (self.shots / n).read_bytes() for n in names(self.shots)}
        ocr = FakeOcr({'Screenshot_20231220-142355.png': 'Order confirmed\nTotal $12.50',
                       'Screenshot (12).jpg': 'Boarding pass'})
        counts = self.read(ocr)
        self.assertEqual(counts, {'read': 2})
        saved = rows(self.root)
        self.assertEqual(saved['Screenshot_20231220-142355.png']['Text'], 'Order confirmed\nTotal $12.50')
        self.assertEqual(saved['Screenshot (12).jpg']['Text'], 'Boarding pass')
        today = f'{datetime.date.today():%Y-%m-%d}'
        self.assertTrue(all(r['Date read'].startswith(today) for r in saved.values()))
        # The screenshots are not changed, converted or moved
        for n, data in before.items():
            self.assertEqual((self.shots / n).read_bytes(), data)
        self.assertEqual(sorted(names(self.shots)),
                         sorted(list(before) + [organize.SCREENSHOT_TEXT_CSV.lower()]))

    def test_second_run_only_reads_new_and_changed_screenshots(self):
        self.shot('a.png')
        self.shot('b.png')
        self.read(FakeOcr({'a.png': 'first', 'b.png': 'second'}))
        self.shot('c.png')
        # b.png is replaced by a different picture
        Image.new('RGB', (80, 60), (0, 90, 0)).save(self.shots / 'b.png')
        os.utime(self.shots / 'b.png', (0, 1_700_000_000))
        ocr = FakeOcr({'b.png': 'second, changed', 'c.png': 'third'})
        counts = self.read(ocr)
        self.assertEqual(sorted(ocr.asked), ['b.png', 'c.png'])
        self.assertEqual(counts, {'already-read': 1, 'read': 2})
        saved = rows(self.root)
        self.assertEqual({n: r['Text'] for n, r in saved.items()},
                         {'a.png': 'first', 'b.png': 'second, changed', 'c.png': 'third'})
        # A third run has nothing left to read
        ocr = FakeOcr()
        self.assertEqual(self.read(ocr), {'already-read': 3})
        self.assertEqual(ocr.asked, [])

    def test_picture_with_no_text_gets_an_empty_row(self):
        self.shot('blank.png')
        counts = self.read(FakeOcr({'blank.png': '  \n '}))
        self.assertEqual(counts, {'read-no-text': 1})
        self.assertEqual(rows(self.root)['blank.png']['Text'], '')
        # So it is not read again
        ocr = FakeOcr()
        self.read(ocr)
        self.assertEqual(ocr.asked, [])

    def test_file_that_cannot_be_read_is_failed_and_does_not_stop_the_run(self):
        self.shot('good.png')
        (self.shots / 'broken.png').write_bytes(b'not a picture')
        ocr = FakeOcr({'good.png': 'Hello'}, errors={'broken.png': 'Windows cannot open this\nas a picture'})
        counts = organize.read_screenshots(str(self.root), ocr=ocr)
        self.assertEqual(counts.get('failed'), 1)
        self.assertEqual(counts.get('read'), 1)
        saved = rows(self.root)
        self.assertNotIn('broken.png', saved, 'a failed file gets no row, so the next run tries it again')
        self.assertEqual(saved['good.png']['Text'], 'Hello')
        ocr = FakeOcr(errors={'broken.png': 'still broken'})
        self.read(ocr)
        self.assertEqual(ocr.asked, ['broken.png'])

    def test_failed_line_is_reported_on_one_line(self):
        self.shots.mkdir()
        (self.shots / 'broken.png').write_bytes(b'not a picture')
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.read(FakeOcr(errors={'broken.png': 'first line\n\nsecond line'}))
        self.assertIn('FAILED to read the text in broken.png: first line second line\n', err.getvalue())

    def test_preview_lists_what_it_would_read_and_writes_nothing(self):
        self.shot('a.png')
        self.shot('b.jpg', fmt='JPEG')
        (self.shots / 'notes.txt').write_text('not a picture')
        ocr = FakeOcr()
        counts = self.read(ocr, dry_run=True)
        self.assertEqual(counts, {'would-read': 2})
        self.assertEqual(ocr.asked, [])
        self.assertFalse((self.shots / organize.SCREENSHOT_TEXT_CSV).exists())

    def test_without_a_screenshots_folder_it_says_what_to_run_first(self):
        code, out = run(self.root, '--read-screenshots', '--apply')
        self.assertEqual(code, 0, out)
        self.assertIn('run --move-screenshots first', out)

    def test_ocr_that_cannot_start_fails_the_screenshots_and_keeps_earlier_rows(self):
        self.shot('a.png')
        self.read(FakeOcr({'a.png': 'kept'}))
        self.shot('b.png')

        def unavailable(paths):
            raise organize.OcrUnavailable('no OCR language is installed')
        counts = self.read(unavailable)
        self.assertEqual(counts, {'already-read': 1, 'failed': 1})
        self.assertEqual({n: r['Text'] for n, r in rows(self.root).items()}, {'a.png': 'kept'})

    def test_runs_after_move_screenshots_and_is_not_part_of_all(self):
        order = organize.PHASE_ORDER
        self.assertLess(order.index('move_screenshots'), order.index('read_screenshots'))
        self.assertNotIn('read_screenshots', organize.ALL_PHASES)

    def test_final_check_does_not_count_the_text_file_as_a_screenshot(self):
        self.shot('a.png')
        self.read(FakeOcr({'a.png': 'text'}))
        self.assertEqual(organize._count_files(str(self.shots)), 1)


def _windows_ocr_works():
    if os.name != 'nt' or not shutil.which('powershell'):
        return False
    tmp = tempfile.mkdtemp(prefix='media-date-organizer-')
    try:
        p = os.path.join(tmp, 'probe.png')
        Image.new('RGB', (40, 40), 'white').save(p)
        organize._windows_ocr([p])
        return True
    except organize.OcrUnavailable:
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@unittest.skipUnless(_windows_ocr_works(), 'needs Windows OCR with a language installed')
class WindowsOcrTests(unittest.TestCase):

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix='media-date-organizer-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        (self.root / '_screenshots').mkdir()

    def test_reads_real_text_and_reports_a_file_it_cannot_open(self):
        img = Image.new('RGB', (900, 200), 'white')
        try:
            font = ImageFont.truetype('arial.ttf', 56)
        except OSError:
            self.skipTest('needs the Arial font')
        ImageDraw.Draw(img).text((20, 60), 'Order confirmed 4521', fill='black', font=font)
        img.save(self.root / '_screenshots' / 'Screenshot (1).png')
        Image.new('RGB', (300, 200), 'white').save(self.root / '_screenshots' / 'blank.png')
        (self.root / '_screenshots' / 'broken.jpg').write_bytes(b'not a picture')
        code, out = run(self.root, '--read-screenshots', '--apply')
        self.assertEqual(code, 0, out)
        self.assertIn('FAILED to read the text in broken.jpg', out)
        saved = rows(self.root)
        self.assertIn('Order confirmed 4521', saved['Screenshot (1).png']['Text'])
        self.assertEqual(saved['blank.png']['Text'], '')
        self.assertNotIn('broken.jpg', saved)


if __name__ == '__main__':
    unittest.main()
