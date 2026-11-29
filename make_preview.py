#!/usr/bin/env python3
"""Генерирует «публичное превью» Smart Hub — ряд плиток под иконкой на главном экране ТВ.
Телевизор скачивает preview.json по ссылке из config.xml (use.preview -> endpoint_URL).

Формат повторяет тот, что отдаёт Кинопоиск и что реально рисует главный экран Tizen 9:
один ряд, картинки 16:9 размером 480x270 JPEG, expires + expires_only.

    python3 make_preview.py <папка_вывода> <публичный_адрес_этой_папки>
    например: python3 make_preview.py ./site https://user.github.io/anilibria-preview

В папке появятся preview.json и img/*.jpg.
"""
import json, os, shutil, subprocess, sys, tempfile, time, urllib.request

HOSTS = ['https://anilibria.top', 'https://aniliberty.top']
W, H = 480, 270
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
    """В 480x270 JPEG. pad=True — вписать (постер на тёмном фоне), иначе обрезать по центру."""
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
        prev = (ep.get('preview') or {})
        shot = prev.get('src') or prev.get('preview')
        poster = (r.get('poster') or {}).get('src')
        src, pad = (shot, False) if shot else (poster, True)
        if not src:
            continue
        name = '%d-%s.jpg' % (r['id'], ep.get('ordinal', 0))
        dst = os.path.join(img_dir, name)
        try:
            if not os.path.exists(dst):
                raw = os.path.join(tmp, 'raw')
                download(src if src.startswith('http') else host + src, raw)
                resize(raw, dst, pad)
        except Exception as e:
            print('skip', r['id'], e)
            continue
        keep.add(name)
        title = (r.get('name') or {}).get('main') or ''
        if ep.get('ordinal'):
            title = 'Серия %s · %s' % (ep['ordinal'], title)
        tiles.append({
            'title': title,
            'image_url': '%s/img/%s' % (base_url, name),
            'image_ratio': '16by9',
            'action_data': json.dumps({'id': r['id']}),
            'is_playable': False,
            'position': len(tiles) + 1,
        })
    shutil.rmtree(tmp, ignore_errors=True)
    for f in os.listdir(img_dir):  # убираем старые картинки
        if f not in keep:
            os.remove(os.path.join(img_dir, f))
    data = {
        'sections': [{'title': 'Новые серии AniLibria', 'tiles': tiles}],
        'expires': int(time.time()) + 2 * 3600,
        'expires_only': True,
    }
    with open(os.path.join(out_dir, 'preview.json'), 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    print('ok: %d плиток -> %s' % (len(tiles), out_dir))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
