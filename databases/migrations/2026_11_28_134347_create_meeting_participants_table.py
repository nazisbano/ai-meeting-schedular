"""CreateMeetingParticipantsTable Migration."""

from masoniteorm.migrations import Migration


class CreateMeetingParticipantsTable(Migration):
    def up(self):
        """
        Run the migrations.
        """
        with self.schema.create("meeting_participants") as table:
            table.increments("id")
            table.integer("meeting_id").unsigned()
            table.integer("user_id").unsigned()
            table.string("status", 30).default("invited")
            table.timestamps()
            table.foreign("meeting_id").references("id").on("meetings")
            table.foreign("user_id").references("id").on("users")
            table.unique(["meeting_id", "user_id"])

    def down(self):
        """
        Revert the migrations.
        """
        self.schema.drop("meeting_participants")
