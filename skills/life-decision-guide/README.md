# life-decision-guide для России

В этом репозитории точки входа для Codex и Claude Code расположены в `.agents/skills/` и `.claude/skills/`. Обе ведут на один [SKILL.md](SKILL.md). В клоне скилл читает главы напрямую и работает без сборки. Для использования вне проекта скачайте [life-decision-guide.zip](https://github.com/remdev/HowToLiveBetter-RU/releases/latest/download/life-decision-guide.zip) из [последнего релиза](https://github.com/remdev/HowToLiveBetter-RU/releases/latest). В этот ZIP уже входят текст книги и индекс.

Распакуйте каталог `life-decision-guide` в `~/.agents/skills/` для Codex или `~/.claude/skills/` для Claude Code. Если там уже есть одноимённый скилл, сначала сохраните его. Откройте новую сессию. Для проверки спросите «По российскому гайду, стоит ли стать поручителем по кредиту друга?» В ответе должны быть условия риска, номер карточки 05.4 и ссылка на источник.

Для обновления скачайте ZIP из нового релиза или выполните `python3 tools/build.py` из корня проекта. Обновлённый архив будет в `downloads/life-decision-guide.zip`. Дата текста находится в `references/VERSION.txt` внутри архива. В установленном комплекте главы доступны офлайн, а актуальность правил на день обращения проверяется отдельно.
