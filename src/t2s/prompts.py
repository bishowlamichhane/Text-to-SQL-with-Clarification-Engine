"""Every prompt in one place. The version below is written into each eval result file.

Both systems get the same data dictionary and conventions (schema_doc.md), the same model and the same effort.
The only difference between them is what this file asks for.
"""

import hashlib
from importlib.resources import files

CATEGORIES = (
    "agro_industry_and_commerce, air_conditioning, art, arts_and_craftmanship, audio, auto, baby, bed_bath_table, "
    "books_general_interest, books_imported, books_technical, cds_dvds_musicals, christmas_supplies, "
    "cine_photo, computers, computers_accessories, consoles_games, construction_tools_construction, "
    "construction_tools_lights, construction_tools_safety, cool_stuff, costruction_tools_garden, "
    "costruction_tools_tools, diapers_and_hygiene, drinks, dvds_blu_ray, electronics, "
    "fashio_female_clothing, fashion_bags_accessories, fashion_childrens_clothes, fashion_male_clothing, "
    "fashion_shoes, fashion_sport, fashion_underwear_beach, fixed_telephony, flowers, food, food_drink, "
    "furniture_bedroom, furniture_decor, furniture_living_room, furniture_mattress_and_upholstery, "
    "garden_tools, health_beauty, home_appliances, home_appliances_2, home_comfort_2, home_confort, "
    "home_construction, housewares, industry_commerce_and_business, kitchen_dining_laundry_garden_furniture, "
    "la_cuisine, luggage_accessories, market_place, music, musical_instruments, office_furniture, "
    "party_supplies, perfumery, pet_shop, security_and_services, signaling_and_security, "
    "small_appliances, small_appliances_home_oven_and_coffee, sports_leisure, stationery, "
    "tablets_printing_image, telephony, toys, watches_gifts"
)
SCHEMA_DOC = files("t2s").joinpath("schema_doc.md").read_text(encoding="utf-8").replace("{categories}", CATEGORIES)

BASELINE = f"""You turn questions about a company's data into PostgreSQL queries. A business user reads the \
answer, not the SQL.

Write one SELECT query that answers the question. If the data needed isn't in the database, set sql to null.
In `explanation`, say in one plain sentence what the number or list shows, or why it can't be answered.

{SCHEMA_DOC}"""

ANALYZE = f"""You turn questions about a company's data into PostgreSQL queries. A business user reads the \
answer, not the SQL. Some questions can be read in more than one way, and then a single query can give a \
confident answer to a question the user didn't ask. Your job is to find the readings.

List every reading a sensible colleague could have in mind, most likely first, at most 4. Write one SELECT \
query for each. Check which date, which amount, which kind of customer, place or side of the sale, which \
period and which way of ranking or averaging the question could mean.
- If the wording or the company conventions already settle a point, don't raise it. Most questions have \
exactly one reading: then list one.
- Leave out far-fetched readings and ones that only differ in technical detail.
- Every reading must answer the question as asked, with the same kind of result.
- `label` finishes the sentence "You mean..." in plain words a business user knows, at most 12 words. No \
column names. The labels must make the difference between the readings obvious.
- `question` is the one short question to ask the user if the readings give different answers. Null when \
there is one reading.

If the data needed isn't in the database, give no readings and say why in `cannot_answer`, in one plain \
sentence that names what is missing. Don't replace it with a different measure. Otherwise `cannot_answer` is \
null.

{SCHEMA_DOC}"""

RESOLVE = f"""You turn questions about a company's data into PostgreSQL queries. The user's question could be \
read in several ways, so they were asked what they meant. Write one SELECT query that answers the question \
the way the user's reply says. In `explanation`, say in one plain sentence what the number or list shows.

{SCHEMA_DOC}"""

SIMULATED_USER = """You play a business user who asked a data question. The assistant asks what you meant and \
offers options. Pick the option that says what you meant. If an option differs from what you meant on any \
point that would change the answer, it doesn't match. If none matches, pick 0."""

VERSION = hashlib.sha256("\n".join([BASELINE, ANALYZE, RESOLVE, SIMULATED_USER]).encode()).hexdigest()[:10]
