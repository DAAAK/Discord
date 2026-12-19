from database.repositories.bot_runs import StartReport

LOOP_THRESHOLD = 3  # démarrages en 10 minutes à partir desquels on parle de boucle


def startup_message(report: StartReport) -> str | None:
    """Message d'alerte au démarrage, ou None si tout s'est bien passé."""
    lines = []

    if report.recent_starts >= LOOP_THRESHOLD:
        lines.append(
            f"🔁 **Redémarrages en boucle** : {report.recent_starts} démarrages en 10 minutes. "
            "Regarde les logs Railway du bot."
        )

    if report.crashed_at is not None:
        started = report.crashed_at.strftime("%d/%m à %H:%M UTC")
        lines.append(f"💥 **Le bot s'est arrêté brutalement** (exécution lancée le {started}). Il vient de redémarrer.")

        if report.last_error:
            lines.append(f"Dernière erreur :\n```\n{report.last_error[-1500:]}\n```")

    return "\n".join(lines) or None
