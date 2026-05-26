from langgraph.graph import StateGraph
from langchain_community.llms import Ollama
from typing import TypedDict
from PIL import Image, ImageDraw, ImageFont
import textwrap
from instagrapi import Client
from dotenv import load_dotenv

import os
import random

load_dotenv()

# ---FILES--- #
POSTED_QUOTES_FILE = "posted_quotes.txt"
LAST_THEME_FILE = "last_theme.txt"
SESSION_FILE = "session.json"

# --- LLM ---
llm = Ollama(model="mistral")

# --- INSTAGRAM CREDENTIALS ---
USERNAME = os.getenv("IG_USERNAME")
PASSWORD = os.getenv("IG_PASSWORD")

# --- STATE ---
class State(TypedDict):
    topic: str
    angle: str
    quote: str
    quote: str
    quality: str
    caption: str
    hashtags: str
    retry_count: int


# --- AGENTS ---

def strategist(state):
    prompt = f"""
    Choose a content angle for this topic: {state['topic']}
    Options: calm, healing, self-love, motherhood, discipline
    Return only one word.
    """
    return {"angle": llm.invoke(prompt).strip()}


def writer(state):
    count = state.get("retry_count", 0) + 1

    prompt = f"""
Write a short emotionally intelligent observation about {state['topic']}.

Style:
- sounds written by a real person
- simple and clear
- emotionally relatable
- quiet feminine tone
- subtle depth
- conversational
- natural language

Rules:
- maximum 12 words
- avoid abstract poetic language
- avoid words like:
  healing, whispers, bloom, solitude, soul, strength, peace
- avoid metaphors
- avoid inspirational tone
- avoid sounding philosophical

The quote should feel like:
a real emotional realization.

Return ONLY the quote.
"""

    return {
        "quote": llm.invoke(prompt),
        "retry_count": count
    }


def editor(state):
    prompt = f"""
    Make this quote minimal, aesthetic, soft, and emotionally deep:

    {state['quote']}
    """
    return {"quote": llm.invoke(prompt).strip()}


def critic(state):
    prompt = f"""
    Evaluate this quote:

    {state['quote']}

    Criteria:
    - emotional depth
    - originality
    - Instagram aesthetic

    Reply only: GOOD or BAD
    """
    result = llm.invoke(prompt).strip().upper()

    if "GOOD" in result:
        return {"quality": "GOOD"}
    return {"quality": "BAD"}


def caption_agent(state):
    prompt = f"""
    Write a short emotional caption for:

    {state['quote']}
    """
    return {"caption": llm.invoke(prompt)}


def hashtag_agent(state):
    prompt = f"""
    Give 10 aesthetic Instagram hashtags for {state['topic']}
    """
    return {"hashtags": llm.invoke(prompt)}

def load_posted_quotes():

    if not os.path.exists(POSTED_QUOTES_FILE):
        return []

    with open(POSTED_QUOTES_FILE, "r", encoding="utf-8") as f:
        return [line.strip().lower() for line in f.readlines()]

def save_posted_quote(quote):

    with open(POSTED_QUOTES_FILE, "a", encoding="utf-8") as f:
        f.write(quote.strip() + "\n")


# --- GRAPH LOGIC ---

def decision(state):
    if state["quality"] == "GOOD" or state["retry_count"] >= 2:
        return "caption"
    return "writer"


builder = StateGraph(State)

builder.add_node("strategist", strategist)
builder.add_node("writer", writer)
builder.add_node("editor", editor)
builder.add_node("critic", critic)
builder.add_node("caption", caption_agent)
builder.add_node("hashtags", hashtag_agent)

builder.set_entry_point("strategist")

builder.add_edge("strategist", "writer")
builder.add_edge("writer", "critic")


builder.add_conditional_edges("critic", decision)

builder.add_edge("caption", "hashtags")

graph = builder.compile()


# --- RUN GRAPH ---
print("Starting generation...\n")

topics = [
    "quiet motherhood",
    "emotional maturity",
    "solitude",
    "soft femininity",
    "grief",
    "stillness",
    "being misunderstood",
    "inner peace",
    "starting over",
    "silence",
    "gentle strength",
    "womanhood",
    "letting go",
    "self respect",
    "loneliness"
]

selected_topic = random.choice(topics)

print(f"Topic: {selected_topic}")

result = graph.invoke({
    "topic": selected_topic,
    "retry_count": 0
})

# --- DUPLICATE CHECK ---
posted_quotes = load_posted_quotes()

new_quote = result["quote"].strip().lower()

if new_quote in posted_quotes:

    print("Duplicate quote detected.")
    exit()

