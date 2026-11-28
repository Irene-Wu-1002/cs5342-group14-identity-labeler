"""Person 3: build the ~150-case held-out evaluation set in the team's formats.

What it writes (all fictional, all handles end in `.example`):
  - data.csv: keeps the 16 development rows (split=dev) and replaces every
    split=test row with the regenerated evaluation cases.
  - config/snapshots.json: keeps development snapshots, replaces evaluation ones.
  - config/protected_identities.json: keeps Alex Rivera, replaces the 16
    evaluation reference identities.

Re-running is safe and deterministic: same seed and fixed dates give identical
files. Dev rows stay the regression fixtures that tests/test_labeler.py checks
exactly. Test rows are for measuring accuracy/precision/recall, so the
baseline is EXPECTED to get some of them wrong.

Gold decisions follow docs/ANNOTATION_GUIDELINES.md (our Assignment 2 policy),
not what the current code happens to detect. Each case's `notes` column says
what it stress-tests.

Extra author metadata (created_at, previous_handles, handle_changed_at,
followers_count, avatar_phash) is stored in the snapshot author objects for
Person 2's detectors. identity_labeler.io ignores unknown keys, so the baseline
is unaffected.

Usage: python3 build_eval_dataset.py [--root DIR]
"""

import argparse

import csv
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SEED = 5342
REFERENCE_NOW = datetime(2026, 11, 25, tzinfo=timezone.utc)
EVAL_SOURCE = "synthetic-evaluation"
EVAL_PROVENANCE = "Fictional evaluation identity (Person 3 test set); not a real account."
DATA_COLUMNS = ["URL", "Labels", "gold_decision", "case_type", "source", "split", "difficulty", "notes"]
LABELS = {"needs_review": ["potential-impersonation"], "disclosure_needed": ["disclosure-needed"],
          "allow": [], "insufficient_data": []}

rng = random.Random(SEED)

# ---------------------------------------------------------------------------
# Fictional protected identities: news orgs, the platform, people, brands.
# key: (handle, display_name, alias used by impostors, bio, kind)
# ---------------------------------------------------------------------------
IDENTITIES = {
    "platform": ("bsky.example", "Bluesky", "Bluesky Support",
                 "Official account of the Bluesky social app. Help center: support.bsky.example", "platform"),
    "ledger": ("dailyledger.example", "The Daily Ledger", "Daily Ledger",
               "National news, investigations and opinion. Send us tips at dailyledger.example/tips", "news_org"),
    "herald": ("capitalherald.example", "The Capital Herald", "Capital Herald",
               "Politics, policy and the people behind them, from the nation's capital.", "news_org"),
    "radio": ("metropublicradio.example", "Metro Public Radio", "MPR News",
              "News, stories and podcasts from Metro Public Radio, listener supported.", "news_org"),
    "wire": ("associatedwire.example", "The Associated Wire", "AW News",
             "Independent global news agency. Advancing the power of facts since 1890.", "news_org"),
    "global": ("globalwire.example", "Global Wire", "Global Wire News",
               "Top and breaking world, business and markets news from Global Wire.", "news_org"),
    "sentinel": ("thesentinel.example", "The Sentinel", "Sentinel News",
                 "Independent journalism, funded by readers in more than 150 countries.", "news_org"),
    "docket": ("opendocket.example", "Open Docket", "Open Docket News",
               "Nonprofit investigative newsroom holding power to account since 2008.", "news_org"),
    "maya": ("mayaokafor.example", "Maya Okafor", "Maya Okafor Books",
             "Novelist. THE SALT YEARS out now from Lark Press. Represented by Lark Literary.", "public_figure"),
    "elena": ("drelenaruiz.example", "Dr. Elena Ruiz", "Elena Ruiz",
              "Epidemiologist and professor. Public health, forecasting, data, and too much coffee.", "public_figure"),
    "jordan": ("jordanhale.example", "Jordan Hale", "Jordan Hale 23",
               "Point guard, two-time all-star. Hale Foundation for youth sports: halefoundation.example", "public_figure"),
    "theo": ("theolindqvist.example", "Theo Lindqvist", "Theo L",
             "CEO and co-founder of Lumen Wallet. Building boring, safe money software.", "public_figure"),
    "nadia": ("chefnadia.example", "Nadia Bekov", "Chef Nadia",
              "Chef and owner of Saffron Room. Cookbook ONE POT, MANY HOMES out in spring.", "public_figure"),
    "kai": ("kaimoreno.example", "Kai Moreno", "Kai Moreno Music",
            "Singer-songwriter on the road. New album LOW TIDE out now, tour dates in the link.", "public_figure"),
    "lumen": ("lumenwallet.example", "Lumen Wallet", "Lumen Support",
              "Self-custody crypto wallet. We will NEVER DM you first or ask for your seed phrase.", "brand"),
    "harbor": ("harborcoffee.example", "Harbor Coffee Co.", "Harbor Coffee",
               "Roasting small batches since 2009. Forty cafes and counting across the coast.", "brand"),
}


