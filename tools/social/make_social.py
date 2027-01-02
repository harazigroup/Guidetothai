#!/usr/bin/env python3
"""guidetothai daily social kit.

Turns a JSON spec (written from the day's blog post) into:
  post1.png   1080x1350  hook / cover post
  post2.png   1080x1350  checklist / key-facts post
  reel.mp4    1080x1920  short vertical video with Arabic voiceover
  captions.md Instagram + TikTok captions and hashtags

Usage:
  python3 tools/social/make_social.py tools/social/specs/2027-01-02.json [--out social-out/2027-01-02]

Needs: playwright (chromium), ffmpeg, edge-tts (pip install edge-tts).
If the voice service cannot be reached the reel is still made, silent, and the script says so.
See tools/social/README.md for the spec format.
"""
import asyncio, base64, html, json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAVY, DEEP, TEAL, TEAL_D, ORANGE, SOFT = '#0b2482', '#06174f', '#0fa8b9', '#0b7f8c', '#f7931e', '#f2f6ff'
PHONE, SITE = '+66 63 825 9901', 'guidetothai.co'
VOICES = {'male': 'ar-SA-HamedNeural', 'female': 'ar-SA-ZariyahNeural'}


def b64(p, mime):
    return f"data:{mime};base64," + base64.b64encode(Path(p).read_bytes()).decode()


def fonts_css():
    out = []
    for w in (500, 700, 800):
        for s, rng in (('arabic', 'U+0600-06FF,U+0750-077F,U+FB50-FDFF,U+FE70-FEFF'), ('latin', 'U+0000-00FF,U+2000-206F')):
            out.append(f"@font-face{{font-family:Taj;font-weight:{w};src:url({b64(HERE/'fonts'/f'tajawal-{s}-{w}-normal.woff2','font/woff2')}) format('woff2');unicode-range:{rng}}}")
    return ''.join(out)


FONTS = None
LOGO = lambda dark: b64(HERE/'assets'/('logo-h-dark.svg' if dark else 'logo-h.svg'), 'image/svg+xml')
E = html.escape


def page(body, w, h):
    global FONTS
    FONTS = FONTS or fonts_css()
    return f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>{FONTS}
*{{box-sizing:border-box}}body{{margin:0;width:{w}px;height:{h}px;font-family:Taj,sans-serif;overflow:hidden}}
h1,h2,p{{margin:0}}</style></head><body>{body}</body></html>"""


def post1(s):
    kicker = f'<div style="display:inline-block;background:{TEAL};color:{DEEP};font-weight:800;font-size:30px;padding:10px 24px;border-radius:999px">{E(s.get("kicker",""))}</div>' if s.get('kicker') else ''
    hl = E(s['title'])
    if s.get('highlight'):
        hl = hl.replace(E(s['highlight']), f'<span style="color:{ORANGE}">{E(s["highlight"])}</span>', 1)
    return page(f"""
<div style="width:1080px;height:1350px;background:{DEEP};color:#fff;padding:84px 84px 0;display:flex;flex-direction:column;position:relative;overflow:hidden">
<div style="position:absolute;left:-230px;top:-230px;width:660px;height:660px;border-radius:50%;border:2px solid rgba(15,168,185,.35)"></div>
<div style="position:absolute;left:-120px;top:-120px;width:440px;height:440px;border-radius:50%;border:2px solid rgba(247,147,30,.35)"></div>
<img src="{LOGO(True)}" style="height:62px;align-self:flex-start;position:relative">
<div style="margin-top:auto;position:relative">{kicker}
<h1 style="margin-top:28px;font-size:{s.get('title_size',92)}px;line-height:1.18;font-weight:800">{hl}</h1>
<p style="margin-top:30px;font-size:38px;line-height:1.55;color:#c9d6ff;max-width:900px">{E(s.get('subtitle',''))}</p></div>
<div style="margin:70px -84px 0;background:{TEAL};color:{DEEP};padding:32px 84px;display:flex;justify-content:space-between;align-items:center">
<div style="font-size:32px;font-weight:800">{E(s.get('cta','اسحب للتفاصيل في الكابشن'))}</div>
<div dir="ltr" style="font-size:36px;font-weight:800">{PHONE}</div></div></div>""", 1080, 1350)


def post2(s):
    items = ''.join(f"""<div style="display:flex;gap:24px;align-items:center;background:{SOFT};border-radius:24px;padding:28px 30px">
