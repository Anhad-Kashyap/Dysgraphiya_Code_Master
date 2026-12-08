"""Render the prompts and recorded handwriting; no diagnostic classification."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WORDS = ['cat', 'sun', 'tree', 'fish']


def font(size):
    for name in ('C:/Windows/Fonts/segoeui.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def render_sheet(metadata, events, target):
    sheet = Image.new('RGB', (1600, 2640), '#fffaf0')
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1600, 230), fill='#15383e')
    draw.text((70, 40), 'Game 6: Handwriting Quest', font=font(48), fill='white')
    draw.text((70, 110), 'Copying sample for professional review', font=font(28), fill='#aee1dd')
    # Wrap long user IDs instead of truncating identification silently.
    user = metadata['user_id']
    draw.text((70, 170), 'User: ' + user[:70], font=font(24), fill='white')
    if len(user) > 70:
        draw.text((70, 202), user[70:], font=font(18), fill='white')
    draw.text((70, 250), f"Session: {metadata['session_id']}  |  UTC: {metadata['started_at'][:19]}", font=font(22), fill='#34494d')
    for index, word in enumerate(metadata['words']):
        top = 310 + index * 550
        draw.text((80, top), f'{index+1}. Copy: {word}', font=font(40), fill='#18383e')
        layer = Image.new('RGB', (1440, 480), 'white')
        ink = ImageDraw.Draw(layer)
        last = None
        for event in events:
            if event.get('wordIndex') != index:
                continue
            if event['kind'] == 'clear':
                ink.rectangle((0, 0, 1440, 480), fill='white')
                last = None
                continue
            xy = (round(event['x'] * 1439), round(event['y'] * 479))
            if last and last[0] == event['stroke'] and event['kind'] != 'down':
                ink.line((last[1], xy), fill='#18383e', width=5)
            ink.ellipse((xy[0]-2, xy[1]-2, xy[0]+2, xy[1]+2), fill='#18383e')
            last = None if event['kind'] in ('up', 'cancel') else (event['stroke'], xy)
        sheet.paste(layer, (80, top+60))
        draw.rectangle((79, top+59, 1520, top+540), outline='#b1c8c4', width=2)
    inputs = ', '.join(sorted({e['input'] for e in events if e['kind'] == 'down'})) or 'No strokes recorded'
    draw.text((70, 2540), f'Input: {inputs} | Original strokes retained with this session.', font=font(23), fill='#34494d')
    draw.text((70, 2585), 'Review sample only. No automated diagnosis or word-correctness score.', font=font(24), fill='#34494d')
    temporary = Path(target).with_suffix('.tmp')
    sheet.save(temporary, format='PNG')
    temporary.replace(target)
