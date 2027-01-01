"""Assemble the three looping images and their motion-free alternatives."""

from calendar import monthrange
from functools import partial

from .encode import gif_encoder
from .links import masthead, univer
from .overview import TOOLS, overview
from .skyline import by_month


def timeline(groups, languages):
    """Advance the calendar and the sign independently. Both wrap without a cut."""
    last = groups[-1][-1].date
    # Open on the last completed month when today is only partway through one.
    start = len(groups) - (1 if last.day == monthrange(last.year, last.month)[1] else 2)
    cycle = len(groups) * 2400
    events = {
        0: {
            "month": start,
            "language": languages.index("Go"),
            "tools": 0,
            "fade": 0,
            "light": 1,
        }
    }
    for i in range(len(groups)):
        t = (i + 1) * 2400
        events.setdefault(t - 140, {})["fade"] = 1
        events.setdefault(t, {}).update(month=(start + i + 1) % len(groups), fade=0)
    # The billboard dims for a moment as the sign changes, with a much
    # longer reading interval than the transition. No language has a rank.
    for i in range(len(languages)):
        t = round((i + 1) * cycle / len(languages) / 10) * 10 - 740
        events.setdefault(t - 80, {})["light"] = 0.53
        events.setdefault(t, {}).update(
            language=(languages.index("Go") + i + 1) % len(languages), light=0.74
        )
        events.setdefault(t + 80, {})["light"] = 1
    for i in range(len(TOOLS)):
        t = round((i + 1) * cycle / len(TOOLS) / 10) * 10 - 1640
        events.setdefault(t, {})["tools"] = (i + 1) % len(TOOLS)
    times = sorted(events)
    state = {}
    for t, end in zip(times, times[1:]):
        state.update(events[t])
        yield state.copy(), end - t


def _overview_frames(config, days, metrics, mobile):
    skills = config["capabilities"]
    for state, delay in timeline(by_month(days), skills["languages"]):
        yield overview(skills, days, metrics, mobile, **state), delay


def _loop(render, frames, duration, hold):
    for frame in range(frames):
        yield render(frame / frames), hold if frame == 0 else duration


def scenes(config, days, metrics, activity_only=False):
    for mobile in (False, True):
        suffix = "-mobile" if mobile else ""
        if not activity_only:
            name = partial(masthead, config["identity"], mobile)
            yield "code-pass" + suffix, _loop(name, 36, 90, 1600)
        yield "overview" + suffix, _overview_frames(config, days, metrics, mobile)
        if not activity_only:
            pass_link = partial(univer, config["organization"], mobile)
            yield "univer" + suffix, _loop(pass_link, 18, 80, 3300)


def render_all(output_dir, config, days, metrics, activity_only=False):
    assets = []
    with gif_encoder() as encode:
        for name, frames in scenes(config, days, metrics, activity_only):
            still = output_dir / (name + ".png")
            animation = output_dir / (name + ".gif")
            encode(animation, frames, still=still)
            assets.extend([animation, still])
    return assets
