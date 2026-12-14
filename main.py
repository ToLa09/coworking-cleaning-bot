from datetime import date, time
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler, \
    ConversationHandler, MessageHandler, filters

from config import ADMIN_IDS, TELEGRAM_BOT_TOKEN, SHIFT_CLEANING
from database import initialize_database
from database.models import CleaningStatus
from services.cleaning_service import shift_open_cleaning_for_weeks, get_or_create_current_cleaning, \
    build_cleaning_message, build_cleaning_keyboard, get_all_cleanings, complete_and_restart_cleaning, \
    get_cleaning_by_id
from services.member_service import get_or_create_member, get_all_members, get_all_members_for_cleaning_id
from services.participation_service import get_participations_for_member, add_participation, is_participating_member, \
    revoke_participation
from reminder import cleaning_reminder


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def clean(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    member = get_or_create_member(user)

    cleaning = get_or_create_current_cleaning()

    text = build_cleaning_message(cleaning)
    reply = build_cleaning_keyboard(cleaning.id, member.id)

    await update.message.reply_text(
        text,
        reply_markup=reply,
    )


async def shift_cleaning_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END
    message = "Um wie viele Wochen soll die Reinigung verschoben werden?\nBitte eine Zahl eingeben."
    await update.message.reply_text(message)
    return SHIFT_CLEANING


async def shift_cleaning_execute(update, context):
    number_of_weeks = update.message.text
    shift_open_cleaning_for_weeks(number_of_weeks)
    await update.message.reply_text(
        f"✅ Reinigung um {number_of_weeks} Wochen verschoben."
    )
    return ConversationHandler.END


async def members(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if not is_admin(user.id):
        await update.message.reply_text(
            "⛔ Dieser Befehl ist nur für Admins verfügbar."
        )
        return

    members = get_all_members()

    if not members:
        await update.message.reply_text(
            "Noch keine Mitglieder registriert."
        )
        return

    text = "👥 Mitglieder\n\n"
    for member in members:
        text += f"• {member.first_name}"
        if member.last_name:
            text += f" {member.last_name}"
        text += f" — ID: {member.telegram_id}\n"

    await update.message.reply_text(text)


async def statistics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cleanings = get_all_cleanings()
    if not cleanings:
        await update.message.reply_text(
            "Noch keine Reinigungen vorhanden."
        )
        return

    text = "📊 Reinigungsstatistik\n\n"
    current_cleaning_id = None

    for cleaning in cleanings:
        if cleaning.id != current_cleaning_id:
            current_cleaning_id = cleaning.id
            text += (
                f"🧹 {cleaning['start_date']} – "
                f"{cleaning['end_date']}\n"
            )
            if cleaning.status == CleaningStatus.COMPLETED:
                text += "   ✅ abgeschlossen\n"
            else:
                text += "   🟢 offen\n"

        participating_members = get_all_members_for_cleaning_id(cleaning.id)
        if participating_members:
            text += "   Teilnehmer:"
            for member in participating_members:
                text += f" {member.first_name}"
        text += "\n"

    await update.message.reply_text(text)


async def user_statistics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    member = get_or_create_member(user)
    participations = get_participations_for_member(member)
    if not participations:
        message = "Du hast bisher bei noch keiner Reinigung geholfen"
    else:
        message = f"Du hast bisher bei {len(participations)} Reinigungen mitgeholfen:\n"
        for participation in participations:
            cleaning = get_cleaning_by_id(participation.cleaning_id)
            message += (
                f"🧹 {cleaning.start_date} – "
                f"{cleaning.end_date}\n"
            )
            message += f"   Status: {cleaning.status}\n"
    await context.bot.send_message(chat_id=str(member.telegram_id), text=message)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    text = (
        "🧹 REINIGUNGS-BOT\n\n"
        "Mit diesem Bot könnt ihr die wöchentliche Reinigung organisieren.\n\n"

        "/help\n"
        "Zeigt diese Übersicht mit allen verfügbaren Befehlen.\n\n"

        "/clean\n"
        "Zeigt die aktuelle bzw. nächste Reinigung und die bisher "
        "eingetragenen Teilnehmer.\n\n"

        "Dort kannst du:\n"
        "🙋 bei der Reinigung mithelfen\n"
        "❌ deine Teilnahme wieder zurückziehen\n"
        "✅ die Reinigung abschließen\n\n"

        "ℹ️ HINWEIS\n"
        "Die nächste Reinigung wird automatisch erstellt, sobald "
        "die aktuelle Reinigung abgeschlossen wurde.\n\n"

        "📊 STATISTIK\n\n"

        "/stats\n"
        "Zeigt die Übersicht aller Reinigungen mit Status und Teilnehmern.\n\n"

        "/mystats\n"
        "Sendet dir bei welchen Reinigungen du bisher mitgeholfen hast.\n\n"

        "ℹ️ HINWEIS\n"
        "Wenn die Befehle in einer Gruppe aufgerufen werden, sind die Antworten für alle sichtbar.\n\n"
    )

    if is_admin(user.id):
        text += (
            "🔧 ADMIN-BEFEHLE\n\n"

            "/members\n"
            "Zeigt alle registrierten Mitglieder.\n\n"

            "/shift\n"
            "Verschiebt die aktuelle Reinigung um eine beliebige Anzahl "
            "von Wochen.\n"
            "Danach einfach eine Zahl eingeben:\n"
            "• 2 = zwei Wochen nach hinten\n"
            "• -1 = eine Woche nach vorne\n"
            "• 0 = keine Verschiebung\n\n"
        )

    await update.message.reply_text(text)


async def any_button_pressed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    if query.data == "take_cleaning":
        member = get_or_create_member(user)
        cleaning = get_or_create_current_cleaning()
        add_participation(cleaning, member)
        current_participants = get_all_members_for_cleaning_id(cleaning)
        text = build_cleaning_message(cleaning, current_participants)
        reply_markup = build_cleaning_keyboard(cleaning.id, member.id)
        await query.edit_message_text(text, reply_markup=reply_markup)

    elif query.data == "complete_cleaning":
        member = get_or_create_member(user)
        cleaning = get_or_create_current_cleaning()

        if not cleaning:
            await context.bot.send_message(chat_id=str(member.telegram_id),
                                           text="Es gibt aktuell keine offene Reinigung.")
            return
        if not is_participating_member(member, cleaning):
            await context.bot.send_message(chat_id=str(member.telegram_id),
                                           text="⛔ Du bist für diese Reinigung nicht registriert.")
            return
        if cleaning.start_date > date.today():
            await context.bot.send_message(chat_id=str(member.telegram_id),
                                           text="Die Reinigung kann nicht abgeschlossen werden weil sie in der Zukunft liegt.")
            return
        new_cleaning_id = complete_and_restart_cleaning(cleaning.id)
        if new_cleaning_id is None:
            await context.bot.send_message(chat_id=str(member.telegram_id),
                                           text="Die Reinigung konnte nicht abgeschlossen werden.")
            return
        current_participants = get_all_members_for_cleaning_id(cleaning)
        text = (
            "✅ Reinigung abgeschlossen!\n\n"
            "Teilnehmer:\n"
        )
        for participant in current_participants:
            text += f"• {participant.first_name}\n"
        text += "\n🧹 Die nächste Reinigung wurde automatisch erstellt."
        await query.edit_message_text(text)

    elif query.data == "revoke_participation":
        member = get_or_create_member(user)
        cleaning = get_or_create_current_cleaning()

        revoke_participation(cleaning, member)

        current_participants = get_all_members_for_cleaning_id(cleaning)
        text = build_cleaning_message(cleaning, current_participants)
        reply_markup = build_cleaning_keyboard(cleaning.id, member.id)
        await query.edit_message_text(text,reply_markup=reply_markup)


def main():
    initialize_database()
    application = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .build()
    )
    application.add_handler(ConversationHandler(
        entry_points=[
            CommandHandler(
                'shift',
                shift_cleaning_question
            )
        ],
        states={
            SHIFT_CLEANING: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    shift_cleaning_execute
                )
            ]
        },
        fallbacks=[]
    ))
    application.job_queue.run_daily(cleaning_reminder, time=time(hour=9, minute=0, tzinfo=ZoneInfo("Europe/Berlin")))
    application.add_handler(CommandHandler('clean', clean))
    application.add_handler(CommandHandler('members', members))
    application.add_handler(CommandHandler('stats', statistics))
    application.add_handler(CommandHandler('mystats', user_statistics))
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(CallbackQueryHandler(any_button_pressed))
    application.run_polling()


if __name__ == '__main__':
    main()