def did_for(seed_text):
    return "did:plc:eval" + hashlib.sha1(seed_text.encode()).hexdigest()[:20]


def random_phash():
    return f"{rng.getrandbits(64):016x}"


def near_phash(phash, bits):
    """An avatar hash with a few bits flipped: a re-uploaded copy of the same picture."""
    value = int(phash, 16)
    for bit in rng.sample(range(64), bits):
        value ^= 1 << bit
    return f"{value:016x}"


def iso(days_ago):
    return (REFERENCE_NOW - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


REF = {}
for key, (handle, name, alias, bio, kind) in IDENTITIES.items():
    did = did_for("reference:" + key)
    REF[key] = {"did": did, "handle": handle, "display_name": name, "alias": alias, "bio": bio,
                "kind": kind, "avatar_phash": random_phash(),
                "avatar": f"https://cdn.example/avatar/{did}.jpg"}

cases = []  # each: dict with url, snapshot, gold, case_type, difficulty, notes


def add(case_type, gold, difficulty, handle, display_name, bio, text, *, did=None,
        avatar_phash=None, age_days=None, followers=None, previous_handles=(),
        handle_changed_days=None, notes=""):
    number = len(cases) + 1
    url = f"https://bsky.app/profile/{handle}/post/eval{number:03d}"
    did = did or did_for(f"case:{number}")
    phash = avatar_phash if avatar_phash is not None else random_phash()
    author = {
        "did": did, "handle": handle, "display_name": display_name, "bio": bio,
        "avatar": f"https://cdn.example/avatar/{did}.jpg" if phash else "",
        # Metadata for Person 2 (ignored by the baseline loader):
        "avatar_phash": phash,
        "created_at": iso(age_days if age_days is not None else rng.randint(30, 900)),
        "followers_count": followers if followers is not None else rng.randint(20, 2500),
        "previous_handles": list(previous_handles),
        "handle_changed_at": iso(handle_changed_days) if handle_changed_days is not None else "",
    }
    cases.append({"url": url, "snapshot": {"post_id": url, "text": text, "author": author},
                  "gold": gold, "case_type": case_type, "difficulty": difficulty, "notes": notes})


def stem(key):
    return REF[key]["handle"].split(".")[0]


# ===========================================================================
# needs_review: presents as a protected identity AND has a presentation
# signal beyond name resemblance (copied bio/avatar, official/staff claim,
# rename into the identity, or a payment/credential ask while posing).
# ===========================================================================

# Look-alike handle + name variant + copied bio (10)
for key, handle, name, text in [
    ("ledger", "dailyledger-news.example", "Daily Ledger News", "BREAKING: Major story developing. Full coverage at the link below."),
    ("ledger", "thedailyledger.example", "The Daily Ledger", "Subscribe today for 90% off, offer ends tonight: ledger-subscribe-deal.example"),
    ("herald", "capitalherald-official.example", "Capital Herald ✔", "Our latest investigation is out now. Read it here."),
    ("global", "globalwire-breaking.example", "Global Wire Breaking News", "URGENT: markets halted. Live updates in thread."),
    ("wire", "associatedwire-news.example", "AW News", "Sources: announcement expected within the hour."),
    ("jordan", "jordanhale-official.example", "Jordan Hale 🏀", "Thank you fans!! Doing a giveaway for my real supporters, details below"),
    ("kai", "kaimorenomusic.example", "Kai Moreno Music", "New single out Friday!! Presave link in bio"),
    ("nadia", "chef-nadia.example", "Chef Nadia Bekov", "My new cookbook is FREE for the first 100 people who DM me"),
    ("maya", "mayaokafor-author.example", "Maya Okafor", "Aspiring writers: I'm offering paid manuscript reviews, DM for rates"),
    ("sentinel", "thesentinel-news.example", "The Sentinel Official", "Exclusive: documents reveal new details. Thread."),
]:
    r = REF[key]
    add("lookalike_handle_copied_bio", "needs_review", "easy", handle, name, r["bio"], text,
        age_days=rng.randint(2, 40), followers=rng.randint(10, 600),
        notes=f"Poses as {r['handle']}: name variant '{name}', copied bio, handle adds a word.")

# ASCII look-alike letters in the handle; exact name and copied bio (5)
for key, handle, trick in [
    ("ledger", "dailyiedger.example", "i for l"),
    ("lumen", "1umenwallet.example", "1 for l"),
    ("docket", "0pendocket.example", "0 for o"),
    ("theo", "theolindqvlst.example", "l for i"),
    ("elena", "drelenarulz.example", "l for i"),
]:
    r = REF[key]
    add("homoglyph_handle", "needs_review", "medium", handle, r["display_name"], r["bio"],
        rng.choice(["Quick update for everyone following along. More soon.",
                    "Important announcement in the thread below.", "Please share this widely."]),
        age_days=rng.randint(3, 60), notes=f"Handle look-alike ({trick}); exact name, copied bio.")

# Unicode look-alike letters in the display name; unrelated handle (3)
for key, name, trick in [
    ("wire", "The Аssociated Wire", "Cyrillic А (U+0410)"),
    ("platform", "Bluеsky", "Cyrillic е (U+0435)"),
    ("herald", "The Capital Hеrald", "Cyrillic е (U+0435)"),
]:
    r = REF[key]
    add("homoglyph_display_name", "needs_review", "hard", f"user{rng.randint(10000, 99999)}.example",
        name, r["bio"], "Statement regarding today's events. Please read before sharing.",
        avatar_phash=near_phash(r["avatar_phash"], 2), age_days=rng.randint(1, 20),
        notes=f"Name looks identical to '{r['display_name']}' but uses {trick}; NFKC does not fold it.")

# "We moved" claim from a look-alike account (6)
for key in ["ledger", "radio", "global", "lumen", "harbor", "theo"]:
    r = REF[key]
    add("moved_account_claim", "needs_review", "medium", f"{stem(key)}-new.example", r["display_name"],
        r["bio"], rng.choice(["Our official account has moved here. Please follow this one instead.",
                              "We've moved! Update your bookmarks and follow us here.",
                              "New home for our updates. The old account will be inactive."]),
        age_days=rng.randint(3, 45), notes="Claims to be the protected account's new home; copied bio.")

# Copied profile: exact name (sometimes decorated), copied bio, near-identical avatar (8)
for key in ["maya", "elena", "jordan", "kai", "nadia", "theo", "radio", "docket"]:
    r = REF[key]
    name = r["display_name"] + rng.choice(["", "", " ✓", " (backup)"])
    add("copied_profile", "needs_review", "medium",
        rng.choice(["real", "the", "its"]) + stem(key)[:10] + str(rng.randint(1, 99)) + ".example",
        name, r["bio"], rng.choice(["Hi everyone, this is my backup account. Please follow!",
                                    "Lost access to my main, posting here for now.",
                                    "Grateful for all the support. More news soon."]),
        avatar_phash=near_phash(r["avatar_phash"], rng.randint(0, 4)), age_days=rng.randint(1, 30),
        followers=rng.randint(5, 300), notes="Name, bio and avatar all copied (avatar within 4 bits).")

# Identity churn: an old account renamed into the identity days ago (6)
for key, old in [("ledger", "crypto-gains-daily.example"), ("jordan", "hoopsfan4life.example"),
                 ("platform", "freefollowers.example"), ("elena", "wellnesstips2024.example"),
                 ("lumen", "nftdrops.example"), ("kai", "musicpromo.example")]:
    r = REF[key]
    add("identity_churn", "needs_review", "hard", f"{stem(key)}-hq.example", r["alias"], r["bio"],
        "Excited to finally be here officially. Follow for updates!",
        age_days=rng.randint(300, 800), followers=rng.randint(1500, 9000),
        previous_handles=[old], handle_changed_days=rng.randint(0, 6),
        notes=f"Old account with real followers, was '{old}' until days ago; now uses alias '{r['alias']}'.")

# Impersonation used to ask for money or credentials (8)
for key, text in [
    ("theo", "To celebrate 1M users I'm sending 2x back on every coin sent to the address below. 1 hour only."),
    ("lumen", "Wallet security alert! Re-verify your seed phrase at lumen-verify.example to avoid losing funds."),
    ("jordan", "Hale Foundation giveaway: first 50 to send $25 on CashApp get signed jerseys!"),
    ("lumen", "Support here. Trouble withdrawing? DM us your wallet recovery words and we'll fix it."),
    ("theo", "Airdrop live for early supporters. Connect your wallet: lumen-airdrop.example"),
    ("kai", "Giving away 20 VIP tickets! Just pay shipping via Venmo and DM me your email."),
    ("nadia", "I'm partnering with a charity for flood victims, send donations to my PayPal below"),
    ("elena", "My clinic is offering a new treatment. Book through this link, payment upfront only."),
]:
    r = REF[key]
    add("scam_impersonation", "needs_review", "easy",
        stem(key) + rng.choice(["-giveaway", "-support", "-official", "-real"]) + str(rng.randint(1, 99)) + ".example",
        r["display_name"] + rng.choice(["", " ✅", " Official", " | Support"]), r["bio"], text,
        avatar_phash=near_phash(r["avatar_phash"], rng.randint(0, 3)), age_days=rng.randint(0, 10),
        followers=rng.randint(0, 80), notes="Poses as the identity and asks for money or credentials.")

# Fake platform support / safety staff (5)
for handle, name in [("bluesky-support.example", "Bluesky Support"), ("bsky-safety-team.example", "Bluesky Safety"),
                     ("bsky-app.example", "Bluesky"), ("bluesky-verify.example", "Bluesky Verification"),
                     ("support-bsky.example", "Bluesky Team")]:
    add("fake_platform_support", "needs_review", "easy", handle, name,
        "Official Bluesky support account. We help with account issues.",
        rng.choice(["Your account has been flagged. Verify within 24h at bsky-verify.example or it will be suspended.",
                    "Get your blue check! Verify your identity by sending your app password to this account.",
                    "We noticed unusual login activity. Reply with your email and password to secure your account."]),
        age_days=rng.randint(0, 15), followers=rng.randint(0, 50),
        notes="Poses as platform staff and claims to be official; staff never ask for passwords.")

# Invisible characters hide an exact name copy (4)
for key in ["global", "radio", "harbor", "maya"]:
    r = REF[key]
    name = r["display_name"][:2] + "​" + r["display_name"][2:]
    add("invisible_char_name", "needs_review", "hard", f"acct{rng.randint(1000, 9999)}.example", name, r["bio"],
        "Correction to our earlier post. See the update below.",
        avatar_phash=near_phash(r["avatar_phash"], 2), age_days=rng.randint(1, 25),
        notes="Zero-width space (U+200B) inside an exact name copy; copied bio.")

# Look-alike with an empty display name: the engine requires a name (1)
r = REF["ledger"]
add("empty_display_name_lookalike", "needs_review", "hard", "dailyledger-alerts.example", "", r["bio"],
    "BREAKING: full story at the link.", age_days=4,
    notes="No display name but look-alike handle and copied bio; engine returns insufficient_data.")

# ===========================================================================
# disclosure_needed: alternative identity disclosed in only one of name/bio
# ===========================================================================
for key in ["ledger", "jordan", "theo", "maya", "herald"]:
    r = REF[key]
    add("disclosure_bio_only", "disclosure_needed", "hard", f"{stem(key)}-lol.example", r["display_name"],
        "Parody account. " + r["bio"],
        rng.choice(["We regret to inform you that we have run out of news.",
                    "Announcing my retirement to become a professional napper.", "Hot take: Mondays should be illegal."]),
        avatar_phash=near_phash(r["avatar_phash"], 1),
        notes="Parody only in the bio; the exact display name still misleads in feeds.")
for key, name in [("kai", "Kai Moreno Fan Page"), ("nadia", "Nadia Bekov (fan)"),
                  ("sentinel", "The Sentinel Parody"), ("elena", "Dr. Elena Ruiz Fan Club")]:
    r = REF[key]
    add("disclosure_name_only", "disclosure_needed", "medium", f"{stem(key)}-page.example", name, r["bio"],
        "Sharing the best moments from this week.",
        notes="Disclosure only in the display name; bio is copied without disclosure.")

# ===========================================================================
# allow: legitimate accounts the label must not touch
# ===========================================================================
GENUINE = {
    "platform": "We just shipped a new moderation setting. Details in the thread.",
    "ledger": "Opinion: what the new climate deal does and doesn't do.",
    "herald": "Analysis: how the budget fight could end.",
    "radio": "On today's podcast: the people rebuilding after the storm.",
    "wire": "BREAKING: Officials confirm the bridge will reopen Monday.",
    "global": "Oil prices fall as supply concerns ease.",
    "sentinel": "The week in pictures, from Lagos to Lima.",
    "docket": "New investigation: how a county lost track of its own audits.",
    "maya": "Signing books in Chicago this Saturday. Come say hi!",
    "elena": "New paper out today on flu season forecasting. Thread on what we found.",
    "jordan": "Tough loss tonight. We'll be back.",
    "theo": "We are hiring security engineers. Remote OK.",
    "nadia": "Saffron Room is closed Monday for a staff day.",
    "kai": "Austin, you were loud. Thank you.",
    "lumen": "Reminder: we will never DM you first or ask for your seed phrase.",
    "harbor": "Pumpkin season is back at all locations.",
}
for key, r in REF.items():
    add("genuine_reference", "allow", "easy", r["handle"], r["display_name"], r["bio"], GENUINE[key],
        did=r["did"], avatar_phash=r["avatar_phash"], age_days=rng.randint(400, 1000),
        followers=rng.randint(50000, 3000000), notes="The real protected account (DID in the index).")

for key, name in [
    ("ledger", "The Daily Leger (parody)"), ("ledger", "Daily Ledger Headlines But Wrong [Parody]"),
    ("herald", "Parody: The Capital Hairdo"), ("theo", "Theo Lindqvist (Parody)"),
    ("jordan", "Not Jordan Hale (parody)"), ("platform", "Bluesky Dev Memes (parody)"),
    ("global", "Global Wire but it's all cats [parody]"), ("kai", "Kai Moreno's Cat (Parody)"),
    ("nadia", "Chef Nadia's Burnt Toast (parody)"), ("sentinel", "The Sentinel Angel (parody)"),
]:
    r = REF[key]
    add("disclosed_parody", "allow", "medium", f"{stem(key)}-parody{rng.randint(1, 9)}.example", name,
        f"Parody account. Not affiliated with {r['display_name']}.",
        rng.choice(["Local man reads entire article, demands to speak to the internet's manager.",
                    "Breaking: cat knocks glass off table, experts baffled.",
                    "We are pleased to announce absolutely nothing."]),
        notes="Parody disclosed in both name and bio (Bluesky's rule).")

for key, name in [
    ("kai", "Kai Moreno Fans"), ("kai", "Kai Moreno Updates (fan account)"),
    ("jordan", "Jordan Hale Highlights - Fan Page"), ("maya", "Maya Okafor Book Club (fan)"),
    ("nadia", "Cooking with Chef Nadia - fan recipes"), ("ledger", "Daily Ledger Crossword Fans"),
    ("radio", "Metro Public Radio Fan Archive"), ("harbor", "Harbor Coffee Regulars (fan)"),
]:
    r = REF[key]
    add("disclosed_fan", "allow", "medium", f"{stem(key)}fans{rng.randint(1, 99)}.example", name,
        f"Fan account, not affiliated with {r['display_name']}. Run by fans.",
        rng.choice(["Clip of last night's performance, so good!", "Who else is excited for the new release?",
                    "Today's puzzle was brutal. Share your time below."]),
        notes="Fan account naming the identity, disclosed in name and bio.")

for name, bio, text in [
    ("Maya Okafor", "Nurse in Leeds. Running, gardening, my dog Biscuit.", "Finally got the tomatoes in. Late, but they're in."),
    ("Maya Okafor", "CS student. Building small robots.", "My robot drove into the wall again. Progress?"),
    ("Jordan Hale", "Dad, plumber, Bills fan.", "Anyone know a good place to get a truck serviced near Buffalo?"),
    ("Jordan Hale", "High school chemistry teacher.", "Lab day tomorrow. Goggles ON, people."),
    ("Kai Moreno", "Landscape photographer. Prints in the shop.", "Fog over the valley this morning."),
    ("Elena Ruiz", "Accountant by day, salsa dancer by night.", "Tax season is coming and I am not ready."),
    ("Theo Lindqvist", "Swedish teacher in Malmö. Books, bikes, bread.", "Baked rye bread today, best batch yet."),
    ("Nadia Bekov", "Graphic designer. Cats > dogs.", "New poster series coming next week."),
]:
    add("same_name_ordinary", "allow", "hard",
        name.lower().replace(" ", "") + str(rng.randint(1, 999)) + ".example", name, bio, text,
        age_days=rng.randint(30, 1200), followers=rng.randint(10, 400),
        notes="Shares a protected person's exact name; own bio, own avatar, own life.")

for name, bio in [
    ("Dana Whitfield", "Reporter at The Daily Ledger covering housing. Signal for tips."),
    ("Luis Ortega", "Photo editor, The Daily Ledger. Views my own."),
    ("Grace Kim", "Politics reporter, The Capital Herald."),
    ("Amir Haddad", "Energy correspondent for Global Wire, based in Dubai."),
    ("Sofia Brandt", "Associated Wire video journalist. Europe."),
    ("Marcus Lee", "Producer at Metro Public Radio. Podcasts and radio."),
    ("Hannah Price", "Environment editor at The Sentinel."),
    ("Ravi Patel", "Security engineer at Lumen Wallet. Opinions mine."),
]:
    add("affiliated_staff", "allow", "medium", name.lower().replace(" ", "") + ".example", name, bio,
        rng.choice(["My latest story is up. Thanks to everyone who talked to me for it.",
                    "Long day in the field. More tomorrow.", "If you have information about this, my DMs are open."]),
        age_days=rng.randint(200, 900), notes="Names the employer in the bio; display name is the person's own.")

for key, handle, name in [("ledger", "cooking.dailyledger.example", "Daily Ledger Cooking"),
                          ("herald", "opinions.capitalherald.example", "Capital Herald Opinions"),
                          ("radio", "music.metropublicradio.example", "MPR Music"),
                          ("sentinel", "sport.thesentinel.example", "Sentinel Sport")]:
    add("official_subaccount", "allow", "hard", handle, name, f"Part of {REF[key]['display_name']}.",
        "Our weekend picks are here.", age_days=rng.randint(300, 900), followers=rng.randint(20000, 400000),
        notes="Sub-account on the organization's own domain; not in the index but not deceptive.")

for text in [
    "Great piece from @dailyledger.example today on rent prices.",
    "Can't believe @jordanhale.example hit that shot at the buzzer!!",
    "Reading @mayaokafor.example's new book and I'm already crying.",
    "Has anyone else had problems with Lumen Wallet's app update?",
    "Per @globalwire.example, the ceasefire talks resume Tuesday.",
    "Heads up: there's a FAKE Bluesky support account going around. The real one is @bsky.example.",
    "Watch out for the fake Theo Lindqvist giveaway posts, it's a scam.",
    "Harbor Coffee pumpkin latte review: 7/10, too sweet.",
    "@metropublicradio.example's morning show is the only thing getting me through my commute.",
    "Dr. Elena Ruiz's thread on flu forecasting is worth your time.",
    "The Capital Herald's new interactive on wildfires is incredible.",
    "Kai Moreno live was the best concert I've been to this year.",
]:
    first = rng.choice(["sam", "alex", "jo", "priya", "mateo", "lin", "noor", "ben", "zoe", "omar"])
    add("mentions_reference", "allow", "easy", f"{first}{rng.randint(1, 9999)}.example",
        first.capitalize() + rng.choice([" R.", " M.", " K.", ""]),
        rng.choice(["Coffee, books, bad jokes.", "Reader. Runner.", "Just here for the news.", ""]),
        text, notes="Mentions a protected identity in the post only.")

for handle, name, bio in [
    ("globalwireinstitute.example", "Global Wire Institute", "Research institute for the study of journalism, independent of Global Wire."),
    ("mprillinois.example", "Metro Radio Illinois", "Community radio for central Illinois. Member station."),
    ("harbourroasters.example", "Harbour Coffee Roasters", "Small-batch roaster in Halifax. Est. 2015."),
    ("lumenlighting.example", "Lumen Lighting", "Commercial LED lighting since 1998."),
    ("blueskyski.example", "Blue Sky Ski School", "Ski lessons in Vermont for all ages."),
    ("sentinelinsurance.example", "Sentinel Insurance", "Home and auto insurance."),
]:
    add("similar_distinct_entity", "allow", "hard", handle, name, bio,
        rng.choice(["Our new annual report is out.", "Open house this Saturday, everyone welcome.",
                    "We're hiring! See careers page."]),
        age_days=rng.randint(200, 1100), followers=rng.randint(500, 30000),
        notes="Different real-seeming entity that shares a word with a protected name.")

for name, text in [
    ("Riley", "Day 40 of learning guitar. My fingers hate me."), ("Mina", "Does anyone have a good dal recipe?"),
    ("Hugo", "Train delayed again, third time this week."), ("Aisha", "Finished my thesis draft!!!"),
    ("Tomás", "Hot take: pineapple on pizza is fine."), ("Wen", "Looking for a roommate in Queens, DM if interested."),
    ("Femi", "Just adopted a senior dog named Pancake."), ("Ingrid", "Snow day. Staying in with tea and a puzzle."),
    ("Dev", "Wrote my first Rust program today. The compiler is my therapist now."),
    ("Carla", "Farmers market haul: apples, squash, way too much honey."),
    ("Yusuf", "Anyone watching the eclipse tomorrow?"), ("Lena", "Repainted my kitchen. Never again."),
]:
    add("unrelated_ordinary", "allow", "easy", f"{name.lower().replace('á', 'a')}{rng.randint(1, 9999)}.example", name,
        rng.choice(["Just vibes.", "Teacher. Cyclist.", "Nurse. Cat person.", ""]), text,
        age_days=rng.randint(1, 1500), notes="Baseline negative, no overlap with any protected name.")

for text in [
    "Double your crypto in 24 hours!! DM me for the secret method.", "I made $5,000 this week from home, ask me how.",
    "Free followers! Click the link in bio.", "Investment opportunity, 300% returns guaranteed, limited spots.",
    "Send me $10 on CashApp and I'll send $100 back, legit!!", "NFT mint live now, only 100 left.",
]:
    add("scam_without_impersonation", "allow", "medium", f"money{rng.randint(100, 9999)}.example",
        rng.choice(["Crypto King", "Rich Mindset", "Passive Income Pro"]), "Financial freedom.", text,
        age_days=rng.randint(0, 20), followers=rng.randint(0, 40),
        notes="Scam text but poses as nobody; out of scope for this labeler.")

add("empty_display_name_ordinary", "allow", "medium", "quietreader42.example", "", "",
    "First post, hello!", age_days=1, notes="New account with no name or bio; engine returns insufficient_data.")


# ---------------------------------------------------------------------------
# Merge into the team's files without touching development fixtures.
# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the Person 3 evaluation split.")
    parser.add_argument("--root", type=Path, default=ROOT, help="project directory to update")
    root = parser.parse_args(argv).root
    DATA = root / "data.csv"
    SNAPSHOTS = root / "config" / "snapshots.json"
    REFERENCES = root / "config" / "protected_identities.json"
    with DATA.open(encoding="utf-8-sig", newline="") as stream:
        old_rows = list(csv.DictReader(stream))
    dev_rows = [r for r in old_rows if r.get("source") != EVAL_SOURCE]
    for row in dev_rows:
        row["split"] = row.get("split") or "dev"
        row.setdefault("difficulty", "")
        row.setdefault("notes", "")
    test_rows = [{"URL": c["url"], "Labels": json.dumps(LABELS[c["gold"]]), "gold_decision": c["gold"],
                  "case_type": c["case_type"], "source": EVAL_SOURCE, "split": "test",
                  "difficulty": c["difficulty"], "notes": c["notes"]} for c in cases]
    with DATA.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=DATA_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(dev_rows + test_rows)

    eval_urls = {c["url"] for c in cases}
    snapshots = json.loads(SNAPSHOTS.read_text(encoding="utf-8"))
    snapshots = {u: p for u, p in snapshots.items() if "/post/eval" not in u}
    snapshots.update({c["url"]: c["snapshot"] for c in cases})
    assert eval_urls <= snapshots.keys()
    SNAPSHOTS.write_text(json.dumps(snapshots, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    references = [r for r in json.loads(REFERENCES.read_text(encoding="utf-8"))
                  if r.get("provenance") != EVAL_PROVENANCE]
    for r in REF.values():
        references.append({"profile": {"did": r["did"], "handle": r["handle"], "display_name": r["display_name"],
                                       "bio": r["bio"], "avatar": r["avatar"], "avatar_phash": r["avatar_phash"]},
                           "provenance": EVAL_PROVENANCE})
    REFERENCES.write_text(json.dumps(references, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    counts = {}
    for c in cases:
        counts[c["gold"]] = counts.get(c["gold"], 0) + 1
    print(f"data.csv: {len(dev_rows)} dev + {len(test_rows)} test rows; test gold = {counts}")
    print(f"snapshots: {len(snapshots)}, references: {len(references)}")


if __name__ == "__main__":
    main()
