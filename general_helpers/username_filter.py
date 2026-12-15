from glin_profanity import *
from transformers import pipeline

filter = Filter({"languages": ["english"], "obfuscation": "standard", "detect_leetspeak": True, "leetspeak_level": "aggressive"})
nsfw_classifier = pipeline("text-classification", model="eliasalbouzidi/distilbert-nsfw-text-classifier")

# this is only meant for a quick little filter
# so it is not perfect, but it should catch most bad usernames
# an easy fix is to just add a player reporting system.
def IsUsernameBad(username: str) -> bool:
    is_profane = filter.is_profane(username)
    
    if is_profane:
        return True
    
    nsfw_result = nsfw_classifier(username)
    label = str(nsfw_result[0]['label'])
    if label.lower() == "nsfw":
        return True
    
    return False