"""Animate all moving parts of the press, example and paper in a single GIF."""

from functools import partial
from math import cos, pi

from .encode import gif_encoder
from .links import masthead, univer
from .press import FRAMES, press


def impressions(skills, weeks, metrics, mobile):
    languages = skills["languages"]
    start = languages.index("Go")
    for step in range(len(languages)):
        active = (step + start) % len(languages)
        for frame in range(FRAMES):
            phase = (1 - cos(pi * frame / FRAMES)) / 2
            # Hold the program long enough to read, then advance one impression.
            yield (
                press(skills, weeks, metrics, mobile, active, phase),
                2700 if frame == 0 else 60,
            )


def loop(render, frames, duration):
    for frame in range(frames):
        yield render(frame / frames), duration


def scenes(config, weeks, metrics, activity_only=False):
    for mobile in (False, True):
        suffix = "-mobile" if mobile else ""
        if not activity_only:
            name = partial(masthead, config["identity"], mobile)
            yield "masthead" + suffix, loop(name, 32, 100)
        yield (
            "press" + suffix,
            impressions(config["capabilities"], weeks, metrics, mobile),
        )
        if not activity_only:
            seal = partial(univer, config["organization"], mobile)
            yield "univer" + suffix, loop(seal, 36, 120)


def render_all(output_dir, config, weeks, metrics, activity_only=False):
    assets = []
    with gif_encoder() as encode:
        for name, frames in scenes(config, weeks, metrics, activity_only):
            still = output_dir / (name + ".png")
            animation = output_dir / (name + ".gif")
            encode(animation, frames, still=still)
            assets.extend([animation, still])
    return assets
