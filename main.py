from datetime import date, time
from zoneinfo import ZoneInfo

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler, \
    ConversationHandler, MessageHandler, filters

from config import ADMIN_IDS, TELEGRAM_BOT_TOKEN, SHIFT_CLEANING
from database import initialize_database
from database.models import CleaningStatus
from reminder import cleaning_reminder
from services.cleaning_service import shift_open_cleaning_for_weeks, get_or_create_current_cleaning, \
    build_cleaning_overview
from services.cleaning_task_service import (
    ensure_tasks_for_cleaning,
    get_tasks_for_cleaning,
    add_task_participation,
    revoke_task_participation,
    complete_task,
)
from services.member_service import get_or_create_member, get_all_members
from services.statistics_service import (
    get_cleaning_statistics,
    get_member_task_statistics,
)


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def clean(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    member = get_or_create_member(user)

    cleaning = get_or_create_current_cleaning()

    ensure_tasks_for_cleaning(cleaning.id)

    text, reply_markup = build_cleaning_overview(
        cleaning,
        member.id,
    )

    await update.message.reply_text(
        text,
        reply_markup=reply_markup,
    )



async def shift_cleaning_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END
    message = "Um wie viele Wochen soll die Reinigung verschoben werden?\nBitte eine Zahl eingeben."
    await update.message.reply_text(message)
    return SHIFT_CLEANING


async def shift_cleaning_execute(update, context):
    number_of_weeks = int(update.message.text)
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
    cleanings = get_cleaning_statistics()

    if not cleanings:
        await update.message.reply_text(
            "Noch keine Reinigungen vorhanden."
        )
        return

    text = "📊 Reinigungsstatistik\n\n"

    for cleaning in cleanings:
        text += (
            f"🧹 {cleaning.start_date} – {cleaning.end_date}\n"
        )

        if cleaning.status == CleaningStatus.COMPLETED:
            text += "   ✅ Reinigung abgeschlossen\n"
        else:
            text += "   🟢 Reinigung offen\n"

        for task in cleaning.tasks:
            if task.completed_at is not None:
                text += f"\n   ✅ {task.name}\n"
            else:
                text += f"\n   🟢 {task.name}\n"

            if task.participants:
                text += "      Teilnehmer: "
                text += ", ".join(task.participants) + "\n"
            else:
                text += "      Noch niemand angemeldet\n"

        text += "\n"

    await update.message.reply_text(text)



async def user_statistics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    member = get_or_create_member(user)

    participations = get_member_task_statistics(member.id)

    if not participations:
        text = "Du hast bisher bei keiner Aufgabe mitgeholfen."
    else:
        text = "📊 Deine Aufgabenstatistik\n\n"

        for participation in participations:
            text += (
                f"🧹 {participation.start_date} – "
                f"{participation.end_date}\n"
            )

            text += f"   Aufgabe: {participation.task_name}\n"

            if participation.completed_at is not None:
                text += "   Status: ✅ Erledigt\n"
            else:
                text += "   Status: 🟢 Offen\n"

            if participation.cleaning_status == CleaningStatus.COMPLETED:
                text += "   Reinigung: Abgeschlossen\n"

            text += "\n"

    await context.bot.send_message(
        chat_id=member.telegram_id,
        text=text,
    )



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



async def any_button_pressed(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    query = update.callback_query
    await query.answer()

    member = get_or_create_member(query.from_user)
    cleaning = get_or_create_current_cleaning()

    ensure_tasks_for_cleaning(cleaning.id)

    try:
        _, action, task_id_str = query.data.split(":")
        task_id = int(task_id_str)
    except (ValueError, AttributeError):
        return

    tasks = get_tasks_for_cleaning(cleaning.id)
    task = next(
        (task for task in tasks if task.id == task_id),
        None,
    )

    if task is None:
        await query.answer(
            "Diese Aufgabe gehört nicht zur aktuellen Reinigung.",
            show_alert=True,
        )
        return

    if task.completed_at is not None:
        await query.answer(
            "Diese Aufgabe wurde bereits erledigt.",
            show_alert=True,
        )
        return

    if action == "join":
        add_task_participation(task_id, member.id)

    elif action == "leave":
        revoke_task_participation(task_id, member.id)

    elif action == "complete":
        if cleaning.start_date > date.today():
            await query.answer(
                "Die Reinigung liegt noch in der Zukunft.",
                show_alert=True,
            )
            return

        success, cleaning_completed = complete_task(task_id)

        if not success:
            await query.answer(
                "Die Aufgabe konnte nicht abgeschlossen werden.",
                show_alert=True,
            )
            return

        if cleaning_completed:
            await query.edit_message_text(
                "🎉 Alle Aufgaben wurden erledigt!\n\n"
                "Die Reinigung ist abgeschlossen.\n"
                "🧹 Die nächste Reinigung wurde automatisch erstellt."
            )
            return

    else:
        return

    text, reply_markup = build_cleaning_overview(
        cleaning,
        member.id,
    )

    await query.edit_message_text(
        text,
        reply_markup=reply_markup,
    )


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
