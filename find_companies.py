"""Company finder: tests a list of names and adds the useful ones to companies.json.

Run it once with:  python find_companies.py
Many of these names are guesses, so it's normal for lots of them not to be found.
Add your own guesses to NAMES, using the name in the company's careers link.
"""

import json                                            # reads and writes companies.json
import sys                                             # lets us adjust how text prints
from concurrent.futures import ThreadPoolExecutor      # tests many names at once

from job_finder import HERE, SYSTEMS, location_fits, title_fits  # reuse the code we already wrote

# Names to try. Spaces separate them.
NAMES = """
ninjatrader carefeed stratacareers mcmastercarr globalhealthcareexchangeinc supernovatechnology spiderrock
pariveda parivedasolutions appliedsystems imanage infleqtion coldquanta wolverinetrading earlywarning
earlywarningservices affirm adyen liftoff render temporaltechnologies temporal runpod multimediallc vastdata
canonical sumble evio nextpoint hireology aeropay relativity relativityspace enova enovainternational avant
amount kin kininsurance clearcover project44 fourkites shipbob shipbobinc arrivelogistics echogloballogistics
coyote flexport vividseats grubhub groupon activecampaign g2 g2crowd reverb cameo ritual tempus tempuslabs
tempusai m1finance apexfintechsolutions apexclearing peak6 optiver optiverus belvederetrading jumptrading
oldmissioncapital genevatrading flowtraders chicagotrading ctc valkyrietrading edgehogtrading cboe
morningstar tegus alphasense hologram loop loopreturns bounteous 8thlight solsticeconsulting westmonroe
slalom thoughtworks crosscountryconsulting narrativescience uptake outcomehealth livongo everlywell
springhealth sondermind homethrive carearc allscripts healthjoy bswift collectivehealth intelligentmedicalobjects
imohealth netrise keeper keepersecurity trustwave paylocity paycor gohealth insureon coterie coterieinsurance
snapsheet cccis ccc guaranteedrate rate opendoor inspirationalhomes roofstock spothero parkwhiz arrive
fooda foodsmart farmersfridge tock toast yello benchprep civis civisanalytics signalai signal
braintree venmo stripe plaid brex ramp robinhood coinbase chime sofi marqeta block gusto rippling
bringg samsara motive uber lyft doordashusa instacart airbnb datadog mongodb elastic cloudflare okta twilio
hubspot zendesk asana figma notion airtable discord reddit pinterest duolingo coursera
grindr sportradar betterment wealthfront ziprecruiter indeed glassdoor nerdy varsitytutors
kraft hyatt ulta ultabeauty crateandbarrel levyrestaurants chicagocubs cubs whitesox
moderntreasury formic parallel xeal nanotronics dscout surveymonkey surescripts redoxengine redox
harvey sentry applied collective openai anthropic linear vanta sardine
""".split()


def is_in_illinois(location):
    """True if the location mentions Chicago or Illinois."""
    return any(word in location.lower() for word in ["chicago", ", il", "illinois"])


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    profile = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
    file = HERE / "companies.json"
    companies = json.loads(file.read_text(encoding="utf-8"))

    # Pair every name with every hiring system, leaving out the ones we already have.
    tests = [(system, name) for name in dict.fromkeys(NAMES) for system in SYSTEMS
             if name not in companies.get(system, [])]

    def try_name(test):
        system, name = test
        try:
            jobs = SYSTEMS[system](name)                          # ask for that company's jobs
        except Exception:                                         # not found, so move on
            return system, name, 0, 0
        near = sum(is_in_illinois(j["location"]) for j in jobs)   # jobs in Illinois
        good = sum(title_fits(j["title"], profile) and location_fits(j["location"], profile)
                   for j in jobs)                                 # right title AND right place
        return system, name, near, good

    print(f"Trying {len(set(NAMES))} names. This can take a few minutes...")
    added = 0
    with ThreadPoolExecutor(max_workers=8) as pool:               # 8 at a time
        for system, name, near, good in pool.map(try_name, tests):
            if near or good:                                      # keep it only if it has something for you
                companies.setdefault(system, []).append(name)
                added += 1
                print(f"+ {name} ({system}): {near} jobs in Illinois, {good} possible software jobs")

    lines = [f'  "{system}": {json.dumps(names)}' for system, names in companies.items()]  # one line each
    file.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")                 # save the list
    print(f"\nAdded {added} companies to companies.json. Now run: python job_finder.py")


if __name__ == "__main__":
    main()
