"""Five entirely synthetic workspaces. Only public, invented project information appears."""

_PROJECTS = (
    ("Preview window", "Окно просмотра", "preview"),
    ("Weekend highlights", "Лучшие моменты недели", "highlights"),
    ("Video library", "Видеотека", "library"),
    ("Playback speed", "Скорость просмотра", "playback"),
    ("Audio and subtitles", "Звук и субтитры", "subtitles"),
    ("Recent recordings", "Последние записи", "recordings"),
    ("Desktop layout", "Оформление рабочего стола", "desktop"),
    ("Render queue", "Очередь обработки", "render"),
    ("Presentation mode", "Режим презентации", "presentation"),
    ("Performance report", "Отчёт о скорости", "report"),
)

_MESSAGES = (
    ("The first version is ready for review.", "Первый вариант уже готов к показу."),
    ("The new design leaves more room for subtitles.", "В новой версии больше места для субтитров."),
    ("Changes took 14 minutes and 43 seconds.", "Изменения заняли 14 минут 43 секунды."),
    ("Check the audio before going live.", "Проверьте звук перед началом эфира."),
    ("Do we have enough room for a second panel?", "Хватит ли места для второй панели?"),
    ("The default size is now 1920 × 1080.", "Размер по умолчанию теперь 1920 × 1080."),
    ("Let's compare the two versions side by side.", "Сравним обе версии в соседних окнах."),
    ("Check complete, no errors.", "Проверка завершена, ошибок нет."),
    ("Let's check the next table while we wait.", "Пока ждём, посмотрим на новую таблицу."),
    ("The update is available from the help menu.", "Обновление доступно через меню справки."),
    ("Keep the original frame rate during export.", "При экспорте оставьте исходную частоту кадров."),
    ("Use the arrow keys to move between frames.", "Для перехода между кадрами используйте стрелки."),
    ("Which version of the player did you use?", "Какую версию плеера вы использовали?"),
    ("The shorter clip starts at 00:03:27.", "Короткий клип начинается на отметке 00:03:27."),
    ("The timeline looks smoother at full speed.", "На полной скорости движение стало плавнее."),
    ("How many tests are still running?", "Сколько тестов ещё выполняется?"),
)


def _label(c, en, ru):
    return ru if c.ru else en


def _project(c, i):
    return _PROJECTS[i % len(_PROJECTS)][int(c.ru)]


def _message(c, i):
    return _MESSAGES[i % len(_MESSAGES)][int(c.ru)]


