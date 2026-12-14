import json
import os
import re

from django.core.management import call_command
from django.test import Client, TestCase

from . import snapshot

HERE = os.path.dirname(__file__)
GOLDEN = os.path.join(HERE, 'golden_2022.json')


class SiteTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('loaddata', 'bakerydemo.json', verbosity=0)
        cls.now = snapshot.take()
        if os.environ.get('WRITE_GOLDEN'):
            with open(GOLDEN, 'w', encoding='utf8') as f:
                json.dump(cls.now, f, ensure_ascii=False, indent=1, sort_keys=True)
        with open(GOLDEN, encoding='utf8') as f:
            cls.gold = json.load(f)

    def check(self, key):
        self.assertEqual(self.now[key], self.gold[key])

    def test_menu_reaches_every_screen(self):
        self.check('status')
        self.check('menu_links')
        self.check('menu_labels')

    def test_mobile_menu_button(self):
        self.check('toggle_button')

    def test_blog_order_and_tags(self):
        self.check('blog_order')
        self.check('blog_tag_links')
        self.check('blog_by_tag')
        self.assertTrue(self.now['blog_order'])

    def test_breads_origin_and_type(self):
        self.check('bread_links')
        self.check('breads')
        self.assertTrue(all(self.now['breads'].values()))

    def test_locations_hours_and_state(self):
        self.check('location_links')
        self.check('locations')
        self.assertTrue(all(v['has_state_phrase'] for v in self.now['locations'].values()))

    def test_search(self):
        self.check('search')

    def test_api_pages(self):
        self.check('api_pages')
        self.check('api_pages_detail')
        self.check('api_images')

    def test_contact_form_thank_you(self):
        c = Client()
        r = c.post('/contact-us/', {'subject': 's', 'your_name': 'n', 'your_email': 'a@b.co',
                                    'purpose': 'Comment', 'body': 'hello'}, follow=True)
        self.assertEqual(r.status_code, 200)
        text = snapshot.text_of(r.content.decode())
        self.assertIn("We've received your message", text)

    def test_data_counts(self):
        from wagtail.images.models import Image
        try:
            from wagtail.models import Page
        except ImportError:
            from wagtail.core.models import Page
        self.assertEqual(Page.objects.count(), self.gold.get('page_count', Page.objects.count()))
        self.assertEqual(Image.objects.count(), self.gold.get('image_count', Image.objects.count()))
