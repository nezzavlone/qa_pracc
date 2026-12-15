# Правила и шаблоны: Web UI (`pytest` + `Playwright`)

## Ключевые правила
1. **Паттерн Page Object Model (POM):**
   - Локаторы и действия страницы выносятся в отдельный класс страницы (`AdsPage`, `EditAdPage`).
   - Тесты читаются как бизнес-сценарий (`ads_page.search("Диван")`), без сырых селекторов внутри `test_*.py`.
   - Проверки (`expect(...)` / `assert`) остаются в тестах, а не прячутся внутри Page Object.
2. **Устойчивые локаторы (в порядке приоритета):**
   1. `page.get_by_test_id(...)` (`data-testid`)
   2. `page.get_by_role("button", name="Сохранить")`
   3. `page.get_by_label(...)` / `page.get_by_placeholder(...)`
   4. `page.get_by_text(...)`
   - **Избегай** хрупких CSS-цепочек (`div > div:nth-child(3) > span`) и длинных XPath.
3. **Никаких `time.sleep()`:**
   - Используй встроенные автоожидания Playwright и веб-ассерты `expect(locator).to_be_visible()`, `expect(page).to_have_url(...)`.
4. **Общий стенд и изоляция:**
   - Не завязывайся на фиксированное число карточек, заранее заданные ID или неизменность чужих записей — выбирай данные из фактически загруженного списка.
   - После редактирования восстанавливай исходные данные в teardown (если возможно).
5. **Десктоп и мобайл:**
   - Для мобильных сценариев задавай viewport/device (`browser.new_context(viewport={"width": 390, "height": 844})`).
   - При падении сохраняй скриншот или Playwright trace (`--tracing=retain-on-failure`).

## Шаблон Page Object + тест

```python
from playwright.sync_api import Page, expect


class AdsPage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url
        self.search_input = page.get_by_placeholder("Поиск по названию")
        self.cards = page.get_by_test_id("ad-card")
        self.reset_button = page.get_by_role("button", name="Сбросить фильтры")

    def open(self) -> None:
        self.page.goto(f"{self.base_url}/ads")
        expect(self.cards.first).to_be_visible()

    def search(self, query: str) -> None:
        self.search_input.fill(query)
        self.search_input.press("Enter")


def test_search_ad_by_title(page: Page, base_url: str):
    ads_page = AdsPage(page, base_url)
    ads_page.open()

    first_title = ads_page.cards.first.inner_text().splitlines()[0]
    ads_page.search(first_title)

    expect(ads_page.cards.first).to_contain_text(first_title)
```
