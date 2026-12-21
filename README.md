# DeepSeek V4.1 Flash 1017: пять тестов / five tests

**📺 YouTube-канал / YouTube channel:** [Ботанутый Костя](https://www.youtube.com/@kosti_neuro)

[Играть и скачать результаты (RU)](https://kostikoneuro.github.io/deepseek-v4-1-flash-solo/?lang=ru) · [Play the results (EN)](https://kostikoneuro.github.io/deepseek-v4-1-flash-solo/?lang=en)

[Смотреть ролик на YouTube](https://youtu.be/Z3xCnUE_UgM) · [Watch the video (in Russian)](https://youtu.be/Z3xCnUE_UgM)

DeepSeek V4.1 Flash 1017 через Claude Code на API DeepSeek, максимальные размышления: пять заданий, по одному промпту, без правок. Моя оценка 46/50.

| # | Тест / Test | Время | Токены | По API DeepSeek | Оценка |
|---|---|---:|---:|---:|---:|
| 01 | [Енот-диджей на скейте / The raccoon DJ](https://kostikoneuro.github.io/deepseek-v4-1-flash-solo/1-svg/?lang=ru) | 23 мин | 18,7 млн | ≈ $0,22 | 8,5/10 |
| 02 | [Будильник The Wake-Up-O-Matic / The Wake-Up-O-Matic](https://kostikoneuro.github.io/deepseek-v4-1-flash-solo/2-goldberg/?lang=ru) | 45 мин | 49,5 млн | ≈ $0,43 | 9,5/10 |
| 03 | [Хомяк Dr. Nibbles на рабочем столе / Dr. Nibbles, the desktop hamster](https://kostikoneuro.github.io/deepseek-v4-1-flash-solo/3-desktop-pet/?lang=ru) | 31 мин | 30,5 млн | ≈ $0,24 | 9/10 |
| 04 | [Мини-гольф Ink & Turf / Ink & Turf mini golf](https://kostikoneuro.github.io/deepseek-v4-1-flash-solo/4-minigolf/?lang=ru) | 33 мин | 30,9 млн | ≈ $0,28 | 9,5/10 |
| 05 | [Клетка с хомяками Hamster Habitat / Hamster Habitat](https://kostikoneuro.github.io/deepseek-v4-1-flash-solo/5-hamsters/?lang=ru) | 1 ч 15 мин | 74,0 млн | ≈ $0,64 | 9,5/10 |
| | **Итого / Total** | **3 ч 27 мин** | **203,7 млн** | **≈ $1,65** | **46/50** |

Цены API DeepSeek в воскресенье: $0,15 вход, $0,003 вход из кэша, $0,60 выход за 1 млн токенов. Цены по тестам посчитаны по токенам (вместе ≈ $1,80), итог $1,65 - реальное списание с баланса (11,97 юаня). Картинки для хомяка модель сделала через kie.ai: 11 штук, 66 кредитов, ≈ $0,33.

Файлы модели лежат без изменений: `1-svg/scene.svg`, `*/game/`, исходники питомца в `3-desktop-pet/source` (без лога и черновых картинок). Хомяк Dr. Nibbles - программа для Windows на Python: распакуйте [dr-nibbles-pet.zip](3-desktop-pet/dr-nibbles-pet.zip), выполните `python -m pip install -r requirements.txt`, затем `pythonw pet.py`. Сети в приложении нет. Matter.js в будильнике вшит в файл, Three.js в клетке грузится с CDN.

The model files are unchanged. Dr. Nibbles is a Windows app in Python: unzip `dr-nibbles-pet.zip`, run `python -m pip install -r requirements.txt`, then `pythonw pet.py`.

[Telegram](https://t.me/kostik_neuro) · [YouTube](https://www.youtube.com/@kosti_neuro) · [rating.kostya.app](https://rating.kostya.app)

## License · Лицензия

© 2026 Ботанутый Костя. All rights reserved. Play and read the code freely; copying, re-uploading the games to other sites (Yandex Games, Poki, CrazyGames, itch.io…) or selling them needs written permission. Details and third-party licenses: [LICENSE](LICENSE). Original: https://rating.kostya.app

Играть и смотреть код можно; копировать, перезаливать игры на другие площадки и продавать — только с письменного разрешения. Подробно: [LICENSE](LICENSE).
