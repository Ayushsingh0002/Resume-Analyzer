import json
import os

def extract_skills(text):
    with open(os.path.join(os.path.dirname(__file__), "data", "skills_list.json")) as f:
        skills_list = json.load(f)

    text = text.lower()
    found_skills = []
    for skill in skills_list:
        if skill.lower() in text:
            found_skills.append(skill)

    return list(set(found_skills))