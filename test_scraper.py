from scraper import Item, crawl, dedupe, parse_page

FIXTURE = """
<div class="quote">
  <span class="text">  \u201cThe   unexamined life is not worth living.\u201d </span>
  <span class="author"> Socrates </span>
  <a class="tag">philosophy</a><a class="tag">life</a>
</div>
<div class="quote">
  <span class="text">\u201cIt is never too late to be what you might have been.\u201d</span>
  <span class="author">George Eliot</span>
</div>
<ul class="pager"><li class="next"><a href="/page/2/">Next</a></li></ul>
"""


class FakeResponse:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    """Fails once on each URL, then returns the fixture page."""

    def __init__(self):
        self.calls = {}

    def get(self, url, **kwargs):
        self.calls[url] = self.calls.get(url, 0) + 1
        if self.calls[url] == 1:
            raise ConnectionError("transient")
        return FakeResponse(FIXTURE)


def test_parse_fields_and_whitespace():
    items, next_url = parse_page(FIXTURE, page=1, base_url="https://quotes.toscrape.com/")
    assert len(items) == 2
    assert items[0] == Item(
        text="\u201cThe unexamined life is not worth living.\u201d",
        author="Socrates",
        tags="philosophy, life",
        page=1,
    )
    assert items[1].tags == ""
    assert next_url == "https://quotes.toscrape.com/page/2/"


def test_dedupe_removes_repeated_rows():
    rows = [Item("a", "x", "", 1), Item("a", "x", "", 2), Item("b", "y", "", 2)]
    assert [r.text for r in dedupe(rows)] == ["a", "b"]


def test_crawl_retries_and_paginates(monkeypatch):
    import scraper as mod

    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    session = FakeSession()
    items = crawl("https://quotes.toscrape.com/", max_pages=2, delay=0, session=session)
    # first page fetched twice (1 failure + 1 success), second page once (failure) + once success
    assert session.calls["https://quotes.toscrape.com/"] == 2
    assert session.calls["https://quotes.toscrape.com/page/2/"] == 2
    # same fixture on both pages -> dedupe keeps 2 unique rows, page marker from first visit
    assert len(items) == 2
    assert {i.page for i in items} == {1}
