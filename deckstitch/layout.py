"""Compose editable shapes and text without depending on an office application."""

from math import cos, pi

from .canvas import HEIGHT, WIDTH, Canvas, estimate
from .theme import Theme, contrast, mix


def coast(c, t):
    """Cut-paper headlands, a sun, and its broken reflection."""
    sky = mix(t.paper, t.sea, 0.18)
    c.box(650, 0, 630, HEIGHT, sky)
    c.box(828, 114, 258, 258, t.accent, oval=True)
    for x, y, size in ((735, 167, 20), (786, 123, 13), (812, 151, 9)):
        c.polygon(
            [
                (x - size, y - 5),
                (x - 5, y - 3),
                (x, y),
                (x + 6, y - 5),
                (x + size, y - 8),
                (x + 7, y - 1),
                (x, y + 5),
                (x - 6, y + 1),
            ],
            t.ink,
        )
    c.polygon(
        [(650, 310), (716, 290), (770, 306), (849, 346), (932, 359), (1020, 409), (650, 420)],
        mix(t.sea, sky, 0.48),
    )
    c.polygon(
        [
            (1280, 244),
            (1213, 245),
            (1190, 269),
            (1130, 280),
            (1112, 303),
            (1055, 326),
            (1041, 368),
            (988, 390),
            (972, 410),
            (1280, 410),
        ],
        mix(t.sea, t.ink, 0.35),
    )
    c.box(650, 400, 630, 320, t.sea)
    c.box(650, 400, 630, 5, t.paper)
    for j, (start, end) in enumerate(
        (
            (839, 1073),
            (884, 1035),
            (911, 1050),
            (873, 1001),
            (931, 1027),
            (913, 984),
            (949, 996),
            (906, 950),
        )
    ):
        c.box(
            start,
            405 + j * 18 + j * j,
            end - start,
            5 if j % 2 else 9,
            mix(t.accent, t.paper, 0.16 + j * 0.08),
        )
    for x, y, w in (
        (707, 432, 88),
        (1084, 445, 150),
        (1125, 470, 64),
        (807, 514, 93),
        (1032, 573, 210),
        (1092, 601, 76),
        (924, 657, 134),
        (1147, 683, 133),
        (828, 451, 34),
        (714, 413, 18),
    ):
        c.box(x, y, w, 3, mix(t.paper, t.sea, 0.48))
    c.polygon(
        [
            (650, 463),
            (695, 472),
            (705, 487),
            (780, 505),
            (744, 521),
            (818, 541),
            (901, 560),
            (844, 571),
            (766, 576),
            (650, 574),
        ],
        mix(t.sea, t.ink, 0.5),
    )
    c.polygon(
        [(650, 537), (753, 579), (828, 596), (885, 633), (994, 665), (1068, 720), (650, 720)], t.ink
    )


def folds(c, t):
    c.box(660, 0, 620, HEIGHT, t.sea)
    c.polygon([(660, 0), (1100, 0), (660, 440)], mix(t.sea, t.paper, 0.3))
    c.polygon([(660, 590), (1280, 90), (1280, 720), (660, 720)], t.ink)
    c.polygon([(660, 590), (874, 720), (1280, 720), (1280, 90)], t.accent)
    c.polygon([(660, 590), (1280, 90), (890, 590)], mix(t.accent, t.paper, 0.43))
    c.box(752, 100, 156, 156, t.paper, oval=True)


def footer(c, t):
    if t.motif == "plain":
        return
    if t.motif == "fold":
        c.polygon([(840, 720), (1280, 550), (1280, 720)], t.sea)
        c.polygon([(960, 720), (1280, 675), (1280, 720)], t.accent)
    else:
        c.box(1004, 538, 132, 132, t.accent, oval=True)
        for offset, tone in ((615, 0.58), (652, 0.83), (695, 1.0)):
            wave = [
                (x, round(offset + 21 * cos(x * pi / 400 + offset / 60)))
                for x in range(0, WIDTH + 1, 16)
            ]
            c.polygon([*wave, (WIDTH, HEIGHT), (0, HEIGHT)], mix(t.paper, t.sea, tone))


