# Brain Glitch - ekran yazilari, basliklar, aciklamalar (her video icin rastgele secilir)

ON_SCREEN = {
    "afterimage_scene": {
        "top": ["KEEP LOOKING AT THE DOT", "STARE AT THE RED DOT", "DON'T MOVE YOUR EYES",
                "ONLY LOOK AT THE DOT"],
        "sub": ["until the timer hits zero", "don't blink...", "your brain is about to glitch",
                "trust me on this one"],
        "after": ["NOW IT'S IN COLOR?!", "THIS PHOTO IS BLACK & WHITE",
                  "YOUR BRAIN JUST PAINTED THIS", "WAIT... WHERE'S THE COLOR FROM?"],
        "after_sub": ["(move your eyes and it's gone)", "keep staring at the dot",
                      "it's 100% black & white"],
        "why_title": ["WHY DID THAT HAPPEN?", "WHAT JUST HAPPENED?", "HERE'S THE GLITCH"],
        "why": [
            "Staring tires out the color cells (cones) in your eyes. When the gray photo appears, "
            "the tired cells fire less, so your brain fills in the opposite colors: the real ones.",
            "The first picture had inverted colors. Your cones got tired of them, so on the gray "
            "photo your brain 'sees' the opposite colors. It's called a negative afterimage.",
        ],
    },
    "afterimage_flag": {
        "top": ["STARE AT THE DOT", "DON'T MOVE YOUR EYES", "KEEP YOUR EYES ON THE DOT"],
        "sub": ["a real flag is hiding here", "a country's flag will appear",
                "these are the wrong colors..."],
        "after": ["WHICH COUNTRY IS IT?", "WHAT FLAG DO YOU SEE?", "NAME THE COUNTRY!"],
        "after_sub": ["comment before the reveal", "the screen is just white", "don't blink"],
        "reveal_top": ["IT WAS...", "THE ANSWER:", "DID YOU GET IT?"],
        "why_title": ["HOW DID THAT WORK?", "WHY YOU SAW IT"],
        "why": [
            "You stared at the flag in its opposite colors. Your color cells got tired, so on the "
            "white screen your brain showed the opposite of the opposite: the real flag.",
        ],
    },
    "spiral": {
        "top": ["STARE AT THE CENTER", "LOOK AT THE CENTER ONLY", "DON'T LOOK AWAY"],
        "sub": ["then look at the picture", "for the whole countdown", "your brain is warming up..."],
        "after": ["NOW LOOK AT THE PICTURE", "LOOK AT THE PHOTO NOW", "IT'S MOVING?!"],
        "after_sub": ["it's a still image...", "this is NOT a video", "it's melting!"],
        "why_title": ["WHY IS IT MOVING?", "WHAT JUST HAPPENED?"],
        "why": [
            "Motion-sensing neurons in your brain got tired of the spin. When it stopped, the "
            "opposite-direction neurons won for a few seconds, so a still photo seemed to move. "
            "This is the motion aftereffect.",
        ],
    },
    "troxler": {
        "top": ["STARE AT THE +", "LOOK ONLY AT THE CROSS", "DON'T MOVE YOUR EYES"],
        "sub": ["watch the colors around it", "the colors will vanish", "keep going..."],
        "after": ["DID THE COLORS VANISH?", "WHERE DID THEY GO?"],
        "after_sub": ["they never left the screen", "move your eyes to bring them back"],
        "why_title": ["WHY DID THEY DISAPPEAR?", "THE TROXLER EFFECT"],
        "why": [
            "Your brain ignores blurry things in your side vision that don't change, to save "
            "effort. No change means no signal, so the colors fade away. This is Troxler fading.",
        ],
    },
    "lilac": {
        "top": ["LOOK ONLY AT THE +", "STARE AT THE CROSS", "DON'T FOLLOW THE DOTS"],
        "sub": ["watch the {color} dots", "keep your eyes on the +", "something will change..."],
        "after": ["SEE THE {comp} DOT?", "WHERE DID THE {color} GO?"],
        "after_sub": ["there is no {comp} dot", "only {color} dots on screen"],
        "why_title": ["THE LILAC CHASER", "WHY DID IT CHANGE?"],
        "why": [
            "Staring makes the {color} dots fade (your brain ignores them). The gap that moves "
            "around leaves a {comp} afterimage, so it looks like a {comp} dot is racing in a circle.",
        ],
    },
    "mib": {
        "top": ["STARE AT THE GREEN DOT", "LOOK ONLY AT THE CENTER", "DON'T MOVE YOUR EYES"],
        "sub": ["watch the 3 yellow dots", "the yellow dots will vanish", "count the yellow dots"],
        "after": ["DID THEY DISAPPEAR?", "WHERE DID THEY GO?"],
        "after_sub": ["they never moved", "they were there the whole time"],
        "why_title": ["MOTION-INDUCED BLINDNESS", "WHY DID THEY VANISH?"],
        "why": [
            "The moving pattern pulls your brain's attention. It starts to suppress the still "
            "yellow dots, even though they never leave the screen. Scientists call this "
            "motion-induced blindness.",
        ],
    },
    "grid": {
        "top": ["COUNT THE BLACK DOTS", "HOW MANY BLACK DOTS?", "FIND THE BLACK DOTS"],
        "sub": ["comment your answer", "look carefully...", "they keep moving..."],
        "after": ["ZERO.", "THERE ARE NONE."],
        "after_sub": ["every single dot is white", "your eyes made them up"],
        "why_title": ["THE SCINTILLATING GRID", "WHY DID YOU SEE THEM?"],
        "why": [
            "Cells in your retina boost edges by dimming what's next to bright areas. In your side "
            "vision the white dots get 'shadowed', so dark dots flicker everywhere you aren't looking.",
        ],
    },
}