<div style="flex:none;width:66px;height:66px;border-radius:18px;background:{NAVY};color:#fff;font-size:32px;font-weight:800;display:flex;align-items:center;justify-content:center">{i}</div>
<div style="font-size:{s.get('item_size',37)}px;font-weight:700;line-height:1.4;color:{DEEP}">{E(t)}</div></div>""" for i, t in enumerate(s['items'][:5], 1))
    note = f'<div style="margin-top:26px;background:#fff3e3;border-radius:22px;padding:24px 30px;font-size:30px;font-weight:700;line-height:1.45;color:{DEEP}">{E(s["note"])}</div>' if s.get('note') else ''
    return page(f"""
<div style="width:1080px;height:1350px;background:#fff;color:{DEEP};padding:80px 84px;display:flex;flex-direction:column">
<div style="display:flex;justify-content:space-between;align-items:center">
<div style="font-size:32px;font-weight:800;color:{TEAL_D}">{E(s.get('kicker',''))}</div>
<img src="{LOGO(False)}" style="height:52px"></div>
<h2 style="margin-top:34px;font-size:{s.get('title_size',70)}px;line-height:1.2;font-weight:800">{E(s['title'])}</h2>
<div style="margin-top:44px;display:flex;flex-direction:column;gap:20px">{items}</div>{note}
<div style="margin-top:auto;border-top:2px solid #e1e8f7;padding-top:28px;display:flex;justify-content:space-between;align-items:center">
<div style="font-size:30px;font-weight:700;color:#4a5680">{E(s.get('footer','احفظ المنشور وشاركه'))}</div>
<div dir="ltr" style="font-size:34px;font-weight:800;color:{NAVY}">{PHONE}</div></div></div>""", 1080, 1350)


def scene(sc, i, n):
    bgs = [NAVY, DEEP, '#0a5f7a']
    bg = bgs[i % 3] if not sc.get('cta') else ORANGE
    fg, sub = ('#fff', '#d6e0ff') if not sc.get('cta') else (DEEP, DEEP)
    big = E(sc['text'])
    if sc.get('highlight'):
        big = big.replace(E(sc['highlight']), f'<span style="color:{ORANGE if not sc.get("cta") else "#fff"}">{E(sc["highlight"])}</span>', 1)
    dots = ''.join(f'<div style="width:{54 if k==i else 18}px;height:18px;border-radius:9px;background:{"#fff" if k<=i else "rgba(255,255,255,.35)"}"></div>' for k in range(n))
    extra = f'<div dir="ltr" style="margin-top:56px;font-size:64px;font-weight:800">{PHONE}</div><div style="margin-top:14px;font-size:44px;font-weight:700">{SITE}</div>' if sc.get('cta') else ''
    return page(f"""
