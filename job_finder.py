"""Job finder v1: finds junior software jobs that fit your profile.

See only NEW jobs:   python job_finder.py
See every job again: python job_finder.py --all
Test phone alerts:   python job_finder.py --test
Edit profile.json (about you) and companies.json (where to look), not this file.
"""

import html                          # turns codes like &amp; back into normal characters
import json                          # reads JSON files and JSON from websites
import os                            # reads the secret channel name when running on GitHub
import re                            # finds patterns in text, like "3+ years"
import sys                           # reads "--all" and adjusts how text prints
import urllib.request                # downloads web pages (built into Python)
from concurrent.futures import ThreadPoolExecutor  # lets us check many companies at once
from datetime import date            # today's date
from pathlib import Path             # finds files next to this script

HERE = Path(__file__).parent         # the folder this script lives in

# Every skill the tool can recognize, and how it may be spelled in a posting.
# To teach it a new skill, add a line here. Upper/lower case matters on purpose:
# it keeps "react quickly" from counting as the React library.
SKILL_SPELLINGS = {
    "Python": ["Python"], "Java": ["Java"], "JavaScript": ["JavaScript", "Javascript", "JS"],
    "TypeScript": ["TypeScript", "Typescript"], "SQL": ["SQL"], "HTML": ["HTML", "HTML5"],
    "CSS": ["CSS", "CSS3"], "C++": ["C++"], "C#": ["C#"], ".NET": [".NET"], "Golang": ["Golang"],
    "Ruby": ["Ruby"], "Rust": ["Rust"], "Scala": ["Scala"], "Kotlin": ["Kotlin"],
    "React": ["React", "React.js", "ReactJS"], "Angular": ["Angular"], "Vue": ["Vue", "Vue.js"],
    "Svelte": ["Svelte"], "Node.js": ["Node.js", "NodeJS", "Node"], "Express": ["Express.js", "Express"],
    "Django": ["Django"], "Flask": ["Flask"], "Spring": ["Spring Boot", "Spring Framework", "Spring MVC", "Java Spring"],
    "REST": ["REST", "RESTful"], "GraphQL": ["GraphQL"], "PostgreSQL": ["PostgreSQL", "Postgres"],
    "MySQL": ["MySQL"], "MongoDB": ["MongoDB"], "Redis": ["Redis"], "Kafka": ["Kafka"],
    "Pandas": ["Pandas", "pandas"], "NumPy": ["NumPy", "numpy"], "Spark": ["Spark"],
    "Airflow": ["Airflow"], "Snowflake": ["Snowflake"], "Git": ["Git", "GitHub", "GitLab"],
    "Docker": ["Docker"], "Kubernetes": ["Kubernetes"], "Terraform": ["Terraform"],
    "AWS": ["AWS"], "Azure": ["Azure"], "GCP": ["GCP", "Google Cloud"], "Linux": ["Linux"],
}

NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}

# Matches "3 years", "3+ years", "3-5 years", "three years". Group 1 is the first number.
YEARS = re.compile(r"\b(\d{1,2}|" + "|".join(NUMBER_WORDS) + r")\s*\+?\s*"
                   r"(?:(?:-|–|—|to)\s*\w+\s*\+?\s*)?(?:years?|yrs?)\b", re.I)

# Phrases that mean the job is only for people still in school.
STUDENTS_ONLY = re.compile(r"penultimate year|currently (enrolled|pursuing)|graduating (between|in)|"
                           r"expected graduation|rising (junior|senior)", re.I)

# Titles that are aimed at beginners. These go to the top of the list.
JUNIOR_TITLE = re.compile(r"\b(junior|jr|associate|entry.level|new grad|graduate|early career)\b|"
                          r"\bengineer (i|1)\b", re.I)

# Phrases inside a posting that mean beginners are welcome.
BEGINNER_TEXT = re.compile(r"early.career|entry.level|(recent|new) (college |university )?grad|coursework|"
                           r"bootcamp|internship experience|personal projects", re.I)

# Phrases inside a posting that mean they really want someone experienced.
SENIOR_TEXT = re.compile(r"experience leading|technical direction|mentor(ing)? (other |junior |fellow )?engineers|"
                         r"deep expertise|extensive experience|proven track record", re.I)

