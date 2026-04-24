import random
import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.environ.get("TOKEN")

COLORS = ["🔴", "🔵", "🟢", "🟡"]
COLOR_NAMES = {"🔴": "red", "🔵": "blue", "🟢": "green", "🟡": "yellow"}

def create_deck():
    deck = []
    for color in COLORS:
        deck.append({"color": color, "value": "0"})
        for value in ["1","2","3","4","5","6","7","8","9","⛔Skip","🔄Reverse","➕2"]:
            deck.append({"color": color, "value": value})
            deck.append({"color": color, "value": value})
    for _ in range(4):
        deck.append({"color": "⚫", "value": "🌈Wild"})
        deck.append({"color": "⚫", "value": "🌈Wild+4"})
    random.shuffle(deck)
    return deck

def card_str(card):
    return f"{card['color']}{card['value']}"

games = {}

def new_game(chat_id):
    deck = create_deck()
    top = deck.pop()
    while top["color"] == "⚫":
        deck.append(top)
        random.shuffle(deck)
        top = deck.pop()
    games[chat_id] = {
        "deck": deck,
        "discard": [top],
        "players": {},
        "order": [],
        "current": 0,
        "started": False,
        "direction": 1,
        "chosen_color": None
    }

def draw_card(chat_id, count=1):
    game = games[chat_id]
    drawn = []
    for _ in range(count):
        if not game["deck"]:
            top = game["discard"].pop()
            game["deck"] = game["discard"]
            random.shuffle(game["deck"])
            game["discard"] = [top]
        if game["deck"]:
            drawn.append(game["deck"].pop())
    return drawn

def current_player(chat_id):
    game = games[chat_id]
    return game["order"][game["current"]]

def next_turn(chat_id, skip=False):
    game = games[chat_id]
    steps = 2 if skip else 1
    game["current"] = (game["current"] + game["direction"] * steps) % len(game["order"])

def can_play(card, top, chosen_color):
    top_color = chosen_color if chosen_color else top["color"]
    if card["color"] == "⚫":
        return True
    if card["color"] == top_color:
        return True
    if card["value"] == top["value"]:
        return True
    return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎮 Uno Բոտ!\n\n"
        "/join — խաղին միանալ\n"
        "/startgame — խաղը սկսել\n"
        "/hand — քո քարտերը տեսնել\n"
        "/top — վերևի քարտը\n"
        "/draw — քարտ վերցնել"
    )

async def join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = update.effective_user
    if chat_id not in games:
        new_game(chat_id)
    game = games[chat_id]
    if game["started"]:
        await update.message.reply_text("❌ Խաղն արդեն սկսվել է։")
        return
    if user.id in game["players"]:
        await update.message.reply_text("⚠️ Արդեն միացած ես։")
        return
    hand = draw_card(chat_id, 7)
    game["players"][user.id] = {"name": user.first_name, "hand": hand}
    game["order"].append(user.id)
    await update.message.reply_text(f"✅ {user.first_name} միացավ խաղին։ ({len(game['order'])} խաղացող)")

async def startgame(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if chat_id not in games:
        await update.message.reply_text("❌ Նախ /join գրի։")
        return
    game = games[chat_id]
    if len(game["order"]) < 2:
        await update.message.reply_text("❌ Պետք է առնվազն 2 խաղացող։")
        return
    game["started"] = True
    top = game["discard"][-1]
    cp = current_player(chat_id)
    name = game["players"][cp]["name"]
    await update.message.reply_text(
        f"🎮 Խաղը սկսվեց!\n"
        f"🃏 Վերևի քարտ՝ {card_str(top)}\n"
        f"👤 Առաջինը՝ {name}"
            )
