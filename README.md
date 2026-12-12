# Резюме и PDF

Редактируй `index.html`. PDF собирается из этого HTML в Edge или Chrome с использованием стилей `@media print`.

## Локальная генерация

```powershell
python scripts/export_resume.py --watch
```

Пока команда запущена, `sergey-bendryshev-resume.pdf` обновляется после сохранения `index.html`. Остановить генерацию можно через `Ctrl+C`. Для разовой сборки запусти команду без `--watch`.

## GitHub Pages

В **Settings → Pages → Build and deployment → Source** выбери **GitHub Actions**. После отправки изменений в `main` [workflow](.github/workflows/pages.yml) собирает PDF и публикует его вместе с HTML. Ссылка скачивания получает версию файла, поэтому обновлённая страница обращается к PDF из той же сборки.