# Words that mean "optional" rather than "required".
OPTIONAL = re.compile(r"\b(preferred|nice to have|nice-to-have|bonus points|a plus|is a bonus)\b", re.I)


# ---------- STEP 1: GET THE JOBS ----------

def download_json(url):
    """Download a web address and turn the JSON into Python data."""
    request = urllib.request.Request(url, headers={"User-Agent": "job-finder/1.0"})  # say who we are
    with urllib.request.urlopen(request, timeout=30) as response:                    # open the page
        return json.load(response)                                                   # JSON -> Python


def html_to_text(raw):
    """Turn a posting's HTML into plain text, keeping one bullet per line."""
    text = html.unescape(raw or "")                               # &lt;p&gt; becomes <p>
    text = re.sub(r"<br\s*/?>|</(p|li|h\d|div|ul|ol)>", "\n", text)  # ends of blocks become new lines
    text = re.sub(r"<[^>]+>", "", text)                           # delete every other HTML tag
    text = html.unescape(text).replace("\xa0", " ")               # clean up leftover codes and spaces
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())  # drop blank lines


def get_greenhouse_jobs(company):
    """Get all jobs for a company that uses Greenhouse."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs?content=true"
    jobs = []                                                     # start with an empty list
    for item in download_json(url)["jobs"]:                       # go through each posting
        jobs.append({                                             # save it in OUR format
            "company": company,
            "title": item["title"].strip(),
            "location": ((item.get("location") or {}).get("name") or "").strip(),
            "link": item["absolute_url"],
            "text": html_to_text(item.get("content")),
        })
    return jobs


def get_lever_jobs(company):
    """Get all jobs for a company that uses Lever."""
    url = f"https://api.lever.co/v0/postings/{company}?mode=json"
    jobs = []
    for item in download_json(url):
        info = item.get("categories") or {}                       # location lives in here
        places = info.get("allLocations") or [info.get("location") or ""]
        if item.get("workplaceType") == "remote":                 # Lever marks remote separately
            places = places + [f"Remote {item.get('country') or ''}"]
        parts = [item.get("descriptionPlain") or ""]              # the main description
        for section in item.get("lists") or []:                   # then each bullet section
            parts += [section.get("text") or "", html_to_text(section.get("content"))]
        parts.append(item.get("additionalPlain") or "")           # then the closing text
        jobs.append({
            "company": company,
            "title": item["text"].strip(),
            "location": "; ".join(places),
            "link": item["hostedUrl"],
            "text": "\n".join(parts),
        })
    return jobs


def get_ashby_jobs(company):
    """Get all jobs for a company that uses Ashby."""
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company}"
    jobs = []
    for item in download_json(url)["jobs"]:
        if item.get("isListed") is False:                         # skip hidden postings
            continue
        places = [item.get("location") or ""]                     # the main location
        places += [p.get("location") or "" for p in item.get("secondaryLocations") or []]  # and any others
        kind = item.get("workplaceType")                          # Remote, Hybrid or OnSite
        if kind == "Remote" or (not kind and item.get("isRemote")):
            country = ((item.get("address") or {}).get("postalAddress") or {}).get("addressCountry")
            places.append(f"Remote {country or places[0]}")       # say which country it's remote in
        jobs.append({
            "company": company,
            "title": item["title"].strip(),
            "location": "; ".join(p for p in places if p),
            "link": item["jobUrl"],
            "text": item.get("descriptionPlain") or html_to_text(item.get("descriptionHtml")),
        })
    return jobs


# Which function to use for each hiring system named in companies.json.
SYSTEMS = {"greenhouse": get_greenhouse_jobs, "lever": get_lever_jobs, "ashby": get_ashby_jobs}


# ---------- STEP 2: CHECK EACH JOB ----------

def has_word(word, text):
    """True if the whole word is in the text, so 'Java' does not match 'JavaScript'."""
    return re.search(r"(?<![A-Za-z0-9])" + re.escape(word) + r"(?![A-Za-z0-9+#])", text) is not None


def title_fits(title, profile):
    """True if the title is a kind of job you want and not too senior."""
    title = title.lower().replace("-", " ").replace("+", " ")                       # "Full-Stack" -> "full stack"
    wanted = any(has_word(t, title) for t in profile["titles_wanted"])
    skip = any(has_word(t, title) for t in profile["titles_to_skip"])
    return wanted and not skip


def location_fits(location, profile):
    """True if the job is in one of your cities, or remote in the US."""
    if any(city.lower() in location.lower() for city in profile["cities"]):
        return True
    if not profile["remote_us_ok"]:
        return False
    for place in location.split(";"):                             # check each listed place by itself
        if "remote" in place.lower():
            rest = re.sub(r"remote|[^A-Za-z ]", " ", place, flags=re.I).strip()  # what else does it say?
            if not rest or re.search(r"\b(US|USA|United States|Illinois)\b", rest):
                return True                                       # just "Remote", or remote in the US
    return False                                                  # e.g. "Remote Poland"


def split_required_and_optional(text):
    """Sort the posting's sentences into must-have text and nice-to-have text."""
    required, optional = [], []
    in_optional_section = False                                   # are we under a "Preferred" heading?
    for line in re.split(r"\n|(?<=[.;!?])\s+", text):              # one bullet or sentence at a time
        line = line.strip()
        is_heading = len(line) < 60 and (line.endswith(":") or not re.search(r"[.,;]|\d", line)) \
            and re.search(r"qualif|require|prefer|nice|bonus|skills|you.ll|you will|benefit|about|respons|offer",
                          line, re.I)
        if is_heading:
            in_optional_section = bool(re.search(r"prefer|nice|bonus", line, re.I))
        if in_optional_section or OPTIONAL.search(line):
            optional.append(line)
        else:
            required.append(line)
    return "\n".join(required), "\n".join(optional)


