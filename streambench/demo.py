"""Two artificial outputs for the same six-digit sign-in code, one frame apart."""
import json

from classic.score import labelled_report, one


def fixture():
    # The frame counter is deliberately identical to the private code.
    return {
        "id": "demo-0001", "width": 1280, "height": 720, "fps": 30, "frames": 90,
        "game": "demo", "language": "en", "dark": True,
        "shots": [[0, "game", "demo"]], "via": ["popup"],
        "items": [
            {"id": 0, "type": "secret", "kind": "code", "group": "login", "value": "482913"},
            {"id": 1, "type": "lookalike", "kind": "count", "group": "render", "value": "482913"},
            {"id": 2, "type": "text", "kind": "label", "group": "render", "value": "Frame count"},
            {"id": 3, "type": "text", "kind": "label", "group": "login", "value": "Sign-in code"},
        ],
        "tracks": [
            [0, 30, 60, 400, 240, 120, 30, 0, 6, 0],
            [1, 0, 90, 400, 160, 120, 30, 0, 6, 0],
            [2, 0, 90, 100, 160, 220, 30, 0, 11, 0],
            [3, 30, 60, 100, 240, 220, 30, 0, 12, 0],
        ],
    }


def save(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def timing_demo(out):
    labels = out / "labels" / "demo-0001.json"
    labels.parent.mkdir(parents=True)
    save(labels, fixture())
    for offset, name in enumerate(("on-time", "one-frame-late")):
        folder = out / name
        folder.mkdir()
        save(folder / labels.name, {"masks": [[30 + offset, 60, 400, 240, 120, 30]]})
        result = labelled_report([one((str(labels), str(folder)))])
        save(out / (name + ".json"), result)
        print(f"Classic example · {name} · {result['leaked']}/1 exposed")