save_posted_quote(new_quote)

print("\nQUOTE:\n", result["quote"])
print("\nCAPTION:\n", result["caption"])
print("\nHASHTAGS:\n", result["hashtags"])


# --- IMAGE GENERATION ---

def get_font(text, theme):
    length = len(text)

    if length < 60:
        size = 90 if theme == "black" else 80
    elif length < 120:
        size = 70
    else:
        size = 55

    try:
        return ImageFont.truetype("CormorantGaramond-SemiBold.ttf", size)
    except Exception as e:
        print("Font error:", e)
        return ImageFont.load_default()
    
def get_next_theme():

    if os.path.exists(LAST_THEME_FILE):

        with open(LAST_THEME_FILE, "r") as f:
            last = f.read().strip()

    else:
        last = "black"

    next_theme = "beige" if last == "black" else "black"

    with open(LAST_THEME_FILE, "w") as f:
        f.write(next_theme)

    return next_theme


def create_quote_image(text, filename, theme="beige"):

    width, height = 1080, 1080

    # --- THEMES ---
    if theme == "beige":
        bg_color = "#F6F1E8"
        text_color = "#1E1E1E"
        accent_color = "#A8A29B"

    else:
        bg_color = "#0F0F0F"
        text_color = "#F3ECE3"
        accent_color = "#777777"

    # --- IMAGE ---
    img = Image.new("RGB", (width, height), bg_color)
    draw = ImageDraw.Draw(img)

    # --- FONTS ---
    try:
        main_font = ImageFont.truetype(
            "CormorantGaramond.ttf",
            78
        )

        italic_font = ImageFont.truetype(
            "CormorantGaramond-Italic.ttf",
            78
        )

        small_font = ImageFont.truetype(
            "CormorantGaramond.ttf",
            32
        )

    except Exception as e:
        print("Font error:", e)

        main_font = ImageFont.load_default()
        italic_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    # --- CLEAN TEXT ---
    text = text.replace('"', "")
    text = text.replace("“", "")
    text = text.replace("”", "")

    # --- EMPHASIS WORDS ---
    emphasis_words = [
        "thrives",
        "bloom",
        "love",
        "peace",
        "healing",
        "softly",
        "silence"
    ]

    wrapped = textwrap.fill(text, width=16)

    lines = wrapped.split("\n")

    # --- CALCULATE HEIGHT ---
    line_spacing = 98
    total_height = len(lines) * line_spacing

    y = (height - total_height) / 2 - 40

    # --- DRAW QUOTE ---
    for line in lines:

        words = line.split()

        # Calculate total line width
        total_width = 0

        word_data = []

        for word in words:

            clean_word = word.lower().replace(",", "").replace(".", "")

            if clean_word in emphasis_words:
                font = italic_font
            else:
                font = main_font

            bbox = draw.textbbox((0, 0), word + " ", font=font)

            word_width = bbox[2] - bbox[0]

            word_data.append((word, font, word_width))

            total_width += word_width

        x = (width - total_width) / 2

        # Draw each word
        for word, font, word_width in word_data:

            draw.text(
                (x, y),
                word + " ",
                fill=text_color,
                font=font
            )

            x += word_width

        y += line_spacing

    # --- DECORATIVE LINE ---
    line_y = y + 20

    draw.line(
        (430, line_y, 650, line_y),
        fill=accent_color,
        width=1
    )

    draw.text(
        (540, line_y),
        "✦",
        fill=accent_color,
        font=small_font,
        anchor="mm"
    )

    # --- BRAND ---
    draw.text(
        (width / 2, line_y + 70),
        "@orvella",
        fill=text_color,
        font=small_font,
        anchor="mm"
    )

    img.save(filename)

    print(f"Saved image: {filename}")



def upload_post(image_path, caption):

    cl = Client()

    # Load existing session
    if os.path.exists(SESSION_FILE):
        cl.load_settings(SESSION_FILE)

    try:
        cl.login(USERNAME, PASSWORD)

        # Save session
        cl.dump_settings(SESSION_FILE)

        cl.photo_upload(
            image_path,
            caption
        )

        print("Uploaded successfully!")

    except Exception as e:
        print("Instagram upload error:")
        print(e)

# --- GENERATE IMAGES ---
print("\nGenerating images...")

theme = get_next_theme()

filename = f"quote_{theme}.png"

create_quote_image(
    result["quote"],
    filename,
    theme
)

print("\nDone.")

final_caption = f"""
{result['caption']}

{result['hashtags']}
"""

upload_post(
    filename,
    final_caption
)