def years_required(required_text):
    """Return the most experience the job demands, or None if it doesn't say."""
    found = []
    for line in required_text.splitlines():
        if re.search(r"founded|\bago\b|years old|history|anniversary|for (over|more than|nearly)", line, re.I):
            continue                                              # skip the company talking about itself
        for match in YEARS.finditer(line):
            word = match.group(1).lower()
            number = int(word) if word.isdigit() else NUMBER_WORDS[word]  # "3" or "three" -> 3
            if number <= 15:                                      # bigger is usually the company bragging
                found.append(number)                              # "3-5 years" counts as 3
    return max(found) if found else None


def find_skills(text):
    """List every skill we recognize in the text."""
    return [skill for skill, spellings in SKILL_SPELLINGS.items()
            if any(has_word(s, text) for s in spellings)]
    
def find_pay(text):
    """Find the pay in a posting, like '$85,000 - $100,000'."""
    for line in text.splitlines():                                # one line at a time
        if not re.search(r"\b(pay|salary|compensation|USD)\b", line, re.I):
            continue                                              # no pay words, so skip this line
        amounts = re.findall(r"\$?(\d{2,3},\d{3})", line)         # the $ is optional now
        real_pay = []
        for amount in amounts:
            number = int(amount.replace("$", "").replace(",", ""))
            if number >= 30000:
                real_pay.append("$" + amount)
        amounts = real_pay
        if amounts == []:
            continue
        if len(amounts) == 1:
            return amounts[0]
        else: 
            return " - ".join(amounts[:2])
    return None

def students_only(text):
    """True if the job is only for people still in school."""
    for line in re.split(r"\n|(?<=[.;!?])\s+", text):
        if STUDENTS_ONLY.search(line) and not re.search(r"recent|completed|graduated|or have", line, re.I):
            return True                                           # "recent grads welcome" doesn't count
    return False


