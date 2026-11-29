#!/usr/bin/env python3
"""–У–µ–љ–µ—А–Є—А—Г–µ—В ¬Ђ–њ—Г–±–ї–Є—З–љ–Њ–µ –њ—А–µ–≤—М—О¬ї Smart Hub вАФ —А—П–і –њ–ї–Є—В–Њ–Ї –њ–Њ–і –Є–Ї–Њ–љ–Ї–Њ–є –љ–∞ –≥–ї–∞–≤–љ–Њ–Љ —Н–Ї—А–∞–љ–µ –Ґ–Т.
–Ґ–µ–ї–µ–≤–Є–Ј–Њ—А —Б–Ї–∞—З–Є–≤–∞–µ—В preview.json –њ–Њ —Б—Б—Л–ї–Ї–µ –Є–Ј config.xml (use.preview -> endpoint_URL).

–§–Њ—А–Љ–∞—В –њ–Њ–≤—В–Њ—А—П–µ—В —В–Њ—В, —З—В–Њ –Њ—В–і–∞—С—В –Ъ–Є–љ–Њ–њ–Њ–Є—Б–Ї –Є —З—В–Њ —А–µ–∞–ї—М–љ–Њ —А–Є—Б—Г–µ—В –≥–ї–∞–≤–љ—Л–є —Н–Ї—А–∞–љ Tizen 9:
–Њ–і–Є–љ —А—П–і, –Ї–∞—А—В–Є–љ–Ї–Є 16:9 —А–∞–Ј–Љ–µ—А–Њ–Љ 640x360 JPEG, expires + expires_only.

    python3 make_preview.py <–њ–∞–њ–Ї–∞_–≤—Л–≤–Њ–і–∞> <–њ—Г–±–ї–Є—З–љ—Л–є_–∞–і—А–µ—Б_—Н—В–Њ–є_–њ–∞–њ–Ї–Є>
    –љ–∞–њ—А–Є–Љ–µ—А: python3 make_preview.py ./site https://user.github.io/anilibria-preview

–Т –њ–∞–њ–Ї–µ –њ–Њ—П–≤—П—В—Б—П preview.json –Є img/*.jpg.
"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request

HOSTS = ['https://anilibria.top', 'https://aniliberty.top']
W, H = 640, 360  # –Љ–∞–Ї—Б–Є–Љ—Г–Љ –њ–Њ –њ—А–∞–≤–Є–ї–∞–Љ Samsung; —Г RUTUBE —В–∞–Ї –ґ–µ вАФ –њ–ї–Є—В–Ї–Є –Ї—А—Г–њ–љ–µ–µ
UA = {'Accept': 'application/json', 'User-Agent': 'AniLibriaTV-preview'}


def api(path):
    last = None
    for h in HOSTS:
        try:
            with urllib.request.urlopen(urllib.request.Request(h + '/api/v1' + path, headers=UA), timeout=20) as r:
                return h, json.load(r)
        except Exception as e:
            last = e
    raise last


def download(url, dst):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA['User-Agent']}), timeout=30) as r, open(dst, 'wb') as f:
        shutil.copyfileobj(r, f)


def resize(src, dst, pad):
    """–Т 480x270 JPEG. pad=True вАФ –≤–њ–Є—Б–∞—В—М (–њ–Њ—Б—В–µ—А –љ–∞ —В—С–Љ–љ–Њ–Љ —Д–Њ–љ–µ), –Є–љ–∞—З–µ –Њ–±—А–µ–Ј–∞—В—М –њ–Њ —Ж–µ–љ—В—А—Г."""
    try:
        from PIL import Image  # GitHub Actions / Linux
        im = Image.open(src).convert('RGB')
        if pad:
            im.thumbnail((W, H), Image.LANCZOS)
            bg = Image.new('RGB', (W, H), (17, 17, 22))
            bg.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
            im = bg
        else:
            r = max(W / im.width, H / im.height)
            im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
            l, t = (im.width - W) // 2, (im.height - H) // 2
            im = im.crop((l, t, l + W, t + H))
        im.save(dst, 'JPEG', quality=82, optimize=True)
        return
    except ImportError:
        pass
    # macOS: sips
    shutil.copy(src, dst)
    if pad:
        subprocess.run(['sips', '-Z', str(H), dst], check=True, capture_output=True)
        subprocess.run(['sips', '--padToHeightWidth', str(H), str(W), '--padColor', '111116', dst], check=True, capture_output=True)
    else:
        subprocess.run(['sips', '--resampleHeight', str(H), dst], check=True, capture_output=True)
        subprocess.run(['sips', '--cropToHeightWidth', str(H), str(W), dst], check=True, capture_output=True)
    subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '82', dst, '--out', dst], check=True, capture_output=True)


def poster_tile(src, dst):
    """–Я–ї–Є—В–Ї–∞ 16:9 –Є–Ј –≤–µ—А—В–Є–Ї–∞–ї—М–љ–Њ–≥–Њ –њ–Њ—Б—В–µ—А–∞: –њ–Њ—Б—В–µ—А –њ–Њ —Ж–µ–љ—В—А—Г, –њ–Њ –±–Њ–Ї–∞–Љ –Њ–љ –ґ–µ вАФ —А–∞–Ј–Љ—Л—В—Л–є –Є –Ј–∞—В–µ–Љ–љ—С–љ–љ—Л–є."""
    try:
        from PIL import Image, ImageFilter, ImageEnhance
    except ImportError:
        return resize(src, dst, pad=True)
    im = Image.open(src).convert('RGB')
    r = max(W / im.width, H / im.height)
    bg = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    l, t = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((l, t, l + W, t + H)).filter(ImageFilter.GaussianBlur(16))
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    ph = H - 20
    fg = im.resize((round(im.width * ph / im.height), ph), Image.LANCZOS)
    # –Љ—П–≥–Ї–∞—П —В–µ–љ—М –њ–Њ–і –њ–Њ—Б—В–µ—А–Њ–Љ
    shadow = Image.new('RGBA', (fg.width + 24, fg.height + 24), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 150), (12, 12, 12 + fg.width, 12 + fg.height))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    x, y = (W - fg.width) // 2, (H - fg.height) // 2
    bg = bg.convert('RGBA')
    bg.alpha_composite(shadow, (x - 12, y - 8))
    bg = bg.convert('RGB')
    bg.paste(fg, (x, y))
    bg.save(dst, 'JPEG', quality=85, optimize=True)


def main(out_dir, base_url):
    base_url = base_url.rstrip('/')
    img_dir = os.path.join(out_dir, 'img')
    os.makedirs(img_dir, exist_ok=True)
    host, latest = api('/anime/releases/latest?limit=24')
    tmp = tempfile.mkdtemp()
    tiles, keep = [], set()
    for r in latest:
        if len(tiles) >= 20:
            break
        ep = r.get('latest_episode') or {}
        src = (r.get('poster') or {}).get('src') or (r.get('poster') or {}).get('preview')
        if not src:
            continue
        name = 'p%d-%d.jpg' % (r['id'], W)
        dst = os.path.join(img_dir, name)
        try:
            if not os.path.exists(dst):
                raw = os.path.join(tmp, 'raw')
                download(src if src.startswith('http') else host + src, raw)
                poster_tile(raw, dst)
        except Exception as e:
            print('skip', r['id'], e)
            continue
        keep.add(name)
        title = (r.get('name') or {}).get('main') or ''
        if ep.get('ordinal'):
            title = '–°–µ—А–Є—П %s ¬Ј %s' % (ep['ordinal'], title)
        tiles.append({
            'title': title,
            'image_url': '%s/img/%s' % (base_url, name),
            'image_ratio': '16by9',
            'action_data': json.dumps({'id': r['id']}),
            'is_playable': False,
            'position': len(tiles) + 1,
        })
    shutil.rmtree(tmp, ignore_errors=True)
    for f in os.listdir(img_dir):  # —Г–±–Є—А–∞–µ–Љ —Б—В–∞—А—Л–µ –Ї–∞—А—В–Є–љ–Ї–Є
        if f not in keep:
            os.remove(os.path.join(img_dir, f))
    data = {
        'sections': [{'title': '–Э–Њ–≤—Л–µ —Б–µ—А–Є–Є AniLibria', 'tiles': tiles}],
        'expires': int(time.time()) + 40 * 60,  # –Ґ–Т –њ–µ—А–µ—З–Є—В–∞–µ—В —А—П–і —З–µ—А–µ–Ј 40 –Љ–Є–љ—Г—В
        'expires_only': True,
    }
    with open(os.path.join(out_dir, 'preview.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    print('ok: %d –њ–ї–Є—В–Њ–Ї -> %s' % (len(tiles), out_dir))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