def compose(slide, t: Theme, pictures=None) -> Canvas:
    quote = slide.kind == "quote"
    bg, ink = (t.ink, t.paper) if quote else (t.paper, t.ink)
    c = Canvas(bg, t.font, slide.title, slide.notes)
    if slide.image and slide.image not in (pictures or {}):
        raise ValueError(f"缺少配图 {slide.image}")
    narrow = slide.kind == "cover" and (t.motif != "plain" or slide.image)
    width = 516 if narrow else 1120
    if slide.tag:
        c.box(80, 69, 15, 15, t.accent)
        c.text(
            "题签", slide.tag, 110, 52, width - 30, 48, 19, ink, bold=True, minimum=16, center=True
        )
    if slide.kind == "cover":
        if slide.image:
            c.picture(pictures[slide.image], slide.alt, 632, 48, 600, 624)
        elif t.motif == "coast":
            coast(c, t)
        elif t.motif == "fold":
            folds(c, t)
        title_size = 104 if estimate(slide.title, True) <= 5 else 80
        c.text(
            "封面标题",
            slide.title,
            76,
            159 if slide.body else 183,
            width,
            280 if slide.body else 350,
            title_size,
            ink,
            bold=True,
            minimum=34,
            center=True,
        )
        if slide.body:
            c.box(82, 441, 60, 5, t.accent)
            c.text("副标题", slide.body, 80, 479, width, 165, 31, ink, minimum=19)
        return c
    if quote:
        c.text("引语标题", slide.title, 80, 122, 1120, 62, 28, ink)
        c.box(80, 224, 9, 260, t.accent)
        c.text(
            "引语", slide.items[0], 129, 204, 1046, 300, 67, ink, bold=True, minimum=32, center=True
        )
        c.text("引语说明", slide.body, 132, 544, 1046, 120, 28, ink)
        return c
    c.text("标题", slide.title, 78, 120, 1120, 112, 61, ink, bold=True, minimum=32, center=True)
    if slide.kind == "text":
        if slide.image:
            if slide.body:
                c.box(80, 260, 72, 5, t.accent)
                c.text("正文", slide.body, 80, 293, 462, 345, 31, ink, minimum=20)
                c.picture(pictures[slide.image], slide.alt, 573, 247, 627, 409)
            else:
                c.picture(pictures[slide.image], slide.alt, 80, 238, 1120, 418)
            return c
        c.box(80, 260, 72, 5, t.accent)
        c.text(
            "正文",
            slide.body,
            80,
            306,
            1110,
            211 if t.motif != "plain" else 352,
            36,
            ink,
            minimum=22,
        )
        footer(c, t)
        return c
    if slide.body:
        c.text("导语", slide.body, 80, 239, 1120, 82, 26, ink, center=True)
    top = 338 if slide.body else 261
    step = min(142, (658 - top) // len(slide.items))
    muted = mix(bg, ink, 0.16)
    label_color = t.sea if contrast(t.sea, bg) >= 4.5 else ink
    for index, item in enumerate(slide.items):
        y = top + index * step
        if slide.kind == "bars":
            value = slide.values[index]
            c.text("类别", item, 80, y, 280, step - 2, 28, ink, bold=True, center=True)
            c.box(370, y + step // 2 - 12, 678, 24, muted)
            if value > 0:
                c.box(
                    370,
                    y + step // 2 - 12,
                    max(1, round(6.78 * value)),
                    24,
                    t.accent if index == 0 else t.sea,
                )
            c.text("百分比", f"{value:g}%", 1080, y, 126, step - 2, 31, ink, bold=True, center=True)
        else:
            c.box(80, y, 1120, 2, muted)
            c.text(
                "序号", f"{index + 1:02}", 80, y, 90, step, 28, label_color, bold=True, center=True
            )
            c.text("列表项", item, 193, y + 5, 1007, step - 10, 32, ink, center=True)
    return c


def compose_all(slides, theme, pictures=None):
    canvases = []
    for index, slide in enumerate(slides, 1):
        try:
            canvases.append(compose(slide, theme, pictures))
        except ValueError as error:
            raise ValueError(f"第 {index} 页 · {error}") from error
    return canvases