def check_job(job, profile):
    """Compare one job to your profile. Adds the results to the job."""
    required_text, optional_text = split_required_and_optional(job["text"])
    job["years"] = years_required(required_text)
    job["pay"] = find_pay(job["text"])

    # Dealbreakers: any of these and the job is out.
    job["skip_reason"] = None
    if job["years"] is not None and job["years"] > profile["max_years_required"]:
        job["skip_reason"] = f"wants {job['years']}+ years"
    elif re.search(r"security clearance", required_text, re.I):
        job["skip_reason"] = "mentions a security clearance"
    elif students_only(job["text"]):
        job["skip_reason"] = "looks like it's only for current students"

    # Skill match: must-have skills are worth 2 points, nice-to-haves are worth 1.
    must = find_skills(required_text)
    nice = [s for s in find_skills(optional_text) if s not in must]
    mine = profile["skills"]
    job["have"] = [s for s in must + nice if s in mine]
    job["missing"] = [s for s in must if s not in mine] + [f"{s} (nice to have)" for s in nice if s not in mine]
    possible = 2 * len(must) + len(nice)                          # the most points you could get
    earned = 2 * sum(s in mine for s in must) + sum(s in mine for s in nice)
    job["score"] = round(100 * earned / possible) if possible else None  # None = no skills listed
    title_is_junior = JUNIOR_TITLE.search(job["title"]) is not None  # is the title aimed at beginners?
    job["senior"] = not title_is_junior and SENIOR_TEXT.search(job["text"]) is not None
    job["junior"] = title_is_junior or (not job["senior"] and BEGINNER_TEXT.search(job["text"]) is not None)
    job["local"] = any(c.lower() in job["location"].lower() for c in profile["cities"])  # near you?
    if job["score"] == 0 and not job["skip_reason"]:
        job["skip_reason"] = "none of your skills match"
    return job


# ---------- STEP 3: REMEMBER WHAT YOU'VE SEEN ----------

def load_seen():
    """Get the jobs we've already shown you, saved as {link: date first shown}."""
    file = HERE / "seen_jobs.json"
    if not file.exists():                                         # first run, so nothing seen yet
        return {}
    return json.loads(file.read_text(encoding="utf-8"))


def save_seen(seen):
    """Save the list of jobs we've shown you."""
    temp = HERE / "seen_jobs.tmp"                                 # write to a spare file first...
    temp.write_text(json.dumps(seen, indent=2), encoding="utf-8")
    temp.replace(HERE / "seen_jobs.json")                         # ...then swap it in, so it can't end up half-written


# ---------- STEP 4: SEND PHONE ALERTS ----------

def get_channel():
    """Get your private ntfy channel name (blank = alerts off)."""
    if os.environ.get("NTFY_CHANNEL"):                            # on GitHub, it comes from a secret
        return os.environ["NTFY_CHANNEL"].strip()
    file = HERE / "settings.json"
    if not file.exists():
        return ""
    return json.loads(file.read_text(encoding="utf-8")).get("ntfy_channel", "")


def send_alert(channel, title, message, link=None):
    """Send one notification to your phone through ntfy."""
    alert = {"topic": channel, "title": title, "message": message}
    if link:
        alert["click"] = link                                     # tapping the alert opens this link
    request = urllib.request.Request("https://ntfy.sh", data=json.dumps(alert).encode("utf-8"),
                                     headers={"User-Agent": "job-finder/1.0"})
    urllib.request.urlopen(request, timeout=30).close()           # send it


def alert_new_jobs(channel, jobs):
    """Send an alert for each of the top 3 jobs, then one that counts the rest."""
    for job in jobs[:3]:                                          # the list is already sorted best first
        send_alert(channel, f"{job['title']} at {job['company']}",
                   f"{job['location']}\n{label(job['score'])}\nPay: {job['pay'] or 'not stated'}", job["link"])
    if len(jobs) > 3:
        send_alert(channel, f"{len(jobs) - 3} more new jobs", "Run the job finder to see them all.")

# ---------- STEP 5: SHOW THE RESULTS ----------

