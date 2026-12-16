"""Synthetic public product, playback and sports interfaces. No account or personal data."""

COLORS = ("#377bcc", "#2a907e", "#a572d0", "#d55e4a", "#c48125")
TITLES = ("Stockroom", "Audience", "Studio", "Footage", "Track Cup")
PLACES = ("Harbor", "Peak", "Summit", "Lagoon", "Forest", "Tundra", "Valley", "Canyon", "Mesa", "Alpine")


def labels(c, en, ru):
    return (ru if c.ru else en).split("|")


def clock(seconds):
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def header(c, title, tools, selected):
    c.rect(0, 0, c.w, 67, c.panel)
    c.rect(0, 66, c.w, 1, c.line)
    c.rect(29, 20, 26, 26, c.accent, r=7)
    c.text(71, 22, title, 20, bold=True)
    for i, tool in enumerate(tools):
        x = 342 + 190 * i
        if i == selected:
            c.rect(x, 63, 160, 3, c.accent)
        c.text(x, 26, tool, 15, c.fg if i == selected else c.muted, width=168)


def sheet(c, v, step):
    tabs = labels(c, "Inventory|Orders|Shipments|Supplies|Returns", "Остатки|Заказы|Отгрузки|Материалы|Возвраты")
    header(c, TITLES[0], tabs, v % 5)
    fields = labels(c, "Item|Model|Version|Shelf|Units|Price|In stock|Reserve|Rating|Weight|Due|Status",
                    "Товар|Модель|Версия|Полка|Штуки|Цена|В наличии|Резерв|Оценка|Вес|Срок|Статус")
    products = labels(c, "Monitor|Cable|Keyboard|Speaker|Charger|Stand|Headset|Hub|Lamp|Adapter",
                      "Монитор|Кабель|Клавиатура|Динамик|Зарядка|Стойка|Наушники|Хаб|Лампа|Адаптер")
    state = labels(c, "Ready|Packed|In transit", "Готово|Упакован|В пути")
    count = 12 if c.small or v % 3 == 0 else 10
    row_h = 25 if c.small else 31
    width = (c.w - 100) // count
    nrows = (c.h - 212) // row_h
    offset = v * 71 + max(0, step - 2) * (1 + v % 5)
    focus = (step * 2 + v) % nrows
    col = (v + step // 4) % count
    c.text(32, 89, f"{chr(65 + col)}{offset + focus + 1}", 16, c.accent, mono=True)
    c.rect(20, 125, c.w - 40, 38, c.soft)
    for j, name in enumerate(fields[:count]):
        c.text(88 + j * width, 136, name, 15, bold=True, width=width - 14)
        c.rect(80 + j * width, 163, 1, nrows * row_h, c.line)
    for i in range(nrows):
        y = 163 + row_h * i
        n = offset + i + 1
        sku = (n * 53 + 31 * v) % 9000 + 1000
        values = (products[n % 10], f"{PLACES[v][:2].upper()}-{sku}", f"v{n % 6 + 1}.{v}.{n % 42}",
                  f"{chr(65 + n % 8)}-{n % 97:02}", str(n * 13 % 350), f"${sku / 31:.2f}",
                  str(n * 23 % 521), str(n % 18), f"{4 + n % 11 / 10:.1f} / 5", f"{sku % 900} g",
                  f"{n % 28 + 1:02}.{v + 1:02}.26", state[n % 3])
        if i == focus:
            c.text(173, 89, "fx     " + values[col], 16, mono=True)
        c.rect(20, y + row_h - 1, c.w - 40, 1, c.line)
        if i == focus:
            c.rect(80 + col * width, y, width, row_h - 1, c.soft)
            c.rect(80 + col * width, y + row_h - 3, width, 2, c.accent)
        c.text(27, y + 6, str(n), 13, c.muted, mono=True)
        for j, value in enumerate(values[:count]):
            c.text(88 + j * width, y + 6, value, 13 if c.small else 15, mono=j > 0, width=width - 13)
    c.text(30, c.h - 34, f"{tabs[v % 5]}     /     {offset + 1}–{offset + nrows}     /     8,192", 14, c.muted)


def analytics(c, v, step):
    tabs = labels(c, "Overview|Discovery|Traffic|Engagement|Playback", "Обзор|Источники|Трафик|Активность|Просмотры")
    header(c, TITLES[1], tabs, v % 5)
    units = labels(c, "Views|Watch time|Completion|New viewers", "Просмотры|Время просмотра|Досмотрели|Новые зрители")
    total = 81300 + v * 7563 + 39 * step
    totals = (f"{total:,}", clock(3588 + step + v * 25), f"{64 + v + step/10:.1f}%", f"{1780 + v*178 + step*5:,}")
    width = (c.w - 64) // 4
    for i, (name, value) in enumerate(zip(units, totals)):
        x = 32 + i * width
        c.rect(x, 104, width - 14, 127, c.panel, r=12)
        c.text(x + 20, 126, name, 16, c.muted)
        c.text(x + 20, 168, value, 32, c.accent if i == v % 4 else c.fg, bold=True)
    n = 24 if v % 2 else 48
    pitch = (c.w - 130) // n
    for i in range(n):
        x = 74 + i * pitch
        height = 42 + ((i * 17 + v * 39) % 137) + (i % 8) * 6
        c.rect(x, 480 - height, pitch - 6, height, c.accent if i == (step + v) % n else COLORS[v % 5], r=3)
        if i % (n // 12) == 0:
            c.text(x, 496, clock(i * 1440 // n), 14, c.muted, mono=True)
    names = labels(c, "Source|Views|Share|Time|Growth", "Источник|Просмотры|Доля|Время|Рост")
    sources = labels(c, "Explore|Direct|Search|Recommended|Embedded|Catalog|Playlists|Clips|Other",
                     "Обзор|Переходы|Поиск|Рекомендации|Встраивание|Каталог|Подборки|Клипы|Прочее")
    for i, name in enumerate(names):
        c.text(62 + i * width * .79, 560, name, 16, c.muted)
    for i in range(9):
        y = 605 + 49 * i
        share = (31, 20, 16, 12, 8, 5, 4, 3, 1)[i]
        views = round(total * share / 100)
        row = (sources[(i + v) % 9], f"{views:,}", f"{share}%", clock(987 - 71*i + step), f"+{(i + v) % 7 + 1}.{step % 10}%")
        c.rect(40, y - 14, c.w - 80, 1, c.line)
        for j, item in enumerate(row):
            c.text(62 + j * width * .79, y, item, 14 if c.small else 17, mono=j > 0)
        c.rect(c.w - 294, y + 4, 218, 9, c.soft, r=4)
        c.rect(c.w - 294, y + 4, 7 * share, 9, COLORS[v % 5], r=4)


def settings(c, v, step):
    sections = labels(c, "General|Video|Audio|Display|Recording|Advanced", "Общие|Видео|Звук|Экран|Запись|Расширенные")
    header(c, TITLES[2], sections, 1 if v % 2 else 3)
    devices = labels(c, "Studio display|Monitor|Camera|Capture card|Projector", "Основной экран|Монитор|Камера|Плата захвата|Проектор")
    fields = labels(c, "Resolution|Refresh rate|Color space|Scaling|Pixel format|Renderer|Bitrate|Buffer|Version|Device model",
                    "Разрешение|Частота|Цветовое пространство|Масштаб|Формат пикселей|Рендеринг|Битрейт|Буфер|Версия|Модель устройства")
    active = (v + step // 4) % 5
    sidebar = 314 if v % 2 else 425
    c.rect(0, 68, sidebar, c.h - 68, c.panel)
    for i, name in enumerate(devices):
        y = 134 + i * 76
        if i == active:
            c.rect(18, y - 20, sidebar - 38, 56, c.soft, r=10)
        c.text(39, y, name, 17, bold=i == active)
    x, right = sidebar + 76, c.w - 104
    c.text(x, 135, devices[active], 29, bold=True)
    values = (("1920 × 1080", "3840 × 2160", "2560 × 1440")[active % 3], f"{(60,120,90)[v % 3]} Hz",
              ("sRGB", "Rec. 709", "Display P3")[v % 3], f"{100 + 25*(step % 4)}%", "BGRA 8-bit",
              "Metal" if v % 2 else "OpenGL", f"{5500 + 80*v} kbps", f"{12 + v} ms", f"4.{v}.21", f"DX-{1450 + active*128}")
    for i, (name, value) in enumerate(zip(fields, values)):
        y = 232 + i * 74
        c.rect(x, y + 42, right - x, 1, c.line)
        c.text(x, y, name, 15 if c.small else 19)
        c.rect(right - 351, y - 15, 351, 48, c.soft, r=8)
        c.text(right - 330, y, value, 16, mono=True)
        for j in range(5):
            c.rect(right - 35 + j, y + 6 + j, 10 - 2*j, 1, c.muted)
    c.rect(right - 185, c.h - 105, 185, 48, c.soft, r=10)
    c.text(right - 151, c.h - 91, "Применить" if c.ru else "Apply", 17, c.accent, bold=True)


def media(c, v, step):
    tabs = labels(c, "Library|Favorites|Recent|Albums|Exports", "Библиотека|Избранное|Недавние|Альбомы|Экспорт")
    header(c, TITLES[3], tabs, v % 5)
    c.text(36, 104, f"{PLACES[v]}   /   {v + 1:02}   /   2026", 24, bold=True)
    cols = 6 if c.small else 4 + v % 2
    pitch = (c.w - 52) // cols
    w = pitch - 24
    h = w * 9 // 16
    offset = v * 30 + step // 3 * cols
    rows = (c.h - 155) // (h + 86)
    for i in range(cols * rows):
        n = i + offset
        x = 36 + i % cols * pitch
        y = 160 + i // cols * (h + 86)
        if i == (step + v) % (cols * rows):
            c.rect(x - 4, y - 4, w + 8, h + 8, c.accent, r=10)
        c.rect(x, y, w, h, COLORS[n % 5], r=7)
        c.rect(x + 35 + n * 53 % (w - 115), y + 16, 43, 43, "#f9dfa3", r=21)
        for j in range(14):
            height = h // 6 + ((n + j) * 43) % (h // 3)
            c.rect(x + j * w // 14, y + h - height, (j + 1) * w // 14 - j * w // 14, height, "#203649")
        c.text(x + w - 71, y + h - 26, clock(27 + n * 49 % 632), 16, "#ffffff", mono=True)
        c.text(x, y + h + 13, f"{PLACES[(n + v) % 10]} — {n + 1:04}.mov", 16, bold=True)
        c.text(x, y + h + 43, f"{(24, 30, 60)[n%3]} fps   /   {91 + n * 43 % 850} MB", 14, c.muted)


def scoreboard(c, v, step):
    tabs = labels(c, "Race|Qualifying|Practice|Season|Cup", "Гонка|Квалификация|Практика|Сезон|Кубок")
    header(c, TITLES[4], tabs, v % 5)
    track = PLACES[v]
    c.text(64, 126, f"{track}   /   GP {v + 1:02}", 34, bold=True)
    c.text(c.w - 396, 128, f"{clock(514 + v*31 + step)}.{step * 81:03}", 30, mono=True)
    fields = labels(c, "Pos|Team|Lap|Best|Gap|Speed|Pts", "Место|Команда|Круг|Лучший|Отрыв|Скорость|Очки")
    layout = [68, 245, 618, 800, 1052, 1290, 1544]
    for x, name in zip(layout, fields):
        c.text(x, 219, name, 16, c.muted)
    rows = 16 if c.small else 12
    pitch = (c.h - 294) // rows
    for i in range(rows):
        y = 256 + i * pitch
        n = 5 - i if i in (2, 3) and step >= 6 else i
        team = PLACES[(v + n) % 10] + (" GT" if n < 10 else " Racing")
        row = (f"{i + 1:02}", team, f"{19 + v}/54", f"1:{21 + v:02}.{131 + n*39:03}",
               "—" if i == 0 else f"+{i*1.27 + step*.008:.3f}", f"{281 - n + step % 6} km/h", str(30 - i))
        c.rect(40, y, c.w - 80, pitch - 4, c.soft if i == v else c.panel, r=6)
        c.rect(204, y + 10, 7, pitch - 24, COLORS[n % 5], r=3)
        for j, (x, value) in enumerate(zip(layout, row)):
            c.text(x, y + (pitch - 23) // 2, value, 16 if c.small else 20, mono=j != 1, bold=j == 1)


RENDERERS = {fn.__name__: fn for fn in (sheet, analytics, settings, media, scoreboard)}
KINDS = tuple(RENDERERS)


def render(c, kind, variant, step):
    RENDERERS[kind](c, variant, step)