<div style="width:1080px;height:1920px;background:{bg};color:{fg};padding:300px 90px 440px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;position:relative">
<img src="{LOGO(not sc.get('cta'))}" style="position:absolute;top:170px;height:64px">
<div style="position:absolute;top:270px;display:flex;gap:12px">{dots}</div>
<div style="font-size:{sc.get('size',104)}px;line-height:1.22;font-weight:800">{big}</div>
<div style="margin-top:44px;font-size:48px;line-height:1.5;font-weight:700;color:{sub};max-width:880px">{E(sc.get('sub',''))}</div>{extra}
</div>""", 1080, 1920)


async def render(pages, outdir):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, (doc, w, h) in pages.items():
            pg = await b.new_page(viewport={'width': w, 'height': h})
            await pg.set_content(doc)
            await pg.evaluate('document.fonts.ready')
            await pg.wait_for_timeout(150)
            await pg.screenshot(path=str(outdir / name))
            await pg.close()
        await b.close()


def tts(text, voice, path):
    try:
        r = subprocess.run(['edge-tts', '--voice', voice, '--rate', '+4%', '--text', text, '--write-media', str(path)],
                           capture_output=True, text=True, timeout=90)
        return r.returncode == 0 and path.exists() and path.stat().st_size > 2000
    except Exception:
        return False


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)]).strip())


def build_reel(spec, outdir, tmp):
    scenes = spec['reel']['scenes']
    voice = VOICES.get(spec['reel'].get('voice', 'male'), VOICES['male'])
    voiced = True
    clips = []
    for i, sc in enumerate(scenes):
        img = tmp / f'scene{i}.png'
        aud = tmp / f'scene{i}.mp3'
        ok = voiced and tts(sc['say'], voice, aud)
        if not ok:
            voiced = False
        d = (dur(aud) + 0.35) if ok else max(2.5, len(sc['say']) / 14)
        clip = tmp / f'clip{i}.mp4'
        frames = int(d * 30)
        vf = (f"scale=1188:2112,zoompan=z='min(1+0.0009*on,1.1)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30,format=yuv420p")
        cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-i', str(img)]
        if ok:
            cmd += ['-i', str(aud), '-af', 'apad', '-t', f'{d:.2f}', '-c:a', 'aac', '-b:a', '128k', '-ar', '44100', '-ac', '2']
        else:
            cmd += ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', f'{d:.2f}', '-c:a', 'aac', '-b:a', '64k']
        cmd += ['-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-r', '30', '-shortest', str(clip)]
        subprocess.run(cmd, check=True)
        clips.append(clip)
    lst = tmp / 'list.txt'
    lst.write_text(''.join(f"file '{c}'\n" for c in clips))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy',
                    '-movflags', '+faststart', str(outdir / 'reel.mp4')], check=True)
    # cover frame for TikTok / Reels
    subprocess.run(['cp', str(tmp / 'scene0.png'), str(outdir / 'reel-cover.png')])
    return voiced


def main():
    spec_path = Path(sys.argv[1])
    spec = json.loads(spec_path.read_text())
    out = Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else Path('social-out') / spec_path.stem
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        reel = bool(spec.get('reel')) and '--no-reel' not in sys.argv
        pages = {'post1.png': (post1(spec['post1']), 1080, 1350), 'post2.png': (post2(spec['post2']), 1080, 1350)}
        asyncio.run(render(pages, out))
        voiced = None
        if reel:
            n = len(spec['reel']['scenes'])
            pages_r = {f'scene{i}.png': (scene(sc, i, n), 1080, 1920) for i, sc in enumerate(spec['reel']['scenes'])}
            asyncio.run(render(pages_r, tmp))
            voiced = build_reel(spec, out, tmp)
    c = spec.get('captions', {})
    tags = ' '.join(c.get('hashtags', []))
    (out / 'captions.md').write_text(
        f"# {spec.get('date','')} — {spec.get('article_title','')}\n\nArticle: {spec.get('article_url','')}\n\n"
        f"## Post 1 (Instagram)\n\n{c.get('post1','')}\n\n{tags}\n\n"
        f"## Post 2 (Instagram)\n\n{c.get('post2','')}\n\n{tags}\n\n"
        + (f"## Reel (Instagram Reels + TikTok)\n\n{c.get('reel','')}\n\n{tags}\n\n" if reel else '')
        + (("## نقاط فيديو اليوم (تصوّرها بنفسك)\n\n" + ''.join(f"- {t}\n" for t in spec['talk']) + "\n") if spec.get('talk') else ''),
        encoding='utf-8')
    print(json.dumps({'out': str(out), 'voiced': voiced, 'reel_seconds': round(dur(out / 'reel.mp4'), 1) if reel else None,
                      'files': sorted(p.name for p in out.iterdir())}, ensure_ascii=False))


if __name__ == '__main__':
    main()
