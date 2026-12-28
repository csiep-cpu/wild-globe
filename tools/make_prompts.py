# Writes drawings/PROMPTS.md — one image-generation prompt per entry, all in the same house style.
import re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
src = ((root / "animals.js").read_text() + (root / "animals2.js").read_text() + (root / "animals3.js").read_text())
rows = re.findall(r'\{ id: "([^"]+)".*?animal: "([^"]+)", latin: "([^"]+)"', src, re.S)
STYLE = ("hand-drawn naturalist field-guide illustration, confident dip-pen ink linework with fine stipple "
         "and cross-hatch shading, loose transparent watercolour washes in a muted earthy palette "
         "(ochre, olive, rust, slate blue, bone), in the manner of a 19th-century natural-history plate, "
         "full body, three-quarter side view, centred, isolated on a fully transparent background, "
         "no ground, no shadow, no text, no border")
out = ["# Drawing prompts", "",
       "Same style for every animal so the globe feels like one hand made it.",
       "Save each result as a **transparent PNG** named exactly like the id, e.g. `drawings/fossa.png`,",
       "then run `python3 tools/build_drawings.py`.", "",
       "**House style (append to every prompt):**", "", "> " + STYLE, ""]
for id_, animal, latin in rows:
    out += [f"### `{id_}`", f"A {animal} (*{latin}*), {STYLE}.", ""]
(root / "drawings" / "PROMPTS.md").write_text("\n".join(out))
print(len(rows), "prompts written")
