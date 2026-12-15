# Yaris ve karsilastirma videolari icin Ingilizce baslik/aciklama/etiketler (dunya geneli arama icin).
# Kurallar: TikTok ve Instagram en fazla 5 hashtag; YouTube basligi 100 karakter.
RACE_TITLES = [
    "16 Countries Marble Race – Who Wins? 🏆",
    "Country Marble Race: Only One Survives 🌍",
    "Which Country Wins This Marble Race? 🏁",
    "16 Countries Enter, Only 1 Wins | Marble Race",
    "Country Ball Elimination Race – Pick Your Country! 🏆",
]


def race_meta(rng, info):
    title = rng.choice(RACE_TITLES)
    countries = ", ".join(info["countries"])
    desc = (f"{title}\n\n16 countries race through 4 rounds of obstacles: pegs, spinners and ramps. "
            "Only the top half goes through each round, until one winner is left. "
            "Pick your country before the start and tell us in the comments!\n\n"
            f"Countries in this race: {countries}\n\n"
            "A new race every day. Subscribe so your country gets its chance.\n\n"
            "#marblerace #countryballs #countries #satisfying #shorts")
    return {
        "title": title, "youtube_title": title[:100], "youtube_description": desc[:4900],
        "tiktok_caption": f"{title} Pick your country before it starts 👇\n\n"
                          "#marblerace #countryballs #satisfying #brainglitch #fyp",
        "x_text": f"{title}\n\nPick your country before it starts 👇\n\n#marblerace #countries",
        "tags": ["marblerace", "countryballs", "countries", "satisfying", "race"],
        "why": f"Winner: {info['winner']}",
    }


def compare_meta(rng, d):
    title = d["yt_title"]
    tags = d["tags"]
    hs = " ".join("#" + t for t in tags)
    desc = (f"{title}\n\n{d['hook']} A 3D size comparison, from smallest to largest.\n\n"
            f"{d['source']}.\n\nNew comparison every day. {d.get('ask', '')}\n\n{hs} #shorts")
    return {
        "title": title, "youtube_title": title[:100], "youtube_description": desc[:4900],
        "tiktok_caption": f"{title} {d['hook']}\n\n" + " ".join("#" + t for t in tags[:3]) + " #brainglitch #fyp",
        "x_text": f"{title}\n\n{d['hook']}\n\n#" + tags[0] + " #" + tags[-1],
        "tags": tags,
        "why": d["source"],
    }
