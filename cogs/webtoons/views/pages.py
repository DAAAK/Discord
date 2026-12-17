class WebtoonPagesMixin:

    # =====================================================
    # BUILD PAGES
    # =====================================================

    def build_pages(self) -> list[tuple[str, list[tuple[str, int]]]]:

        pages = []

        # On garde une petite marge sous les 1024
        # caractères autorisés par Discord.
        MAX_CHARACTERS = 1000

        for status in self.STATUS_ORDER:

            entries = [
                (name, chapter)
                for name, chapter, webtoon_status in self.webtoons
                if webtoon_status == status
            ]

            entries.sort(key=lambda item: item[0].lower())

            if not entries:
                continue

            current_page = []
            current_length = 0

            for name, chapter in entries:

                line = f"**{name}** " f"(Chap. {chapter})\n"

                line_length = len(line)

                # Si ajouter ce webtoon dépasse la limite,
                # on termine la page actuelle.
                if current_page and current_length + line_length > MAX_CHARACTERS:

                    pages.append((status, current_page))

                    current_page = []
                    current_length = 0

                current_page.append((name, chapter))

                current_length += line_length

            # Dernière page de la catégorie
            if current_page:
                pages.append((status, current_page))

        return pages

    # =====================================================
    # COUNTS
    # =====================================================

    def get_counts(self) -> dict[str, int]:

        return {
            status: sum(
                1 for _, _, webtoon_status in self.webtoons if webtoon_status == status
            )
            for status in self.STATUS_ORDER
        }