def _bar(c, app, v):
    c.rect(0, 0, c.w, 58, c.panel)
    for i, col in enumerate(("#e56555", "#eeb431", "#54b769")):
        c.rect(22 + 22 * i, 23, 13, 13, col, 7)
    c.text(120, 20, app, 17, bold=True)
    c.text(c.w // 2 - 190, 21, _project(c, v), 16, c.muted)
    c.text(c.w - 209, 21, _label(c, "View     Help     ···", "Вид     Справка     ···"), 15)
    c.rect(0, 57, c.w, 1, c.line)


def _sidebar(c, width, title, selected, *, code=False):
    c.rect(0, 58, width, c.h - 58, c.panel)
    c.rect(width - 1, 58, 1, c.h - 58, c.line)
    c.text(26, 91, title, 15, c.muted, bold=True, width=width - 50)
    for i, (_, _, slug) in enumerate(_PROJECTS):
        y = 146 + i * (39 if code else 51)
        if i == selected:
            c.rect(12, y - 11, width - 24, 37, c.soft, 7)
        text = slug + ".py" if code else _project(c, i)
        c.text(26, y, text, 15, c.accent if i == selected else c.fg, mono=code, width=width - 49)


def _composer(c, x, w, phrase, step):
    y = c.h - 140
    c.rect(x, y, w, 110, c.panel, 18)
    msg = phrase[:step * len(phrase) // 11]
    c.text(x + 23, y + 21, msg + "│" if msg else _label(c, "Write a message", "Напишите сообщение"),
           17, c.fg if msg else c.muted, width=w - 98)
    c.text(x + 22, y + 69, "+", 24, c.muted)
    c.rect(x + w - 58, y + 54, 40, 40, c.soft, 20)
    c.text(x + w - 44, y + 64, "↑", 18, c.accent, mono=True)


def _assistant(c, v, t):
    _bar(c, "Assistant", v)
    side = 316 if v % 3 else 0
    if side:
        _sidebar(c, side, _label(c, "Recent chats", "Недавние чаты"), v)
    split = v in (1, 3, 4, 6, 9)
    boundary = (c.w + side) // 2 if split else c.w
    w = min(944, boundary - side - 70)
    x = side + (boundary - side - w) // 2
    size = 15 if c.small else 18
    c.rect(x + 68, 99, w - 68, 73, c.soft, 19)
    c.text(x + 91, 124, _label(c, "Summarize the results for ", "Подведи итоги по теме ") + _project(c, v),
           size, width=w - 119)
    c.text(x, 214, _project(c, v), 24, bold=True)
    c.text(x, 264, _label(c, "Edited 3 files, ran 12 commands", "Изменено 3 файла, выполнено 12 команд"), 14, c.muted)
    for i in range(min(13, 6 + t)):
        y = 324 + i * 39 + (i // 4) * 19
        c.text(x, y, _message(c, i + v), size, width=w)
    _composer(c, x, w, _label(c, "Show me the next results", "Покажи следующие результаты"), t)
    if split:
        c.rect(boundary, 58, 1, c.h - 58, c.line)
        x, w = boundary + 46, c.w - boundary - 92
        c.text(x, 121, _label(c, "Test report", "Отчёт по тестам"), 28, bold=True)
        c.text(x, 185, _label(c, "Module", "Модуль"), 15, c.muted)
        c.text(x + w - 156, 185, _label(c, "Render time", "Время рендера"), 15, c.muted)
        for i in range(10):
            y = 236 + i * 56
            c.rect(x, y - 15, w, 1, c.line)
            c.text(x, y, _project(c, i + v), size, width=w - 178)
            c.text(x + w - 156, y, f"{88 + i * 83 + 9 * v} ms", size, mono=True)
        c.text(x, 836, _message(c, 7), size, width=w)


def _editor(c, v, t):
    _bar(c, "Code Studio", v)
    side = 282 if v % 4 else 0
    if side:
        _sidebar(c, side, _label(c, "EXPLORER", "ПРОВОДНИК"), v, code=True)
    module = _PROJECTS[v][2]
    c.rect(side, 58, c.w - side, 46, c.panel)
    for i, name in enumerate((module + ".py", "test_pipeline.py", "README.md")):
        c.text(side + 33 + 218 * i, 74, name, 15, c.accent if i == 0 else c.muted, mono=True)
    c.rect(side, 102, 210, 2, c.accent)
    small = c.small
    size, line = (14, 23) if small else (17, 29)
    bottom = c.h - (234 if v % 3 else 44)
    code = []
    for i in range(6):
        slug = _PROJECTS[(v + i) % 10][2]
        code.extend([
            f"# {_project(c, v + i)} — {_message(c, v + i)}",
            f"def build_{slug}(frames, fps={30 if i % 2 else 60}):",
            f"    target_width = {1280 + (v + i) % 3 * 320}",
            "    rendered = []",
            "    for index, frame in enumerate(frames):",
            "        if frame.width > target_width:",
            "            frame = resize(frame, width=target_width)",
            "        rendered.append((index / fps, frame))",
            "    return rendered",
            "",
            f"queue.register('{slug}', build_{slug})",
            "",
        ])
    start = v % 4 + t * (1 + v % 2)
    for i in range((bottom - 136) // line):
        y, text = 130 + i * line, code[start + i]
        if i == 7:
            c.rect(side, y - 4, c.w - side, line, c.soft)
        c.text(side + 29, y, f"{start+i+1:3}", size, c.muted, mono=True)
        if text:
            col = c.muted if text.startswith("#") else c.accent if text.startswith("def ") else c.fg
            c.text(side + 105, y, text, size, col, mono=True)
    if v % 3:
        c.rect(side, bottom, c.w - side, c.h - bottom, c.panel)
        c.text(side + 36, bottom + 20, _label(c, "OUTPUT      TERMINAL      TESTS", "ВЫВОД      ТЕРМИНАЛ      ТЕСТЫ"), 14, c.muted)
        c.text(side + 36, bottom + 66, "$ python -m unittest test_pipeline", size, mono=True)
        c.text(side + 36, bottom + 103, "." * (16 + t * 4), size, c.accent, mono=True)
        c.text(side + 36, bottom + 138, f"Ran {16+t*4} tests in {t+3}.41s", size, mono=True)
    c.rect(0, c.h - 36, c.w, 36, c.soft)
    c.text(20, c.h - 26, f"main     Python 3.11     UTF-8     Ln {start+8}, Col 12", 14, mono=True)


def _terminal(c, v, t):
    _bar(c, "Terminal", v)
    size, line = (14, 23) if c.small else (17, 29)
    split = v in (0, 2, 5, 7, 9)
    stop = c.w * 2 // 3 if split else c.w
    c.text(28, 91, f"$ make test MODULE={_PROJECTS[v][2]} JOBS={2 + v}", size, c.accent, mono=True)
    count = (c.h - 220) // line
    first = 1 + v * 109 + t * (v % 3 + 1)
    for i in range(count):
        n = first + i
        slug = _PROJECTS[n % 10][2]
        status = _label(c, "passed", "готово")
        message = f"[{n:04d}/1500]  {status}  tests/test_{slug}.py::test_render_{n%31:02d}   {13 + n*17%938:>4} ms"
        if n % 6 == 0:
            message = f"  -> {slug}   1920x1080   fps={30 if n%4 else 60}   frames={n*41}   elapsed=00:{n%60:02d}.{i:02d}"
        c.text(28, 138 + i * line, message, size, c.muted if n % 6 == 0 else c.fg, mono=True, width=stop - 54)
    c.text(28, c.h - 65, f"{first+count-1} / 1500    " + _message(c, 7), size, c.accent, mono=True)
    if split:
        c.rect(stop, 58, 1, c.h - 58, c.line)
        c.text(stop + 28, 91, "$ make stats", size, c.accent, mono=True)
        for i in range(count):
            n = first * 13 + i
            c.text(stop + 28, 138 + i * line, f"{_PROJECTS[i%10][2]:14}  {n%93:2}%  {n%400:3} MB   {n%72:2} fps",
                   size, c.muted if i % 2 else c.fg, mono=True)


def _teamchat(c, v, t):
    _bar(c, "Team chat", v)
    side = 292 + (v % 3) * 22
    _sidebar(c, side, _label(c, "CHANNELS", "КАНАЛЫ"), v)
    right = c.w - (390 if v in (1, 2, 5, 6, 9) else 0)
    x, w = side + 38, right - side - 76
    c.text(x, 88, "# " + _PROJECTS[v][2], 22, bold=True)
    c.text(x + w - 212, 91, _label(c, "Search     ···", "Поиск     ···"), 16, c.muted)
    c.rect(side, 137, right - side, 1, c.line)
    size, line = (15, 82) if c.small else (18, 104)
    names = ("Studio", "Art", "QA", "Video", "Audio", "Design")
    colors = ("#33659b", "#367552", "#855540", "#644faa", "#9b3970", "#336c7f")
    for i in range((c.h - 307) // line):
        n, y = i + v + t // 2, 166 + i * line
        name = names[n % 6]
        c.rect(x, y, 48, 48, colors[n % 6], 11)
        c.text(x + 14, y + 12, name[0], 22, "#ffffff", bold=True)
        c.text(x + 68, y, name, 16, bold=True)
        c.text(x + 165, y + 2, f"14:{n+10:02}", 13, c.muted)
        c.text(x + 68, y + 30, _message(c, n), size, width=w - 84)
    _composer(c, x, w, _message(c, v + 3), t)
    if right < c.w:
        c.rect(right, 58, 1, c.h - 58, c.line)
        c.text(right + 26, 91, _label(c, "Shared files", "Общие файлы"), 19, bold=True)
        for i in range(7):
            y = 166 + i * 105
            c.text(right + 25, y, f"{_PROJECTS[(i+v)%10][2]}_{v+1}.mp4", 16)
            c.text(right + 25, y + 36, f"{(i+2)*47} MB   ·   00:{i+1:02}:23", 14, c.muted)


def _browser(c, v, t):
    _bar(c, "Browser", v)
    c.rect(0, 58, c.w, 66, c.panel)
    c.text(33, 78, "←    →", 21, c.muted, mono=True)
    c.rect(148, 68, c.w - 288, 43, c.bg, 18)
    slug = _PROJECTS[v][2]
    c.text(176, 81, f"docs.example.org/{'ru' if c.ru else 'en'}/guide/{slug}", 16)
    c.text(50, 157, _label(c, "Studio manual", "Справочник"), 23, bold=True)
    c.text(c.w - 500, 161, _label(c, "Guides       Releases       Community", "Инструкции       Версии       Сообщество"), 17, c.accent)
    c.rect(0, 216, c.w, 1, c.line)
    side = 333 if v % 3 else 0
    if side:
        for i in range(10):
            c.text(49, 273 + i * 47, _project(c, i), 16, c.accent if i == v else c.muted, width=260)
    x = side + 72 if side else (c.w - 1120) // 2
    w = min(1120, c.w - x - 42)
    size = 16 if c.small else 19
    for j in range(6):
        n = v + j
        y = 262 + j * 246 - t * (39 + 4 * (v % 3))
        if 225 < y < c.h - 40:
            c.text(x, y, _project(c, n), 28, bold=True)
        for i in range(3):
            row = y + 55 + 33 * i
            if 225 < row < c.h - 25:
                c.text(x, row, _message(c, 3*n + i) + " " + _message(c, 3*n + i + 4), size, width=w)
        if 225 < y + 164 < c.h - 53:
            c.rect(x, y + 164, w, 51, c.panel, 8)
            sample = f"studio preview --module {_PROJECTS[n%10][2]} --width {1280 + (n%3)*320} --fps {30 if n%2 else 60}"
            c.text(x + 20, y + 180, sample, size - 1, c.accent, mono=True)
    c.rect(c.w - 10, 231 + t * 49, 6, 230, c.line, 3)


_RENDERERS = dict(assistant=_assistant, editor=_editor, terminal=_terminal, teamchat=_teamchat, browser=_browser)
KINDS = tuple(_RENDERERS)


def render(c, kind, variant, step):
    _RENDERERS[kind](c, variant, step)
