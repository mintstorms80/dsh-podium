# dsh-podium

**Една сесия в DeepSeek Harness, която ръководи цял екип: силният модел планира и преценява, средният пише точни задачи, евтиният върши работата и търсенето.**

[English](README.md)

Отваряш една сесия и пишеш `go`. Стратегът (диригентът) сам пуска останалите:

| Роля | Модел по подразбиране | Какво прави |
|---|---|---|
| Стратег (диригент) | Claude Opus, medium | план, ред, крайна присъда |
| Архитект на карти | Claude Sonnet, medium | точни задачи и пробни пускания |
| Работник | DeepSeek V4.1 Flash, max | изпълнява задачите буквално |
| Работник (Claude) | Claude Sonnet, low | същото, само за поверителен текст |
| Помощник (до 4 наведнъж) | DeepSeek V4.1 Flash, high | пуска проверки, намира файл и ред, не решава нищо |

> Неофициален проект, без връзка с DeepSeek, Anthropic или Nous Research. Ранна версия, пробвана на един компютър с Windows 10.

## Какво ти трябва

- Windows 10 или 11, Git for Windows, Python 3.12+ с PyYAML, `zstd` за отчетите
- DeepSeek Harness (затворен, докато инсталираш) с добавката [dsh-oh-my-claude](https://github.com/lcestou/dsh-oh-my-claude) и вход в Claude
- DeepSeek модел в страницата Models на DSH (име по подразбиране `opencode-go`)
- проект с [AWKIT](https://github.com/mintstorms80/AWKIT)
- по желание: [billion-context](https://github.com/ranxianglei/billion-context)

## Инсталиране

1. **Прочети [SECURITY.md](SECURITY.md).** Стартирането изключва защитната среда на DSH.
2. Затвори DSH напълно, и от иконата до часовника.
3. Кликни два пъти на `INSTALL.cmd`. Не трие нищо и пази копие на това, което сменя.
4. Пусни папката на проекта върху `START_CONDUCTOR_DSH.cmd`, отвори нова сесия и напиши `go`.

`MEASURE.cmd` показва PASS или FAIL за последните 24 часа.

Настройките са в `%USERPROFILE%\.dsh\aw-kit\podium.env`. Автоматичният локален commit е изключен, докато не сложиш `AW_LOCAL_COMMIT=1`.
