
"""CreatePendingMeetingRequestsTable Migration."""

from masoniteorm.migrations import Migration


class CreatePendingMeetingRequestsTable(Migration):

    def up(self):
        with self.schema.create("pending_meeting_requests") as table:
            table.increments("id")

            table.string("request_id", 100).unique()

            table.string("title", 255)
            table.text("description").nullable()

            table.datetime("start_time_utc")
            table.datetime("end_time_utc")

            table.integer("organizer_id").unsigned()

            table.text("participant_ids")

            table.string("status", 30).default("pending")

            table.datetime("expires_at")

            table.timestamps()

            table.foreign("organizer_id").references("id").on("users")

    def down(self):
        self.schema.drop("pending_meeting_requests")
