import logging
import random
import time
import asyncio
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from datetime import datetime, timedelta

# === CONFIGURATION ===
BOT_TOKEN = ""
derniere_prediction = {}

def generer_cote_realiste():
    r = random.random()
    if r < 0.50:
        return round(random.uniform(1.00, 1.50), 2)
    elif r < 0.80:
        return round(random.uniform(1.50, 2.00), 2)
    elif r < 0.95:
        return round(random.uniform(2.00, 3.00), 2)
    elif r < 0.99:
        return round(random.uniform(3.00, 10.00), 2)
    else:
        return round(random.uniform(10.00, 50.00), 2)

# === MENU INITIAL ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [["🚀 Lancer la prédiction"]]
    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)
    await update.message.reply_text(
        "🎯 Bienvenue sur le bot Aviator !\n\nClique sur le bouton pour lancer une analyse.",
        reply_markup=reply_markup
    )

# === GÉRER LE CLIQUE SUR LES BOUTONS INLINE (Valider / Échouer) ===
async def gestion_retour(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if query.data == "valider":
        await query.edit_message_text("✅ Merci ! Ta prédiction a été validée.")
    elif query.data == "echouer":
        await query.edit_message_text("💡 Merci pour ton retour ! Nous allons nous améliorer.")

# === FONCTION PRINCIPALE ===
async def lancer_prediction(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    maintenant_ts = time.time()

    if user_id in derniere_prediction:
        if maintenant_ts - derniere_prediction[user_id] < 60:
            reste = int(60 - (maintenant_ts - derniere_prediction[user_id]))
            await update.message.reply_text(f"⏳ Attends encore {reste} seconde(s).")
            return

    msg_attente = await update.message.reply_text("🔍 Analyse en cours... Veuillez patienter 60 secondes.")

    # Simuler la collecte
    cotes = []
    for i in range(12):
        cote = generer_cote_realiste()
        cotes.append(cote)
        if i < 11:
            await asyncio.sleep(5)

    # Analyse
    moyenne = round(sum(cotes) / len(cotes), 2)
    mini, maxi = min(cotes), max(cotes)
    debut, fin = cotes[0], cotes[-1]

    variance = sum((x - moyenne) ** 2 for x in cotes) / len(cotes)
    ecart_type = variance ** 0.5

    if fin > debut + 0.15:
        tendance = "montante 📈"
        tendance_score = 10
    elif fin < debut - 0.15:
        tendance = "descendante 📉"
        tendance_score = 10
    else:
        tendance = "stable ↔️"
        tendance_score = 5

    if ecart_type < 0.3:
        stabilite_score = 25
    elif ecart_type < 0.5:
        stabilite_score = 20
    elif ecart_type < 0.8:
        stabilite_score = 15
    else:
        stabilite_score = 5

    if maxi < 3.0:
        pic_score = 20
    elif maxi < 5.0:
        pic_score = 10
    else:
        pic_score = 0

    confiance = max(60, min(95, 40 + tendance_score + stabilite_score + pic_score))
    derniere_prediction[user_id] = maintenant_ts

    # Intervalle horaire
    maintenant = datetime.now()
    debut_round = maintenant.replace(second=0, microsecond=0)
    fin_round = debut_round + timedelta(minutes=1)
    debut_str = debut_round.strftime("%H:%M:%S")
    fin_str = fin_round.strftime("%H:%M:%S")

    # Supprimer le message d'attente
    try:
        await msg_attente.delete()
    except:
        pass

    # Envoyer la prédiction
    await update.message.reply_text(
        f"📅 **Round : {debut_str} → {fin_str}**\n"
        f"✅ **Analyse terminée !**\n"
        f"📊 Moyenne : *{moyenne}*\n"
        f"📉 Min / Max : *{mini}* / *{maxi}*\n"
        f"🧭 Tendance : {tendance}\n"
        f"🔒 **Niveau de confiance : {int(confiance)} %**\n"
        f"🚀 **Prédiction : entre *{round(moyenne - 0.2, 2)}* et *{round(moyenne + 0.3, 2)}***",
        parse_mode="Markdown"
    )

    # ✅ AJOUT : Envoyer les boutons "Valider" / "Échouer"
    keyboard = [
        [
            InlineKeyboardButton("✅ Valider", callback_data="valider"),
            InlineKeyboardButton("❌ Échouer", callback_data="echouer")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "📊 La prédiction était-elle correcte ?",
        reply_markup=reply_markup
    )

    # Remettre le bouton principal
    keyboard_main = [["🚀 Lancer la prédiction"]]
    reply_markup_main = ReplyKeyboardMarkup(keyboard_main, resize_keyboard=True, one_time_keyboard=False)
    await update.message.reply_text("Clique pour relancer une analyse :", reply_markup=reply_markup_main)

# === LANCEMENT ===
def main():
    logging.basicConfig(level=logging.INFO)
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & filters.Regex("^🚀 Lancer la prédiction$"), lancer_prediction))
    app.add_handler(CallbackQueryHandler(gestion_retour, pattern="^(valider|echouer)$"))

    print("✅ Bot prêt ! Envoie /start sur Telegram.")
    app.run_polling()

if __name__ == "__main__":
    main()