TITLES = {
    "afterimage_scene": [
        "Your Brain Will Paint This Black & White Photo 🤯",
        "This Photo Is Black & White... Or Is It? 👀",
        "Stare At The Dot And Watch Your Brain Add Color 🎨",
        "Your Eyes Will Lie To You In 15 Seconds 😳",
        "This {detail} Is Actually Black & White 🤯",
    ],
    "afterimage_flag": [
        "Which Country's Flag Will You See? 🌍",
        "Stare At The Dot And Guess The Flag 🤯",
        "A Hidden Flag Will Appear On A White Screen 👀",
        "Name The Country Before The Reveal 🌍",
    ],
    "spiral": [
        "This Spiral Will Make A Still Photo Move 🌀",
        "Stare At The Spiral, Then Look At The Picture 🤯",
        "Your Brain Can't Stop This Photo From Moving 🌀",
    ],
    "troxler": [
        "The Colors Will Disappear If You Stare 😳",
        "Stare At The Cross And Watch Colors Vanish 🤯",
        "Your Brain Will Delete These Colors 👀",
    ],
    "lilac": [
        "The {color} Dots Will Turn {comp} 🤯",
        "Watch The Dots Disappear (Lilac Chaser) 👀",
        "A Dot That Doesn't Exist Will Appear 😳",
    ],
    "mib": [
        "These Yellow Dots Will Vanish 😳",
        "Stare At The Center And Lose The Yellow Dots 🤯",
        "Your Brain Will Hide These 3 Dots 👀",
    ],
    "grid": [
        "Count The Black Dots (You Can't) ⚫",
        "How Many Black Dots Do You See? 👀",
        "These Black Dots Don't Exist 🤯",
    ],
}

QUESTIONS = ["Did it work for you? 👇", "Did your brain glitch? 👇", "How long did it take? 👇",
             "Comment what you saw 👇", "Tag someone who needs to try this 👇"]

TAGS_BASE = ["opticalillusion", "illusion", "brainglitch", "mindblown", "eyetest", "brain"]
TAGS_KIND = {
    "afterimage_scene": ["afterimage", "colorillusion", "brainteaser", "science"],
    "afterimage_flag": ["guesstheflag", "flagquiz", "geography", "flags"],
    "spiral": ["spiralillusion", "motionillusion", "trippy", "hypnotic"],
    "troxler": ["troxlereffect", "brainteaser", "psychology", "science"],
    "lilac": ["lilacchaser", "colorillusion", "psychology", "science"],
    "mib": ["motioninducedblindness", "brainteaser", "neuroscience", "psychology"],
    "grid": ["scintillatinggrid", "eyetest", "brainteaser", "science"],
}
# Aramada cikmak icin her ture ait anahtar ifade (SEO)
KEYPHRASE = {
    "afterimage_scene": "color afterimage illusion",
    "afterimage_flag": "flag afterimage illusion quiz",
    "spiral": "spiral motion aftereffect illusion",
    "troxler": "Troxler fading illusion",
    "lilac": "lilac chaser illusion",
    "mib": "motion induced blindness illusion",
    "grid": "scintillating grid illusion",
}


def fmt(s, info):
    return s.format(color=info.get("color", ""), comp=info.get("comp", ""),
                    detail=info.get("detail", "").title())


def pick_on_screen(rng, kind, info):
    pool = ON_SCREEN[kind]
    return {k: fmt(rng.choice(v), info) for k, v in pool.items()}


def make_meta(rng, kind, info, why):
    title = fmt(rng.choice(TITLES[kind]), info)
    kp = KEYPHRASE[kind]
    yt_title = title if "illusion" in title.lower() else f"{title} | Optical Illusion"
    if len(yt_title) > 100:
        yt_title = title
    q = rng.choice(QUESTIONS)
    tags = TAGS_BASE[:3] + TAGS_KIND[kind][:3] + [rng.choice(TAGS_BASE[3:])]
    hashtags = " ".join("#" + t for t in tags)
    yt_desc = (f"{title}\n\nOptical illusion: {kp}. {why}\n\n"
               f"A new optical illusion / brain test every day. {q}\n\n{hashtags} #shorts")
    # TikTok en fazla 5 hashtag kabul ediyor (Agustos 2025'ten beri)
    tt_tags = " ".join("#" + t for t in [TAGS_BASE[0], TAGS_KIND[kind][0], TAGS_KIND[kind][1], "brainglitch", "fyp"])
    tiktok = f"{title} {kp.capitalize()}, a quick brain test. {q}\n\n{tt_tags}"
    x_short = " ".join("#" + t for t in [TAGS_BASE[0], TAGS_KIND[kind][0]])
    x_text = f"{title}\n\n{kp.capitalize()}. {q}\n\n{x_short}"
    if len(x_text) > 270:
        x_text = f"{title}\n\n{x_short}"[:270]
    return {
        "kind": kind,
        "title": title[:100],
        "youtube_title": yt_title[:100],
        "youtube_description": yt_desc[:4900],
        "tiktok_caption": tiktok[:2100],
        "x_text": x_text,
        "tags": tags,
        "why": why,
    }
