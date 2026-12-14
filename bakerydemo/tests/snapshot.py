"""사이트가 유저와 외부 시스템에게 내는 결과를 뽑는다.

기대값(golden_2022.json)은 2022년 원본(Wagtail 2.16)이 이 함수로 낸 값이다.
판을 올린 뒤에도 같은 함수의 결과가 같아야 한다.
"""
import re

from django.test import Client

TAGS = ['baking', 'dessert', 'fermentation', 'fire', 'grain', 'sandwich', 'soda', 'yeast']
SEARCH_TERMS = ['bread', 'yeast', 'Reykjavik', 'sourdough', 'zzzz-no-such-thing']
MENU_PATHS = ['/', '/breads/', '/locations/', '/blog/', '/gallery/', '/contact-us/', '/about/']


def text_of(html):
    html = re.sub(r'<script.*?</script>|<style.*?</style>', '', html, flags=re.S)
    html = re.sub(r'<[^>]+>', ' ', html)
    return re.sub(r'\s+', ' ', html).strip()


def links(html):
    return re.findall(r'<a[^>]+href="(/[^"#]*)"', html)


def blog_titles(html):
    return re.findall(r'<h2 class="blog-list-title">\s*([^<]+?)\s*</h2>', html)


def result_links(html, prefix):
    seen = []
    for href in links(html):
        if href.startswith(prefix) and href != prefix and href not in seen:
            seen.append(href)
    return seen


def take(client=None):
    c = client or Client()
    out = {}

    # 메뉴: 홈과 위 메뉴로 모든 화면에 간다
    out['status'] = {p: c.get(p).status_code for p in MENU_PATHS}
    home = c.get('/').content.decode()
    nav = home[home.index('id="main-navigation"'):]
    nav = nav[:nav.index('</nav>')]
    out['menu_links'] = links(nav)
    out['menu_labels'] = re.findall(r'>\s*([A-Za-z ]+?)\s*(?:<span|</a>)', nav)
    # ☰ 단추: 단추가 가리키는 메뉴가 있고, 단추가 접기 상태로 시작한다
    toggle = re.search(r'<button[^>]*navbar-toggle[^>]*>', home).group(0)
    out['toggle_button'] = {
        'target': re.search(r'data-target="([^"]+)"', toggle).group(1),
        'collapsed_class': 'collapsed' in toggle,
        'aria_label': re.search(r'aria-label="([^"]+)"', toggle).group(1),
    }

    # 블로그: 글 목록의 순서, 태그를 누르면 그 태그의 글만
    blog = c.get('/blog/').content.decode()
    out['blog_order'] = blog_titles(blog)
    out['blog_tag_links'] = [h for h in links(blog) if h.startswith('/blog/tags/')]
    out['blog_by_tag'] = {}
    for t in TAGS:
        r = c.get('/blog/tags/%s/' % t)
        out['blog_by_tag'][t] = [r.status_code, blog_titles(r.content.decode())]

    # 빵: 빵마다 원산지와 종류
    breads = c.get('/breads/').content.decode()
    out['bread_links'] = result_links(breads, '/breads/')
    out['breads'] = {}
    for href in out['bread_links']:
        t = text_of(c.get(href).content.decode())
        m = re.search(r'Origin (.+?) Type (.+?) Copyright', t)
        out['breads'][href] = list(m.groups()) if m else None

    # 매장: 영업시간과 영업 상태 문구
    locs = c.get('/locations/').content.decode()
    out['location_links'] = result_links(locs, '/locations/')
    out['locations'] = {}
    for href in out['location_links']:
        t = text_of(c.get(href).content.decode())
        hours = re.search(r'Opening hours (.+?) Address', t)
        state = re.search(r'This location is currently (\w+)', t)
        out['locations'][href] = {
            'hours': hours.group(1) if hours else None,
            'has_state_phrase': bool(state) and state.group(1) in ('open', 'closed'),
        }

    # 검색: 맞는 글 · 빵 · 매장
    out['search'] = {}
    for q in SEARCH_TERMS:
        r = c.get('/search/', {'q': q})
        out['search'][q] = [r.status_code, result_links(r.content.decode(), '/b') +
                            result_links(r.content.decode(), '/l')]

    # 외부 연동 API
    out['api_pages'] = _api_all(c, '/api/v2/pages/?order=id')
    out['api_pages_detail'] = _api_all(c, '/api/v2/pages/?order=id&fields=*&type=breads.BreadPage')
    out['api_images'] = _api_all(c, '/api/v2/images/?order=id')
    out.update(_counts())
    return out


def _counts():
    from wagtail.images.models import Image
    try:
        from wagtail.models import Page
    except ImportError:
        from wagtail.core.models import Page
    return {'page_count': Page.objects.count(), 'image_count': Image.objects.count()}


def _api_all(c, url):
    # API는 한 번에 20개까지만 준다. 처음부터 끝까지 이어서 모은다.
    import json
    items, offset, first = [], 0, None
    while True:
        r = c.get(url + '&limit=20&offset=%d' % offset)
        body = json.loads(r.content)
        if r.status_code != 200:
            return {'status': r.status_code, 'body': body}
        first = first or body
        items += body['items']
        offset += 20
        if offset >= body['meta']['total_count']:
            break
    return {'status': 200, 'total_count': first['meta']['total_count'], 'items': _scrub(items)}


def _api(r):
    import json
    body = json.loads(r.content)
    return {'status': r.status_code, 'body': _scrub(body)}


def _scrub(o):
    # 호스트 이름만 지운다(테스트 서버 이름). 항목 이름과 값은 그대로 둔다.
    if isinstance(o, dict):
        return {k: _scrub(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_scrub(v) for v in o]
    if isinstance(o, str):
        return o.replace('http://testserver', '').replace('http://localhost', '')
    return o
