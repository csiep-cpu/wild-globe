# Generates a colourful, transparent-background illustration for each entry with OpenAI's image API.
#
#   python3 tools/generate_drawings.py --only gorillas fossa axolotl     # test a few first
#   python3 tools/generate_drawings.py                                   # everything still missing
#
# Reads OPENAI_API_KEY from ./.env (never commit that file). Skips ids that already have a drawing.
# Writes drawings/<id>.png (600px, for the card) and drawings/thumb/<id>.png (160px, for the globe pin),
# then rebuilds drawings.js.
import argparse, base64, json, os, pathlib, re, subprocess, sys, time, urllib.request, urllib.error

root = pathlib.Path(__file__).resolve().parent.parent
STYLE = ("A single {animal} ({latin}), {pose}. Colourful hand-painted gouache illustration with clean, confident "
         "shapes and a little visible brush texture; true-to-life natural colours, rich but not neon; friendly "
         "and characterful without being cartoonish; like a modern wildlife picture-book illustration. "
         "Full body, centred, filling most of the frame. Isolated on a fully transparent background — "
         "no ground, no shadow, no scenery, no text, no border.")
POSE = {"sea": "swimming, side view", "sky": "in a characteristic pose, wings visible"}
# Extra notes so the animal looks like the WILD one people will actually see.
HINTS = {
    "axolotl": "wild-type colouring: dark olive-brown and charcoal with gold speckles and dark feathery gills — NOT the pink pet form",
    "spirit-bear": "a black bear with a creamy-white coat (the white Kermode 'spirit bear' morph), dark nose and eyes",
    "kurile-bears": "a large wet brown bear holding a red sockeye salmon in its jaws",
    "pink-dolphin": "a pink Amazon river dolphin (boto) with long beak and bulbous forehead",
    "pink-dolphin-hk": "a bubblegum-pink adult Chinese white dolphin with long slender beak",
    "hectors": "small stocky grey dolphin with black face, black flippers and a distinctive rounded black dorsal fin",
    "giant-panda": "a wild Qinling giant panda with slightly brownish (rather than black) patches, chewing bamboo",
    "glowworms": "NOT a worm or insect body. Paint a cave-ceiling scene in miniature: dozens of glowing blue-green pinpoint lights, each with a long dangling glowing silk thread beaded with droplets, like a luminous starry curtain, within a rough rounded shape of dark cave rock",
    "fireflies": "a single firefly in flight with its abdomen glowing yellow-green",
    "christmas-crabs": "a bright scarlet-red land crab, front view, claws raised",
    "jellyfish": "a translucent golden-orange jellyfish with short frilly oral arms",
    "sardine-run": "a common dolphin bursting through a small silver swirl of sardines",
    "bubble-net": "a humpback whale lunging up mouth-open with a ring of bubbles around it",
    "marlin-baitball": "a striped marlin with lit-up blue stripes slashing at a small swirl of sardines",
    "olm": "a pale pinkish-white blind cave salamander with tiny red external gills",
    "orangutan": "an adult Bornean orangutan with long shaggy orange-red hair, hanging by one arm",
    "starlings": "a single common starling in iridescent winter plumage, plus a small swirling murmuration shape behind it",
    "kasanka-bats": "a straw-coloured fruit bat in flight, wings spread",
    "golden-monkey": "bright golden-orange back and flanks, black limbs, black crown and tail, sitting among green bamboo stems (bamboo only as a small prop)",
    "coral-spawning": "a branching staghorn coral releasing a cloud of tiny pink-orange egg bundles drifting upward",
    "bruny-island": "a pure white (leucistic) Bennett's wallaby: clearly a small kangaroo-type marsupial with a long thick tail, large hind feet and upright posture — NOT a rabbit",
    "lake-malawi": "a small group of three vivid electric-blue and yellow mbuna cichlid fish",
    "selangor-fireflies": "a small mangrove twig with several softly glowing fireflies",
    "loango": "a hippo bursting out of an ocean wave in white surf spray",
    "ndutu-calving": "a newborn wildebeest calf standing beside its mother",
    "wapusk-cubs": "a polar bear mother with two small fluffy cubs",
    "bonito": "a bright golden dorado fish, side view",
    "tari-bop": "a blue bird-of-paradise hanging upside down displaying its blue plumes",
    "hanifaru": "a reef manta ray with mouth open, swooping, plankton specks around it",
    "chitwan": "an Indian one-horned rhinoceros with armour-like skin folds",
    "cape-cross": "a Cape fur seal pup and adult resting together",
    "bosque-geese": "a wild snow goose in flight with white body, distinctly black wingtips and a pink bill with a dark grin patch",
    "douc": "maroon-red lower legs, white forearms, black thighs, golden-orange face with white whiskers, grey body",
    "mulu-bats": "a small dark free-tailed bat in flight, wings spread, plus a faint spiralling ribbon of tiny bats behind it",
    "gibbon-experience": "an adult black crested gibbon hanging by one long arm, all black with a small tuft crest",
    "khao-yai": "a great hornbill in flight with its big yellow casque and black-and-white wings",
    "beach-kangaroos": "a wallaby standing on sand",
    "cenderawasih": "a whale shark swimming near-vertical at the surface, mouth open, a few small silver baitfish around its mouth",
    "arfak": "a plain olive-brown vogelkop bowerbird standing beside its small hut-like bower of sticks with a little pile of bright red berries, blue beetle wings and orange flowers in front",
    "standardwing": "a male standardwing bird-of-paradise displaying: olive-brown body, glossy emerald-green breast shield fanned out, and two pairs of long thin white feather 'standards' sticking up from each wing",
    "banda-hammerheads": "a scalloped hammerhead shark, side-on, wide hammer head clearly visible",
    "nantu-babirusa": "a North Sulawesi babirusa: an almost hairless grey pig whose upper tusks grow up through the top of its snout and curve back toward its forehead",
    "maleo": "a maleo megapode: glossy black back, pale rosy-pink belly, bare yellow face and a black casque helmet on its head, standing",
    "kakaban": "a translucent golden-orange Mastigias jellyfish with a round bell and short frilly oral arms",
    "moalboal": "a dense swirling tornado-shaped school of silver sardines",
    "tubbataha": "a whitetip reef shark swimming over a small coral head",
    "apo-island": "a green sea turtle swimming, flippers spread, with a small tuft of seagrass",
    "philippine-eagle": "a Philippine eagle perched, with its shaggy cream-and-brown spiky crest raised, pale blue-grey deep bill, white underparts",
    "bais-dolphins": "a spinner dolphin leaping and spinning out of the water",
    "anilao": "a vivid purple-and-orange nudibranch sea slug with frilly gills, on a tiny piece of reef",
    "subic-bats": "a giant golden-crowned flying fox in flight: huge dark wings spread, golden-cream crown on its head, fox-like face",
    "palawan-peacock": "a male Palawan peacock-pheasant: iridescent blue-purple crest and back, white eyebrow stripe, displaying its dark tail spotted with blue-green eye spots",
}

