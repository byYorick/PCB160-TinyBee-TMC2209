# PCB160 · FreeCAD и воспроизводимая сборка

Основной редактор — **FreeCAD 1.0**. Для работы откройте [PCB160_R01.FCStd](cad/freecad/PCB160_R01.FCStd). [Инструкция](cad/freecad/README.md) описывает параметры, экспорт и границы проверки.

Сохраняйте ручные правки в отдельной копии. Связь между исходниками и FCStd односторонняя. Сначала обновляется эталонная геометрия в Python, затем команда `bash cad/freecad/rebuild.sh` создаёт и проверяет документ FreeCAD. Запуск этой команды заменит штатный FCStd.

Для воспроизведения исходных STEP, чертежей и проверок зазоров сохранена цепочка [text-to-cad](https://github.com/earthtojake/text-to-cad), build123d и OpenCASCADE. Дальше описана среда генератора.

## Что установлено

| Компонент | Версия | Как |
|---|---|---|
| `uv` | 0.14.0 | `C:\Users\Admin\.local\bin\uv.exe`, на PATH пользователя |
| `cad` | 0.11.32 | `uv tool install --force cad` |
| build123d | 0.13.0 | скачивается `cad` при первой сборке (ядро ~240 МБ) |
| OpenCASCADE (OCP) | 8.0.1.2.0 | вместе с build123d |
| Python | 3.13.14 | управляется `uv` |

Проверка: `cad --version` → `cad 0.11.32`; `cad doctor` показывает окружение и ядро.

## Рабочий цикл

```powershell
# один раз на сессию
cad server start          # сервер и просмотрщик; статус — cad server status

# проектирование: модель — это Python-функция, возвращающая shape build123d
cad run cad/t2c/zchain.py   # собирает, печатает id и view-ссылку

# проверка результата
cad model inspect <id>                 # части, габариты, объём, масса, closure
cad model interference <id>            # пересечения в сборке (и по позам --pose)
cad model dfm <id> --process printing --technology fdm --material petg
cad model dfm <id> --process cnc --material aluminum --tools 3,6,10
cad model snapshot <id> out.png --camera top   # картинка для контроля

# выдача файлов
cad model export <id> STEP/part.step STL/part.stl
```

Единицы — **мм, +Z вверх**, как в проекте. Число проверяется геометрией (`inspect`, `assert` в
теле модели), а не по картинке.

## Связь с существующим кодом

- **Новая работа** (уточнение узлов Z/X, держателей, оснастки, проверка зазоров и
  технологичности) ведётся в `cad/t2c/` на build123d.
- **Исторический код остаётся эталоном и воспроизводится как раньше**: `model.py` (ось Y),
  `cad/m8/frame.py`, `cad/m8/verify_fit.py` и остальные скрипты CadQuery не удаляются. Они —
  проверенная база для сверки. Их не требуется переписывать, пока владелец не попросит.
- Координаты сборки те же: центр основания по X/Y, +Y к двигателю, низ Z=−30, верх Z=16
  (см. `cad/interfaces.md`).

## Первая модель

`cad/t2c/zchain.py` воспроизводит **критичный размер этапа 03** — цепочку компактной оси Z
(98 мм от передней грани балки до оси шпинделя) и проверяет её asserts:

```powershell
cad run cad/t2c/zchain.py
```

Ожидаемый результат: `parts 6 · bounds 20 × 98 × 20 mm` и прохождение всех проверок. Снимок —
`cad/t2c/zchain.png`, STEP — `cad/t2c/zchain.step`.

## Просмотр

После `cad run` строка `view:` даёт ссылку вида `http://127.0.0.1:PORT/<id>?token=...`.
Открыть её в браузере — страница следует за каждым повторным запуском модели.

## Дополнительный инструментарий (установлен)

Помимо text-to-cad, в окружении есть два венва для воспроизведения исторического кода и для CAM.

### CadQuery — воспроизведение существующих скриптов

Венв `C:\DeepSeek\.venvs\pcb160` (Python 3.12.14) — ровно версии из плана:

| Пакет | Версия |
|---|---|
| cadquery | 2.7.0 |
| cadquery-ocp | 7.8.1.1.post1 |
| ezdxf | 1.4.5 |
| numpy | 2.3.5 |
| scipy | 1.18.1 |

```powershell
& "C:\DeepSeek\.venvs\pcb160\Scripts\python.exe" model.py            # ось Y (PCB=160)
& "C:\DeepSeek\.venvs\pcb160\Scripts\python.exe" cad/m8/verify_fit.py
& "C:\DeepSeek\.venvs\pcb160\Scripts\python.exe" bom/check.py
```

Проверено: `cad/m8/verify_fit.py` воспроизводит `cad/m8/out/flush.log` побайтово;
`model.py` (CHECK=1 PCB=160) выдаёт `Ready`, `Static overlaps: []`, и STL совпадают с
`build160/` по размеру. Экспорт перезаписывает `build160/` — для чистого прогона задай
`OUT` на временную папку или работай в копии.

### FlatCAM — CAM для этапов 06B/06C

Исходник `C:\DeepSeek\flatcam` (FlatCAM Evo Beta), венв `C:\DeepSeek\flatcam\.venv`
(Python 3.12.14, PyQt6 6.12, shapely 2.2, vispy 0.16, ortools 9.15, rasterio 1.5).
Gerber/Excellon/SVG/DXF → G-код; 28 постпроцессоров, для FluidNC — **`GRBL_11`**.

Headless-интерфейс — HTTP-сервис `flatcam_service` (проверен: `GET /health` → ok,
`GET /v1/operations` → `import_gerber, isolation, export_gcode`):

```powershell
$env:MPLCONFIGDIR = 'C:\DeepSeek\flatcam\.mplcache'
C:\DeepSeek\flatcam\.venv\Scripts\python.exe -m flatcam_service   # 127.0.0.1:8000
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/v1/run' -Method Post `
  -ContentType 'application/json' -Body (Get-Content job.json -Raw)
```

Прогон `import_gerber → isolation → export_gcode` на образце Gerber вернул 223 КБ G-кода
(статус `ok` по всем трём операциям). Режим `flatcam.py --headless=1 --shellfile=...`
в этой сборке зависает — используй HTTP-сервис.

Проверку траекторий ведёт навык [`skills/pcb160-cam-check`](skills/pcb160-cam-check/SKILL.md).
Команды на станок из этой цепочки не отправляются.
