import json
import os
import re

def extract_skills(text):
    with open(os.path.join(os.path.dirname(__file__), "data", "skills_list.json")) as f:
        skills_list = json.load(f)

    found_skills = []
    for skill in skills_list:
        if re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", text, re.IGNORECASE):
            found_skills.append(skill)

    return sorted(set(found_skills), key=str.casefold)