def env_key():
    if os.environ.get("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"]
    f = root / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if line.startswith("OPENAI_API_KEY="):
                return line.split("=", 1)[1].strip()
    sys.exit("No OPENAI_API_KEY found in environment or .env")

def entries():
    src = ((root / "animals.js").read_text() + (root / "animals2.js").read_text() + (root / "animals3.js").read_text())
    return re.findall(r'\{ id: "([^"]+)".*?animal: "([^"]+)", latin: "([^"]+)".*?kind: "([^"]+)"', src, re.S)

def generate(key, model, prompt, quality):
    body = json.dumps({"model": model, "prompt": prompt, "size": "1024x1024", "quality": quality,
                       "background": "transparent", "output_format": "png", "n": 1}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as r:
        return base64.b64decode(json.load(r)["data"][0]["b64_json"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="ids to generate")
    ap.add_argument("--model", default=os.environ.get("IMAGE_MODEL", "gpt-image-2.6-sunburst"))
    ap.add_argument("--quality", default="medium", choices=["low", "medium", "high"])
    ap.add_argument("--redo", action="store_true", help="overwrite existing drawings")
    a = ap.parse_args()
    key = env_key()
    out, thumbs = root / "drawings", root / "drawings" / "thumb"
    thumbs.mkdir(parents=True, exist_ok=True)
    todo = [e for e in entries() if (not a.only or e[0] in a.only) and (a.redo or not (out / f"{e[0]}.png").exists())]
    print(f"{len(todo)} to generate with {a.model} ({a.quality})")
    for i, (id_, animal, latin, kind) in enumerate(todo, 1):
        prompt = STYLE.format(animal=animal, latin=latin, pose=POSE.get(kind, "standing, three-quarter side view"))
        if HINTS.get(id_): prompt += " Important: " + HINTS[id_] + "."
        for attempt in range(3):
            try:
                png = generate(key, a.model, prompt, a.quality)
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode()[:300]
                print(f"  {id_}: HTTP {e.code} {msg}")
                if e.code in (400, 401, 403) or "insufficient_quota" in msg: sys.exit(1)
                time.sleep(10 * (attempt + 1))
        else:
            continue
        big = out / f"{id_}.png"
        big.write_bytes(png)
        small = thumbs / f"{id_}.png"
        small.write_bytes(png)
        subprocess.run(["sips", "-Z", "600", str(big)], capture_output=True)    # macOS built-in resize, keeps alpha
        subprocess.run(["sips", "-Z", "160", str(small)], capture_output=True)
        print(f"[{i}/{len(todo)}] {id_}")
    subprocess.run([sys.executable, str(root / "tools" / "build_drawings.py")])

if __name__ == "__main__":
    main()
