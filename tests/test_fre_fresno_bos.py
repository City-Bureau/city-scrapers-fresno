import json
from datetime import datetime
from os.path import dirname, join

import pytest
from city_scrapers_core.constants import NOT_CLASSIFIED
from freezegun import freeze_time
from scrapy.http import HtmlResponse

from city_scrapers.spiders.fre_fresno_bos import FreFresnoBosSpider

freezer = freeze_time("2022-09-17")
freezer.start()

with open(
    join(dirname(__file__), "files", "fre_fresno_bos.json"), "r", encoding="utf-8"
) as f:
    test_response = json.load(f)

spider = FreFresnoBosSpider()
parsed_items = [item for item in spider.parse_legistar(test_response)]

freezer.stop()

"""
def test_tests():
    print("Please write some tests for this spider or at least disable this one.")
    assert False

Uncomment below
"""


def test_title():
    assert parsed_items[0]["title"] == "Board of Supervisors"


def test_description():
    assert parsed_items[0]["description"] == ""


def test_start():
    assert parsed_items[0]["start"] == datetime(2022, 9, 20, 9, 30)


# def test_end():
#     assert parsed_items[0]["end"] == datetime(2019, 1, 1, 0, 0)


def test_time_notes():
    assert parsed_items[0]["time_notes"] == ""


def test_id():
    assert parsed_items[0]["id"] == "fre_fresno_bos/202209200930/x/board_of_supervisors"


def test_status():
    assert parsed_items[0]["status"] == "tentative"


def test_location():
    assert parsed_items[0]["location"] == {
        "name": "Hall of Records",
        "address": "2281 Tulare St, Fresno, CA 93724",
    }


def test_source():
    assert (
        parsed_items[0]["source"]
        == "https://fresnocounty.legistar.com/DepartmentDetail.aspx?ID=25588&GUID=3B286DE2-6E51-4F51-B62A-BB1EC76C1336"  # noqa
    )


def test_links():
    assert parsed_items[0]["links"] == [
        {
            "href": "https://fresnocounty.legistar.com/View.ashx?M=A&ID=895900&GUID=2D5F732A-410E-455F-8690-F5EC133F4D68",  # noqa
            "title": "Agenda",
        }
    ]


def test_classification():
    assert parsed_items[0]["classification"] == NOT_CLASSIFIED


@pytest.mark.parametrize("item", parsed_items)
def test_all_day(item):
    assert item["all_day"] is False


@pytest.mark.parametrize("first_grid", [None, "UpcomingMeetings", "Other"])
@pytest.mark.parametrize(
    "header, body, source",
    [
        ("Meeting Body", "<a>Board of Supervisors</a>", "MeetingDetail.aspx?ID={}"),
        (
            "Name",
            '<a href="DepartmentDetail.aspx?ID=1">Board of Supervisors</a>',
            "DepartmentDetail.aspx?ID=1",
        ),
    ],
)
def test_legistar_calendar(header, body, source, first_grid):
    def grid(name, date, event_id):
        grid_id = f' id="ctl00_ContentPlaceHolder1_grid{name}_ctl00"' if name else ""
        return f"""
        <table class="rgMasterTable"{grid_id}>
          <tr>
            <th class="rgHeader">{header}</th>
            <th class="rgHeader">Meeting Date</th>
            <th class="rgHeader"><img alt="Export to Calendar"></th>
            <th class="rgHeader">Meeting Time</th>
            <th class="rgHeader">Agenda Materials</th>
          </tr>
          <tr class="rgRow">
            <td>{body}</td>
            <td>{date}</td>
            <td><a href="View.ashx?M=IC&amp;ID={event_id}"><img></a></td>
            <td>9:30 AM</td>
            <td><a href="MeetingDetail.aspx?ID={event_id}">Agenda Materials</a></td>
          </tr>
        </table>
        """

    calendar = FreFresnoBosSpider()
    html = '<input name="__VIEWSTATE" value="state">'
    if first_grid:
        html += grid(first_grid, "1/5/2027", 12)
    legacy = header == "Name" and first_grid is None
    html += grid(None if legacy else "Calendar", "12/8/2026", 11)
    response = HtmlResponse(url=calendar.start_urls[0], body=html, encoding="utf-8")
    first, second, *_ = calendar.parse(response)
    meetings = list(first.callback(response))

    base = "https://fresnocounty.legistar.com/"
    expected = [(datetime(2026, 12, 8, 9, 30), base + source.format(11))]
    if first_grid == "UpcomingMeetings":
        expected.append((datetime(2027, 1, 5, 9, 30), base + source.format(12)))
    assert sorted((m["start"], m["source"]) for m in meetings) == expected
    assert all(m["title"] == "Board of Supervisors" for m in meetings)
    assert list(second.callback(response)) == []
