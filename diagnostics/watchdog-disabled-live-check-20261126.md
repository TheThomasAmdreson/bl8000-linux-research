# Live-проверка после отключения watchdog

В текущем Alpine recovery через ACM shell выполнено `printf V > /dev/watchdog` (standard magic-close). Running config показывает `# CONFIG_WATCHDOG_NOWAYOUT is not set`.

Наблюдения:

- команда вернула `MAGIC_CLOSE_RC=0`;
- kernel подтвердил `watchdog_stop` в `watchdog0`;
- последний `[wdtk] kick watchdog` до отключения — `590.010065 s`; открытие device для magic-close дало start/kick/stop около `602.050 s`;
- при uptime `700.36 s` новых `[wdtk] kick watchdog` после stop нет, устройство не перезагрузилось;
- журнал USB gadget продолжал обновляться после stop, включая строки на `664.616`, `685.883`, `690.006`, `691.017` и `700.358 s`; ACM shell оставался доступен.

Таким образом, активный watchdog в текущем recovery остановлен штатным magic-close и логирование продолжилось. Это подтверждает полезность выключения watchdog для длительного захвата. Это не доказывает, что watchdog был первопричиной сбоя USB в тестовом #88. Runtime-отключение действует до следующей загрузки.

## Поиск похожих случаев в postmarketOS

Точного совпадения «MediaTek LK watchdog + MTU3 U3/gadget вызывает kernel hang» в публично индексируемых обсуждениях не найдено. Ближайшие материалы:

- pmaports #53 описывает kernel worker hang/panic на Tegra; в boot log видны watchdog и Android USB gadget, но другой SoC и не причинная связь watchdog с USB: https://gitlab.com/postmarketOS/pmaports/-/issues/53
- pmaports #687 описывает исчезновение USB networking при переходе initramfs → OpenRC; watchdog не фигурирует: https://gitlab.com/postmarketOS/pmaports/-/issues/687
- pmaports #2099 предлагает сохранять boot logs и выдавать их через mass-storage gadget для failed boots; это метод сбора логов, не диагноз нашего сбоя: https://gitlab.com/postmarketOS/pmaports/-/issues/2099
