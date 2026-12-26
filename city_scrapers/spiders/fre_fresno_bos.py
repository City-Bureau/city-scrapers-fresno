from city_scrapers_core.constants import NOT_CLASSIFIED
from city_scrapers_core.items import Meeting
from city_scrapers_core.spiders import LegistarSpider


class FreFresnoBosSpider(LegistarSpider):
    name = "fre_fresno_bos"
    agency = "Fresno County Board of Supervisors"
    timezone = "America/Los_Angeles"
    start_urls = ["https://fresnocounty.legistar.com/Calendar.aspx"]
    link_types = []

    def _parse_legistar_events(self, response):
        """Parse upcoming meetings and the calendar, since core reads only one table"""
        grids = response.css(
            "table.rgMasterTable[id*='gridUpcomingMeetings'], "
            "table.rgMasterTable[id*='gridCalendar']"
        )
        if not grids:
            return super()._parse_legistar_events(response)

        events = []
        for grid in grids:
            grid_response = response.replace(body=grid.get())
            events.extend(super()._parse_legistar_events(grid_response))
        return events

    def parse_legistar(self, events):
        for event in events:
            title, body_link = self._parse_body(event)
            if not title:
                self.logger.warning("Skipping Fresno meeting without a body name")
                continue

            # Core looks for the legacy column names when choosing a source.
            source = self.legistar_source(
                {
                    "Name": body_link,
                    "Meeting Details": event.get("Meeting Details")
                    or event.get("Agenda Materials"),
                }
            )
            meeting = Meeting(
                title=title,
                description=self._parse_description(event),
                classification=self._parse_classification(event),
                start=self.legistar_start(event),
                end=self._parse_end(event),
                all_day=self._parse_all_day(event),
                time_notes=self._parse_time_notes(event),
                location=self._parse_location(event),
                links=self.legistar_links(event),
                source=source,
            )

            meeting["status"] = self._get_status(meeting)
            meeting["id"] = self._get_id(meeting)

            yield meeting

    def _parse_body(self, event):
        """Legistar returns a link dict for linked cells and text otherwise."""
        for column in ("Name", "Meeting Body"):
            body = event.get(column)
            link = body if isinstance(body, dict) else None
            title = link.get("label") if link else body
            if isinstance(title, str) and title.strip():
                return title.strip(), link if link and link.get("url") else None
        return None, None

    def _parse_description(self, item):
        """Parse or generate meeting description."""
        return ""

    def _parse_classification(self, item):
        """Parse or generate classification from allowed options."""
        return NOT_CLASSIFIED

    def _parse_end(self, item):
        """Parse end datetime as a naive datetime object. Added by pipeline if None"""
        return None

    def _parse_time_notes(self, item):
        """Parse any additional notes on the timing of the meeting"""
        return ""

    def _parse_all_day(self, item):
        """Parse or generate all-day status. Defaults to False."""
        return False

    def _parse_location(self, item):
        """Parse or generate location."""
        return {
            "address": "2281 Tulare St, Fresno, CA 93724",
            "name": "Hall of Records",
        }
