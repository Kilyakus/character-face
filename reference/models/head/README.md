# Сборка текстур

Закройте Blender и откройте терминал в папке с `build.py`. Нужен Python. В Windows вместо `python` можно использовать `py`.

Установите зависимости:

```sh
python -m pip install -r requirements.txt
```

Перед сборкой сохраните копии ручных правок: выходные папки заменяются целиком.

**После изменения исходников** в `Textures/1 Source` пересоздайте `2 Masks` и `3 Runtime`:

```sh
python build.py all
```

**После изменения масок** в `Textures/2 Masks` пересоздайте только `3 Runtime`:

```sh
python build.py runtime
```
