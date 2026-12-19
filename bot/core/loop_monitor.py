import asyncio

CHECK_EVERY = 0.5  # secondes
WARN_AFTER = 1.5  # Discord laisse 3 s pour répondre à une commande


async def watch_event_loop() -> None:
    """Signale dans les logs quand le bot reste bloqué (il ne répond plus aux commandes pendant ce temps)."""
    loop = asyncio.get_running_loop()

    while True:
        start = loop.time()
        await asyncio.sleep(CHECK_EVERY)
        lag = loop.time() - start - CHECK_EVERY

        if lag > WARN_AFTER:
            print(f"⚠️ Bot bloqué pendant {lag:.1f} s : les commandes reçues pendant ce temps ont pu expirer.")