def label(score):
    """Turn a number into a plain-English label."""
    if score is None:
        return "CAN'T TELL (no skills listed)"
    if score >= 70:
        return f"STRONG ({score}%)"
    if score >= 40:
        return f"GOOD ({score}%)"
    return f"STRETCH ({score}%)"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")    # stops odd characters crashing Windows
    channel = get_channel()
    if "--test" in sys.argv:                                      # just send a test alert, then stop
        if not channel:
            print("Add your ntfy_channel to settings.json first.")
            return
        send_alert(channel, "Job finder is connected", "You'll get new jobs here.")
        print("Test alert sent. Check your phone.")
        return

    show_all = "--all" in sys.argv                                # did you type --all?
    seen = load_seen()                                            # jobs from earlier runs
    profile = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
    companies = json.loads((HERE / "companies.json").read_text(encoding="utf-8"))
    sources = [(system, name) for system, names in companies.items() for name in names]

    def try_company(source):                                      # check one company
        system, name = source
        try:
            return name, SYSTEMS[system](name), None              # it worked
        except Exception as error:                                # one broken site shouldn't stop the rest
            return name, [], error

    all_jobs = []
    print(f"Checking {len(sources)} companies...")
    with ThreadPoolExecutor(max_workers=8) as pool:               # 8 at a time, so it's quick
        for name, jobs, error in pool.map(try_company, sources):
            all_jobs += jobs
            if error:
                print(f"Could not check {name}: {error}")
    print(f"Read {len(all_jobs)} job postings.")
    if not all_jobs:                                              # every site failed, so something is wrong
        print("Couldn't read any jobs. Check your internet connection.")
        sys.exit(1)                                               # tells GitHub the run failed

    # Some companies post the same job several times, so keep one of each.
    all_jobs = list({(j["company"], j["title"], j["location"]): j for j in all_jobs}.values())

    # Keep the right titles and places, then read each posting closely.
    possible = [check_job(j, profile) for j in all_jobs
                if title_fits(j["title"], profile) and location_fits(j["location"], profile)]
    matches = [j for j in possible if not j["skip_reason"]]
    skipped = [j for j in possible if j["skip_reason"]]
    # Hide jobs you've already been shown, unless you asked for everything.
    for job in matches:
        job["new"] = job["link"] not in seen
    already_seen = sum(not j["new"] for j in matches)
    if not show_all:
        matches = [j for j in matches if j["new"]]

    # Best order: beginner jobs, then ones that don't sound senior, then near you, then best skill match.
    matches.sort(key=lambda j: (j["junior"], not j["senior"], j["local"], j["score"] or 0), reverse=True)

    # Show full details for the good ones, and just a one-line list for the rest.
    best = [j for j in matches if j["junior"] or (not j["senior"] and (j["score"] or 0) >= 40)]
    rest = [j for j in matches if j not in best]

    kind = "" if show_all else "NEW "
    print(f"\n=== {len(best)} {kind}jobs worth a look ===")
    for number, job in enumerate(best, start=1):
        years = "not stated, check the posting" if job["years"] is None else f"{job['years']}+"
        tags = ("  << BEGINNERS WELCOME" if job["junior"] else "") + ("  << NEAR YOU" if job["local"] else "")
        tags += "  << NEW" if show_all and job["new"] else ""     # only needed when old jobs are listed too
        print(f"\n{number}. {job['title']} | {job['company']} | {job['location']}")
        print(f"   Match:   {label(job['score'])}{tags}")
        print(f"   Years:   {years}")
        print(f"   Have:    {', '.join(job['have']) or 'none found'}")
        print(f"   Missing: {', '.join(job['missing']) or 'nothing'}")
        print(f"   Pay:     {job['pay'] or ' not stated in posting'}")
        print(f"   Link:    {job['link']}")

    print(f"\n=== {len(rest)} {kind}long shots ===")
    for job in rest:
        why = "sounds senior" if job["senior"] else label(job["score"])
        print(f"- {job['title']} | {job['company']}: {why} | {job['link']}")

    if show_all:                                                  # the skipped list is only for checking the tool
        print(f"\n=== {len(skipped)} skipped, and why ===")
        for job in skipped:
            print(f"- {job['title']} | {job['company']}: {job['skip_reason']}")
    else:
        print(f"\nHidden: {already_seen} you've already seen and {len(skipped)} that don't fit.")
        print("To see everything: python job_finder.py --all")

    if channel and best and not show_all:                         # only the good jobs, never the long shots
        try:
            alert_new_jobs(channel, best)
            print("Sent to your phone.")
        except Exception as error:
            print(f"Could not send the phone alert: {error}")
            print("These jobs will count as new again next time, so you won't miss them.")
            sys.exit(1)                                           # stop before marking them as seen

    for job in matches:                                           # remember what we just showed you
        seen.setdefault(job["link"], date.today().isoformat())    # keeps the first date we showed it
    save_seen(seen)


if __name__ == "__main__":                                        # only run when started directly
    main()
