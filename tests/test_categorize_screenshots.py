"""--categorize-screenshots moves each screenshot in _screenshots into a
folder for its category, using the text --read-screenshots saved (US-62,
#111). Run with: py -m unittest tests.test_categorize_screenshots -v"""

import datetime
import os
import pathlib
import random
import shutil
import tempfile
import unittest

from PIL import Image, ImageDraw

from test_smoke import make_image, names, organize, run

SHOTS = organize.SCREENSHOTS_DIR


def make_screen(path):
    """A picture like a phone screen: a flat background with a few bars."""
    img = Image.new('RGB', (320, 640), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    for y in range(40, 600, 80):
        draw.rectangle((20, y, 300, y + 30), fill=(30, 30, 30))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def make_photo(path, seed=1):
    """A picture like a photo: many shades and no flat background."""
    rnd = random.Random(seed)
    img = Image.new('RGB', (200, 150))
    img.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(200 * 150)])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


class CategorizeScreenshotsTests(unittest.TestCase):

    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix='media-date-organizer-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.shots = self.root / SHOTS
        self.texts = {}

    def shot(self, name, text, photo=False):
        """A screenshot in _screenshots whose text has been read as text."""
        path = self.shots / name
        (make_photo if photo else make_screen)(path)
        self.texts[name] = text
        self.save_text()
        return path

    def save_text(self):
        rows = {}
        for name, text in self.texts.items():
            size, modified = organize._screenshot_stamp(str(self.shots / name))
            rows[name.lower()] = {'Name': name, 'Text': text, 'Date read': '2026-12-07 10:00:00',
                                  'Size': size, 'Modified': modified}
        organize._write_screenshot_text(str(self.shots / organize.SCREENSHOT_TEXT_CSV), rows)

    def categorize(self, *flags):
        return run(self.root, '--categorize-screenshots', *flags)

    def test_categories_are_in_the_asked_order_with_no_spaces_in_folders(self):
        self.assertEqual([label for label, _folder, _fits in organize.SCREENSHOT_CATEGORIES],
                         ['Parenting', 'Self help', 'Food', 'Coupons', 'Text messages', 'Health',
                          'Appears to be a photo', 'Security camera', 'Weather', 'Facebook posts'])
        self.assertEqual([folder for _label, folder, _fits in organize.SCREENSHOT_CATEGORIES],
                         ['Parenting', 'SelfHelp', 'Food', 'Coupons', 'TextMessages', 'Health',
                          'LooksLikePhoto', 'SecurityCamera', 'Weather', 'FacebookPosts'])

    def test_each_category(self):
        cases = {
            'Parenting': ('a.png', '5 ways to calm a toddler before a tantrum', False),
            'SelfHelp': ('b.png', 'Daily affirmations for a growth mindset', False),
            'Food': ('c.png', 'Banana bread recipe\nIngredients\n2 cups of flour\nPreheat the oven', False),
            'Coupons': ('d.png', 'Take 20% off your order\nPromo code SAVE20', False),
            'TextMessages': ('e.png', 'See you at 6!\nDelivered', False),
            'Health': ('f.png', 'MyChart\nYour lab results are ready\nAmoxicillin 500 mg', False),
            'LooksLikePhoto': ('g.png', '', True),
            'SecurityCamera': ('h.png', 'Front Door\n2023-12-20 14:23:55', True),
            'Weather': ('i.png', 'Chicago\n72°F\nFeels like 75°\nHumidity 40%', False),
            'FacebookPosts': ('j.png', 'Jane Doe shared a memory\nLike Comment Share', False),
        }
        for _folder, (name, text, photo) in cases.items():
            self.shot(name, text, photo)
        code, out = self.categorize('--apply')
        self.assertEqual(code, 0, out)
        for folder, (name, _text, _photo) in cases.items():
            with self.subTest(folder=folder):
                self.assertEqual(names(self.shots / folder), [name], out)
        self.assertIn(f"MOVED (Self help): b.png -> {os.path.join(SHOTS, 'SelfHelp', 'b.png')}", out)
        for key in ('parenting', 'self-help', 'food', 'coupons', 'text-messages', 'health',
                    'looks-like-photo', 'security-camera', 'weather', 'facebook-posts'):
            self.assertIn(f'"{key}": 1', out)
        # Only the text file is left behind
        self.assertEqual([n for n in names(self.shots) if os.path.isfile(self.shots / n)],
                         [organize.SCREENSHOT_TEXT_CSV.lower()])

    def test_security_camera_found_by_its_app_words_alone(self):
        self.shot('ring.png', 'Live View\nMotion detected at the front door', False)
        self.categorize('--apply')
        self.assertEqual(names(self.shots / 'SecurityCamera'), ['ring.png'])

    def test_one_that_fits_two_categories_goes_into_the_first(self):
        # Parenting comes before Food, and Food before Coupons
        self.shot('lunch.png', 'Easy lunch recipes your kids will love')
        self.shot('sale.png', 'Recipe books 30% off with coupon')
        # A screen with a camera's time but no photo is not a camera
        self.shot('clock.png', 'Forecast updated 2023-12-20 14:23:55')
        code, out = self.categorize('--apply')
        self.assertEqual(code, 0, out)
        self.assertEqual(names(self.shots / 'Parenting'), ['lunch.png'])
        self.assertEqual(names(self.shots / 'Food'), ['sale.png'])
        self.assertEqual(names(self.shots / 'Weather'), ['clock.png'])
        self.assertFalse((self.shots / 'Coupons').exists())

    def test_one_that_fits_none_stays_and_is_listed(self):
        self.shot('boarding.png', 'Boarding pass\nGate B12')
        self.shot('blank.png', '')    # a screen with no text is not a photo
        code, out = self.categorize('--apply')
        self.assertEqual(code, 0, out)
        self.assertIn('UNCATEGORIZED: blank.png', out)
        self.assertIn('UNCATEGORIZED: boarding.png', out)
        self.assertIn('"uncategorized": 2', out)
        self.assertIn('boarding.png', names(self.shots))
        self.assertIn('blank.png', names(self.shots))

    def test_one_not_read_yet_or_changed_since_stays(self):
        make_screen(self.shots / 'new.png')
        changed = self.shot('changed.png', 'Weather forecast')
        stat = changed.stat()
        os.utime(changed, (stat.st_atime, stat.st_mtime + 60))
        code, out = self.categorize('--apply')
        self.assertEqual(code, 0, out)
        self.assertIn('LEFT (no text read yet; run --read-screenshots first): new.png', out)
        self.assertIn('LEFT (changed since its text was read; run --read-screenshots first): changed.png', out)
        self.assertIn('"left-not-read": 1', out)
        self.assertIn('"left-changed": 1', out)
        self.assertEqual(sorted(n for n in names(self.shots) if n.endswith('.png')), ['changed.png', 'new.png'])
        self.assertFalse((self.shots / 'Weather').exists())

    def test_name_taken_in_the_category_folder_is_a_collision(self):
        make_screen(self.shots / 'Weather' / 'today.png')
        before = (self.shots / 'Weather' / 'today.png').read_bytes()
        self.shot('today.png', 'Weather forecast')
        code, out = self.categorize('--apply')
        self.assertEqual(code, 0, out)
        self.assertIn(f"COLLISION, skipping: today.png (its name is taken in {os.path.join(SHOTS, 'Weather')})", out)
        self.assertIn('"collision": 1', out)
        self.assertTrue((self.shots / 'today.png').exists())
        self.assertEqual((self.shots / 'Weather' / 'today.png').read_bytes(), before)

    def test_dry_run_lists_and_moves_nothing(self):
        self.shot('today.png', 'Weather forecast')
        code, out = self.categorize()
        self.assertEqual(code, 0, out)
        self.assertIn(f"WOULD MOVE (Weather): today.png -> {os.path.join(SHOTS, 'Weather', 'today.png')}", out)
        self.assertIn('"weather": 1', out)
        self.assertIn('today.png', names(self.shots))
        self.assertFalse((self.shots / 'Weather').exists())

    def test_no_screenshots_folder(self):
        code, out = self.categorize('--apply')
        self.assertEqual(code, 0, out)
        self.assertIn('NOTE: no _screenshots folder', out)

    def test_read_screenshots_does_not_read_categorized_ones_again(self):
        self.shot('today.png', 'Weather forecast')
        self.categorize('--apply')
        asked = []
        counts = organize.read_screenshots(str(self.root), ocr=lambda paths: asked.extend(paths) or {})
        self.assertEqual(asked, [])
        self.assertEqual(counts, {})

    def test_runs_after_read_screenshots_on_one_command_line(self):
        phases = organize.PHASE_ORDER
        self.assertEqual(phases.index('categorize_screenshots'), phases.index('read_screenshots') + 1)
        self.assertNotIn('categorize_screenshots', organize.ALL_PHASES)

    def test_final_check_counts_each_category(self):
        year = self.root / '2023'
        self.root, root = year, self.root
        self.shots = year / SHOTS
        self.shot('a.png', 'Weather forecast')
        self.shot('b.png', 'Humidity 40%')
        self.shot('c.png', 'Banana bread recipe')
        self.shot('d.png', 'Boarding pass')
        self.categorize('--apply')
        make_image(year / '2023-01-01' / 'IMG_1.jpg', taken=datetime.datetime(2023, 1, 1, 12, 0))
        code, out = run(root, '--final-check')
        self.assertEqual(code, 0, out)
        self.assertIn('IN SCREENSHOTS: 2023/_screenshots (4 file(s))', out)
        self.assertIn('SCREENSHOT CATEGORY Weather: 2023/_screenshots/Weather (2 file(s))', out)
        self.assertIn('SCREENSHOT CATEGORY Food: 2023/_screenshots/Food (1 file(s))', out)
        self.assertIn('"screenshots-weather": 2', out)
        self.assertIn('"screenshots-food": 1', out)


class PhotoLikeTests(unittest.TestCase):

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix='media-date-organizer-'))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_a_photo_looks_like_one_and_a_screen_does_not(self):
        make_photo(self.tmp / 'photo.png')
        make_screen(self.tmp / 'screen.png')
        make_image(self.tmp / 'plain.jpg')
        self.assertTrue(organize._photo_like(str(self.tmp / 'photo.png')))
        self.assertFalse(organize._photo_like(str(self.tmp / 'screen.png')))
        self.assertFalse(organize._photo_like(str(self.tmp / 'plain.jpg')))

    def test_a_file_that_is_not_a_picture_does_not(self):
        (self.tmp / 'broken.png').write_bytes(b'not a picture')
        self.assertFalse(organize._photo_like(str(self.tmp / 'broken.png')))


if __name__ == '__main__':
    unittest.main()
