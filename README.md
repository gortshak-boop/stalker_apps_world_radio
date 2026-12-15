# World Radio 0.3.1 · Stalker 4.9.35

Тестова гілка для паралельної перевірки. Завантажте ZIP гілки, розпакуйте та скопіюйте через WinSCP index.html, stations.js, radio.js, logos.js, locale.js, package.json, img/ і lang/ прямо до /var/www/miptv.in.ua/stalker_apps/world-radio/0.3.1/. Залиште 0.2.0 на місці. У браузері перевірте /stalker_apps/world-radio/0.3.1/index.html?lang=uk та варіанти en і ru.

Кнопка 0 перемикає Авто → Українська → English → Русский → Авто. Вибір зберігається в localStorage. В авто режимі перевіряються параметри lang, language, locale, доступні значення gSTB, мовні cookie та navigator.language. Запасна мова — українська. Мова прошивки й мова профілю порталу можуть відрізнятися. Назви станцій залишено оригінальними.

OK запускає станцію. F1 стоп, F2 обране, F3 пошук, F4 таймер на 30 хв. BACK повертає в меню, потім завантажує портал. Відновлюється позиція останньої спроби запуску. На MAG виділення станції означає передачу команди відтворення. Каталог 0.2.0 з Radio Browser та добірок SlyNet збережено. Для 638 потоків є 569 PNG із Radio Browser, сайту 90s90s та попередньої збірки. Початкові PNG зіставлено з gortshak-boop/redesign_stalker_radio за країною й назвою та вручну для окремих українських потоків. Частина логотипів спільна для мережі. За відсутності зображення показуються ініціали.

## Перемикання в MySQL

Зміна вплине на всіх, хто має доступ до World Radio. Виконайте після перевірки файлів. Збережіть обидва каталоги. Не використовуйте кнопку оновлення з приватного GitHub.

```sql
UPDATE stalker_db.apps SET current_version='0.3.1',updated=NOW()
WHERE id=20 AND alias='world-radio' AND current_version='0.2.0';
```

Перезавантажте портал і перевірте на MAG524 звук, кнопку 0, меню, обране та EXIT. Для повернення попередньої версії виконайте окремо

```sql
UPDATE stalker_db.apps SET current_version='0.2.0',updated=NOW()
WHERE id=20 AND alias='world-radio' AND current_version='0.3.1';
```
